"""Quản lý giới hạn tốc độ (rate limiting) và tài nguyên đồng thời cho AI Service.

Áp dụng sliding-window in-memory (thread-safe) theo tài khoản đã được backend xác thực
(`request.state.ai_user_id`), fallback về `(ai_role, client_ip)` khi chưa có `user_id`.
- `stt`: dùng chung giữa `/ai/transcriptions/upload` và `/ai/transcriptions/upload/stream`.
- `correct`: dùng cho `/ai/transcriptions/correct`.
- `tts`: dùng cho `/ai/tts`.
"""

from __future__ import annotations

import threading
import time
from collections import deque
from typing import Callable

from fastapi import Depends, HTTPException, Request, UploadFile

from app.config import settings

_ONE_MINUTE = 60.0
_ONE_DAY = 86400.0
_UPLOAD_CHUNK_SIZE = 1024 * 1024  # 1 MB

_lock = threading.Lock()
_windows: dict[tuple[str, str], deque[float]] = {}
_active_stt_counts: dict[str, int] = {}


def get_rate_limit_key(request: Request) -> str:
    """Xác định khóa định danh tài khoản đã xác thực cho rate limiter."""
    user_id = getattr(request.state, "ai_user_id", "") or ""
    if isinstance(user_id, str) and user_id.strip():
        return f"user:{user_id.strip()}"
    role = getattr(request.state, "ai_role", "anonymous") or "anonymous"
    client_host = request.client.host if request.client and request.client.host else "unknown"
    return f"{role}:{client_host}"


def _get_bucket_limits(bucket: str) -> tuple[int, int]:
    if bucket == "stt":
        return settings.rate_limit_stt_per_minute, settings.rate_limit_stt_per_day
    if bucket == "correct":
        return settings.rate_limit_correct_per_minute, settings.rate_limit_correct_per_day
    if bucket == "tts":
        return settings.rate_limit_tts_per_minute, settings.rate_limit_tts_per_day
    raise ValueError(f"Unknown rate limit bucket: {bucket}")


def check_and_consume_rate_limit(bucket: str, user_key: str) -> None:
    """Kiểm tra và ghi nhận 1 request vào sliding window phút/ngày của bucket."""
    per_minute, per_day = _get_bucket_limits(bucket)
    now = time.monotonic()
    key = (bucket, user_key)

    with _lock:
        timestamps = _windows.setdefault(key, deque())
        day_cutoff = now - _ONE_DAY
        while timestamps and timestamps[0] <= day_cutoff:
            timestamps.popleft()

        if len(timestamps) >= per_day:
            retry_after = max(1, int(_ONE_DAY - (now - timestamps[0])) + 1)
            raise HTTPException(
                status_code=429,
                detail="Bạn đã vượt quá giới hạn sử dụng trong ngày. Vui lòng thử lại sau.",
                headers={"Retry-After": str(retry_after)},
            )

        minute_cutoff = now - _ONE_MINUTE
        minute_count = 0
        oldest_in_minute: float | None = None
        for ts in timestamps:
            if ts > minute_cutoff:
                if oldest_in_minute is None:
                    oldest_in_minute = ts
                minute_count += 1

        if minute_count >= per_minute:
            retry_after = max(1, int(_ONE_MINUTE - (now - (oldest_in_minute or now))) + 1)
            raise HTTPException(
                status_code=429,
                detail="Bạn đã vượt quá giới hạn sử dụng. Vui lòng thử lại sau.",
                headers={"Retry-After": str(retry_after)},
            )

        timestamps.append(now)


def rate_limit(bucket: str) -> Callable[[Request], None]:
    """FastAPI dependency kiểm tra hạn mức sau khi xác thực JWT."""

    def _dependency(request: Request) -> None:
        user_key = get_rate_limit_key(request)
        check_and_consume_rate_limit(bucket, user_key)

    return Depends(_dependency)


def acquire_stt_slot(user_key: str) -> None:
    """Chiếm 1 slot xử lý STT đồng thời cho tài khoản (tối đa theo cấu hình)."""
    limit = max(1, settings.max_stt_concurrency_per_user)
    with _lock:
        current = _active_stt_counts.get(user_key, 0)
        if current >= limit:
            raise HTTPException(
                status_code=429,
                detail=(
                    f"Bạn đang có tối đa {limit} yêu cầu nhận dạng giọng nói đang xử lý. "
                    "Vui lòng chờ hoàn tất rồi thử lại."
                ),
                headers={"Retry-After": "5"},
            )
        _active_stt_counts[user_key] = current + 1


def release_stt_slot(user_key: str) -> None:
    """Giải phóng 1 slot xử lý STT đồng thời của tài khoản."""
    with _lock:
        current = _active_stt_counts.get(user_key, 0)
        if current <= 1:
            _active_stt_counts.pop(user_key, None)
        else:
            _active_stt_counts[user_key] = current - 1


async def read_upload_with_limit(file: UploadFile, max_bytes: int) -> bytes:
    """Đọc file upload theo từng chunk để chặn file vượt dung lượng trước khi lưu toàn bộ."""
    buffer = bytearray()
    while True:
        chunk = await file.read(_UPLOAD_CHUNK_SIZE)
        if not chunk:
            break
        buffer.extend(chunk)
        if len(buffer) > max_bytes:
            max_mb = max_bytes / (1024 * 1024)
            raise HTTPException(
                status_code=413,
                detail=f"Tệp âm thanh vượt quá dung lượng cho phép ({max_mb:.0f} MB).",
            )
    if not buffer:
        raise HTTPException(status_code=400, detail="Tệp âm thanh tải lên đang rỗng.")
    return bytes(buffer)


def reset_rate_limits() -> None:
    """Xóa toàn bộ bộ đếm rate limit & concurrency (chỉ dùng cho unit test)."""
    with _lock:
        _windows.clear()
        _active_stt_counts.clear()
