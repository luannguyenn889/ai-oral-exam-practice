"""Use the application server's JWT and course policy for AI requests."""

import requests
from fastapi import Depends, HTTPException, Request
from starlette.concurrency import run_in_threadpool

from app.config import settings


async def require_ai_access(request: Request) -> str:
    authorization = request.headers.get("Authorization", "")
    if not authorization.startswith("Bearer "):
        raise HTTPException(401, "Bạn cần đăng nhập.", headers={"WWW-Authenticate": "Bearer"})
    operation = request.state.ai_operation
    course = request.state.ai_course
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
        role = response.json()["role"]
        if role not in ("admin", "instructor", "student", "internal"):
            raise ValueError("Invalid authorization response")
        return role
    except (requests.RequestException, KeyError, ValueError) as exc:
        raise HTTPException(503, "Không xác minh được quyền truy cập AI.") from exc


def ai_access(operation: str, scope: str | None = None):
    async def resolve_scope(request: Request) -> None:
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
        request.state.ai_role = await require_ai_access(request)

    return [Depends(enforce)]
