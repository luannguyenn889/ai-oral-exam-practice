"""Tiện ích phát sự kiện Server-Sent Events (SSE) từ các tác vụ đồng bộ của AI Service."""

from __future__ import annotations

import asyncio
import json
import threading
from typing import Any, Callable, Optional

from fastapi import Request
from fastapi.responses import StreamingResponse

SSE_HEADERS = {
    "Cache-Control": "no-cache",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",
}

ProgressEmitter = Callable[[str, dict[str, Any]], None]


def format_sse_event(event: str, data: Any) -> str:
    """Định dạng một khung SSE chuẩn với trường `event` và `data` (JSON một dòng)."""
    payload = json.dumps(data, ensure_ascii=False, default=str)
    return f"event: {event}\ndata: {payload}\n\n"


def _serialize_result(result: Any) -> Any:
    if hasattr(result, "model_dump") and callable(result.model_dump):
        return result.model_dump()
    return result


def stream_sync_task(
    request: Request,
    task_fn: Callable[[ProgressEmitter], Any],
    *,
    error_prefix: str = "Lỗi xử lý AI",
    on_cleanup: Optional[Callable[[], None]] = None,
) -> StreamingResponse:
    """Chạy `task_fn` đồng bộ trong worker thread và phát tiến độ dưới dạng SSE.

    Luồng luôn kết thúc bằng một sự kiện `result` (kết quả đầy đủ) hoặc `error`,
    trừ khi client ngắt kết nối sớm. `on_cleanup` luôn được gọi sau khi worker hoàn tất.
    """
    loop = asyncio.get_running_loop()
    queue: asyncio.Queue[Optional[tuple[str, Any]]] = asyncio.Queue()
    disconnected = threading.Event()

    def emit(event: str, data: dict[str, Any]) -> None:
        if disconnected.is_set() or loop.is_closed():
            return
        try:
            loop.call_soon_threadsafe(queue.put_nowait, (event, data))
        except RuntimeError:
            pass

    def _finish() -> None:
        if loop.is_closed():
            return
        try:
            loop.call_soon_threadsafe(queue.put_nowait, None)
        except RuntimeError:
            pass

    def _worker() -> None:
        try:
            result = task_fn(emit)
            if not disconnected.is_set():
                emit("result", _serialize_result(result))
        except ValueError as ve:
            if not disconnected.is_set():
                emit("error", {"message": str(ve), "code": 400})
        except Exception as exc:
            if not disconnected.is_set():
                to_payload = getattr(exc, "to_payload", None)
                if callable(to_payload):
                    emit("error", to_payload())
                else:
                    emit("error", {"message": f"{error_prefix}: {exc}", "code": 500})
        finally:
            if on_cleanup is not None:
                try:
                    on_cleanup()
                except Exception:
                    pass
            _finish()

    thread = threading.Thread(target=_worker, daemon=True)
    thread.start()

    async def event_generator():
        try:
            while True:
                try:
                    item = await asyncio.wait_for(queue.get(), timeout=1.0)
                except asyncio.TimeoutError:
                    if await request.is_disconnected():
                        disconnected.set()
                        break
                    continue

                if item is None:
                    break

                event_name, payload = item
                yield format_sse_event(event_name, payload)
        except asyncio.CancelledError:
            disconnected.set()
            raise
        finally:
            disconnected.set()

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers=SSE_HEADERS,
    )
