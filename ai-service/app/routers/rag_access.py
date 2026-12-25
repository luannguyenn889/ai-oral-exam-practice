"""Use the application server's JWT and course policy for AI requests."""

from collections import OrderedDict
import hashlib
import logging
import threading
import time
import requests
from fastapi import Depends, HTTPException, Request
from starlette.concurrency import run_in_threadpool

from app.config import settings

logger = logging.getLogger(__name__)

_READ_AUTH_CACHE_LOCK = threading.Lock()
_READ_AUTH_CACHE: OrderedDict[tuple[str, str, str], tuple[float, str, str]] = OrderedDict()
_READ_AUTH_CACHE_MAX = 512


def clear_ai_access_cache() -> None:
    """Xóa bộ đệm quyết định xác thực đọc (hữu ích cho unit test)."""
    with _READ_AUTH_CACHE_LOCK:
        _READ_AUTH_CACHE.clear()


def _read_auth_cache_key(authorization: str, operation: str, course: str | None) -> tuple[str, str, str]:
    token_hash = hashlib.sha256(authorization.encode("utf-8")).hexdigest()
    return (token_hash, operation, (course or "").strip().upper())


def _get_cached_read_auth(
    authorization: str,
    operation: str,
    course: str | None,
) -> tuple[str, str] | None:
    ttl = int(getattr(settings, "rag_auth_read_cache_ttl_seconds", 30) or 0)
    if operation != "read" or ttl <= 0:
        return None
    key = _read_auth_cache_key(authorization, operation, course)
    now = time.monotonic()
    with _READ_AUTH_CACHE_LOCK:
        entry = _READ_AUTH_CACHE.get(key)
        if entry is None:
            return None
        expires_at, role, user_id = entry
        if expires_at <= now:
            _READ_AUTH_CACHE.pop(key, None)
            return None
        _READ_AUTH_CACHE.move_to_end(key)
        return role, user_id


def _put_cached_read_auth(
    authorization: str,
    operation: str,
    course: str | None,
    role: str,
    user_id: str,
) -> None:
    ttl = int(getattr(settings, "rag_auth_read_cache_ttl_seconds", 30) or 0)
    if operation != "read" or ttl <= 0:
        return
    key = _read_auth_cache_key(authorization, operation, course)
    expires_at = time.monotonic() + ttl
    with _READ_AUTH_CACHE_LOCK:
        _READ_AUTH_CACHE[key] = (expires_at, role, user_id)
        _READ_AUTH_CACHE.move_to_end(key)
        while len(_READ_AUTH_CACHE) > _READ_AUTH_CACHE_MAX:
            _READ_AUTH_CACHE.popitem(last=False)


def require_bearer_header(request: Request) -> str:
    authorization = request.headers.get("Authorization", "")
    if not authorization.startswith("Bearer "):
        raise HTTPException(401, "Bạn cần đăng nhập.", headers={"WWW-Authenticate": "Bearer"})
    return authorization


async def require_ai_access(request: Request) -> str:
    authorization = require_bearer_header(request)
    operation = request.state.ai_operation
    course = request.state.ai_course
    cached = _get_cached_read_auth(authorization, operation, course)
    if cached is not None:
        role, user_id = cached
        request.state.ai_user_id = user_id
        return role

    started = time.monotonic()
    response = None
    try:
        response = await run_in_threadpool(
            requests.get,
            settings.rag_authorization_url,
            params={"operation": operation, "course": course},
            headers={"Authorization": authorization},
            timeout=4,
            allow_redirects=False,
        )
        if response.status_code in (401, 403):
            raise HTTPException(response.status_code, "Bạn không có quyền dùng tài nguyên AI này.")
        response.raise_for_status()
        payload = response.json()
        role = payload["role"]
        if role not in ("admin", "instructor", "student", "internal"):
            raise ValueError("Invalid authorization response")
        raw_user_id = payload.get("userId")
        user_id = raw_user_id.strip() if isinstance(raw_user_id, str) else ""
        request.state.ai_user_id = user_id
        _put_cached_read_auth(authorization, operation, course, role, user_id)
        return role
    except (requests.RequestException, KeyError, ValueError) as exc:
        # Never log the bearer header, backend body or exception text.
        logger.warning(
            "AI authorization failed: operation=%s backend_status=%s error=%s elapsed_ms=%d",
            operation, response.status_code if response is not None else "unavailable",
            type(exc).__name__, (time.monotonic() - started) * 1000,
        )
        raise HTTPException(503, "Không xác minh được quyền truy cập AI.") from exc


def ai_access(operation: str, scope: str | None = None):
    async def resolve_scope(request: Request) -> None:
        # Reject missing bearer token before parsing multipart/JSON bodies.
        if scope is not None:
            require_bearer_header(request)
        course = None
        effective_operation = operation
        if scope == "job":
            from app.services.rag.jobs import get_index_job

            job = get_index_job(request.path_params["job_id"])
            if job is None:
                raise HTTPException(404, "Không tìm thấy tác vụ lập chỉ mục.")
            course = job["course_id"]
        elif scope == "path":
            course = request.path_params["course_id"]
        elif scope == "query":
            course = request.query_params.get("course_id", "default")
        elif scope == "form":
            course = (await request.form()).get("course_id", "default")
        elif scope == "json":
            payload = await request.json()
            if not isinstance(payload, dict):
                raise HTTPException(422, "Dữ liệu yêu cầu phải là một đối tượng JSON.")
            course = payload.get("course_id", None if operation == "chat" else "default")
            if operation == "chat" and course:
                effective_operation = "read"
        if course is not None and not isinstance(course, str):
            raise HTTPException(422, "Mã học phần không hợp lệ.")
        request.state.ai_operation = effective_operation
        request.state.ai_course = course

    async def enforce(request: Request, _scope: None = Depends(resolve_scope)) -> None:
        request.state.ai_user_id = ""
        request.state.ai_role = await require_ai_access(request)

    return [Depends(enforce)]
