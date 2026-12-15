"""Quản lý tác vụ chạy nền (Background Indexing Jobs) cho phân hệ RAG.

Nhiệm vụ:
- Khởi chạy lập chỉ mục tài liệu trên luồng nền để tránh timeout/treo HTTP khi tài liệu PDF dày.
- Ngăn chạy trùng nhiều job đồng thời trên cùng một học phần.
- Theo dõi tiến độ thời gian thực (% hoàn thành, file đang xử lý, số đoạn đã embedding) cho UI polling.
- Cho phép UI tự khôi phục thanh tiến trình khi người dùng tải lại trang (F5).
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import os
import re
import threading
import time
import uuid
from typing import Any, Optional

from app.config import settings
from app.services.rag.course_config import (
    get_course_rag_config,
    resolve_course_chunking_strategy,
)
from app.services.rag.embeddings import (
    IndexingCancelledError,
    normalize_course_id,
    normalize_embedding_provider,
)
from app.services.rag.store import index_documents

_jobs_lock = threading.Lock()
_jobs: dict[str, dict[str, Any]] = {}
_MAX_RETAINED_JOBS = 50
_workers = ThreadPoolExecutor(max_workers=2, thread_name_prefix="rag-index")


def _persist_job(job: dict[str, Any]) -> None:
    directory = settings.resolved_chroma_db_dir / "jobs"
    path = directory / f"{job['job_id']}.json"
    temporary_path = path.with_suffix(".tmp")
    try:
        directory.mkdir(parents=True, exist_ok=True)
        temporary_path.write_text(json.dumps(_snapshot_job(job), ensure_ascii=False), encoding="utf-8")
        os.replace(temporary_path, path)
    except OSError as exc:
        print(f"[AI-SERVICE] Không lưu được trạng thái {job['job_id']}: {exc}", flush=True)


def _read_finished_or_interrupted_job(job_id: str) -> Optional[dict[str, Any]]:
    if not re.fullmatch(r"rag-job-[0-9a-f]{10}", job_id):
        return None
    path = settings.resolved_chroma_db_dir / "jobs" / f"{job_id}.json"
    try:
        snapshot = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if snapshot["status"] in ("queued", "running"):
        error = "Dịch vụ đã khởi động lại. Hãy chạy đồng bộ lại để tiếp tục."
        snapshot.update(status="failed", phase="failed", error=error, message=error)
    return snapshot


def _prune_old_jobs_locked() -> None:
    if len(_jobs) <= _MAX_RETAINED_JOBS:
        return
    completed_ids = [
        jid
        for jid, job in sorted(_jobs.items(), key=lambda item: item[1].get("started_ts", 0.0))
        if job.get("status") in ("completed", "failed", "cancelled")
    ]
    while len(_jobs) > _MAX_RETAINED_JOBS and completed_ids:
        jid = completed_ids.pop(0)
        _jobs.pop(jid, None)


def _snapshot_job(job: dict[str, Any]) -> dict[str, Any]:
    started_ts = float(job.get("started_ts", time.monotonic()))
    finished_ts = job.get("finished_ts")
    end_ts = float(finished_ts) if finished_ts is not None else time.monotonic()
    elapsed = max(0, int(round(end_ts - started_ts)))
    return {
        "job_id": job["job_id"],
        "course_id": job["course_id"],
        "status": job["status"],
        "phase": job.get("phase", "queued"),
        "percent": int(job.get("percent", 0)),
        "message": str(job.get("message", "")),
        "current_file": job.get("current_file"),
        "processed_files": int(job.get("processed_files", 0)),
        "total_files": int(job.get("total_files", 0)),
        "processed_chunks": int(job.get("processed_chunks", 0)),
        "total_chunks": int(job.get("total_chunks", 0)),
        "embedding_provider": job["embedding_provider"],
        "chunking_strategy": job["chunking_strategy"],
        "elapsed_seconds": elapsed,
        "result": job.get("result"),
        "error": job.get("error"),
    }


def get_active_index_job(
    course_id: str,
    embedding_provider: Optional[str] = None,
) -> Optional[dict[str, Any]]:
    """Trả về job lập chỉ mục đang chạy cho học phần (nếu có)."""
    norm_course = normalize_course_id(course_id)
    target_provider = (
        normalize_embedding_provider(embedding_provider) if embedding_provider else None
    )
    with _jobs_lock:
        for job in reversed(list(_jobs.values())):
            if job.get("course_id") != norm_course:
                continue
            if job.get("status") not in ("queued", "running"):
                continue
            if target_provider and job.get("embedding_provider") != target_provider:
                continue
            return _snapshot_job(job)
    return None


def get_index_job(job_id: str) -> Optional[dict[str, Any]]:
    with _jobs_lock:
        job = _jobs.get(job_id)
        return _snapshot_job(job) if job else _read_finished_or_interrupted_job(job_id)


def start_index_job(
    course_id: str = "default",
    force_reindex: bool = False,
    embedding_provider: Optional[str] = None,
    chunking_strategy: Optional[str] = None,
) -> dict[str, Any]:
    """Khởi chạy tác vụ lập chỉ mục ở luồng nền và trả về job_id ngay lập tức."""
    norm_course = normalize_course_id(course_id)
    norm_provider = normalize_embedding_provider(embedding_provider) if embedding_provider else get_course_rag_config(norm_course)["embedding_provider"]
    norm_strategy = resolve_course_chunking_strategy(norm_course, chunking_strategy)

    with _jobs_lock:
        # Chỉ tái sử dụng job nếu yêu cầu đồng bộ giống nhau.
        for existing in reversed(list(_jobs.values())):
            if (
                existing.get("course_id") == norm_course
                and existing.get("status") in ("queued", "running")
            ):
                if (existing["embedding_provider"], existing["chunking_strategy"], existing["force_reindex"]) != (norm_provider, norm_strategy, force_reindex):
                    raise ValueError("Học phần đang có tác vụ đồng bộ với cấu hình khác.")
                return _snapshot_job(existing)

        cancel_event = threading.Event()
        job_id = f"rag-job-{uuid.uuid4().hex[:10]}"
        now_ts = time.monotonic()
        job: dict[str, Any] = {
            "job_id": job_id,
            "course_id": norm_course,
            "status": "queued",
            "phase": "queued",
            "percent": 1,
            "message": f"Đã đưa tác vụ lập chỉ mục học phần {norm_course} vào hàng đợi...",
            "current_file": None,
            "processed_files": 0,
            "total_files": 0,
            "processed_chunks": 0,
            "total_chunks": 0,
            "embedding_provider": norm_provider,
            "chunking_strategy": norm_strategy,
            "force_reindex": force_reindex,
            "started_ts": now_ts,
            "finished_ts": None,
            "result": None,
            "error": None,
            "cancel_event": cancel_event,
        }
        _jobs[job_id] = job
        _persist_job(job)
        _prune_old_jobs_locked()
        initial_snapshot = _snapshot_job(job)

    def _on_progress(update: dict[str, Any]) -> None:
        with _jobs_lock:
            current = _jobs.get(job_id)
            if not current or current.get("status") in ("completed", "failed", "cancelled"):
                return
            if current.get("phase") == "cancelling":
                return
            for key in (
                "phase",
                "percent",
                "message",
                "current_file",
                "processed_files",
                "total_files",
                "processed_chunks",
                "total_chunks",
            ):
                if key in update:
                    current[key] = update[key]
            if update.get("phase") != current.get("last_persisted_phase") or current["percent"] >= current.get("last_persisted_percent", 0) + 5:
                _persist_job(current)
                current["last_persisted_phase"] = current["phase"]
                current["last_persisted_percent"] = current["percent"]

    def _worker() -> None:
        try:
            with _jobs_lock:
                if cancel_event.is_set():
                    raise IndexingCancelledError("Tác vụ lập chỉ mục đã bị hủy.")
                job["status"] = "running"
                _persist_job(job)
            res = index_documents(
                course_id=norm_course,
                force_reindex=force_reindex,
                embedding_provider=norm_provider,
                chunking_strategy=norm_strategy,
                progress_callback=_on_progress,
                cancel_event=cancel_event,
            )
            with _jobs_lock:
                current = _jobs.get(job_id)
                if current:
                    current["status"] = "completed"
                    current["phase"] = "completed"
                    current["percent"] = 100
                    current["result"] = res
                    current["finished_ts"] = time.monotonic()
                    current["message"] = (
                        f"Đã hoàn tất đồng bộ {res.get('total_chunks', 0)} đoạn từ "
                        f"{res.get('total_files', 0)} tài liệu."
                    )
                    _persist_job(current)
        except IndexingCancelledError:
            with _jobs_lock:
                current = _jobs.get(job_id)
                if current:
                    current["status"] = "cancelled"
                    current["phase"] = "cancelled"
                    current["finished_ts"] = time.monotonic()
                    current["message"] = "Đã hủy tác vụ lập chỉ mục theo yêu cầu."
                    _persist_job(current)
        except Exception as exc:
            with _jobs_lock:
                current = _jobs.get(job_id)
                if current:
                    current["status"] = "failed"
                    current["phase"] = "failed"
                    current["error"] = str(exc)
                    current["finished_ts"] = time.monotonic()
                    current["message"] = f"Lập chỉ mục thất bại: {exc}"
                    _persist_job(current)

    _workers.submit(_worker)
    return initial_snapshot


def cancel_index_job(job_id: str) -> Optional[dict[str, Any]]:
    """Gửi tín hiệu hủy mềm cho job lập chỉ mục đang chạy."""
    with _jobs_lock:
        job = _jobs.get(job_id)
        if not job:
            return _read_finished_or_interrupted_job(job_id)
        if job.get("status") in ("completed", "failed", "cancelled"):
            return _snapshot_job(job)
        ev = job.get("cancel_event")
        if isinstance(ev, threading.Event):
            ev.set()
        job["phase"] = "cancelling"
        job["message"] = "Đang hủy tác vụ lập chỉ mục..."
        _persist_job(job)
        return _snapshot_job(job)
