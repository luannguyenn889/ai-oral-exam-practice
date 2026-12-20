"""Router quản lý tệp giáo trình (upload, preview, tải xuống, xóa) và vòng đời thư mục học phần RAG."""

from __future__ import annotations

import os
import urllib.parse
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, RedirectResponse, Response, StreamingResponse
from pydantic import BaseModel, Field

from app.config import settings
from app.schemas.rag_schema import OcrPageLayoutResponse
from app.services.rag.ocr_layout_cache import get_or_compute_ocr_page_layout
from app.services.rag.pdf_extractor import (
    locate_excerpt_page_in_pdf,
    ocr_single_pdf_page_layout,
)
from app.routers.rag_access import ai_access
from starlette.concurrency import run_in_threadpool
from app.schemas.rag_schema import (
    CourseRagConfigResponse,
    CourseRagConfigUpdateRequest,
    RagIndexResponse,
)
from app.services import rag_service
from app.services.rag.document_preview import (
    build_document_text_preview,
    invalidate_text_preview_cache,
)
from app.services.rag.document_storage import (
    ALLOWED_DOCUMENT_EXTENSIONS,
    DOCUMENT_MEDIA_TYPES,
    StoredDocument,
    get_document_storage,
    normalize_relative_path,
)
from app.services.rag.office_preview import (
    LibreOfficeBusyError,
    LibreOfficeUnavailableError,
    get_cached_office_pdf,
    get_or_convert_office_pdf,
    invalidate_office_preview_cache,
    is_office_preview_supported,
)

router = APIRouter()

ALLOWED_EXTENSIONS = set(ALLOWED_DOCUMENT_EXTENSIONS)
_DOCUMENT_MEDIA_TYPES = dict(DOCUMENT_MEDIA_TYPES)


_RANGE_STREAM_CHUNK_SIZE = 65_536


def _parse_single_byte_range(range_header: str, file_size: int) -> Optional[tuple[int, int]]:
    """Phân tích header HTTP Range (RFC 9110) cho 1 khoảng byte; trả None nếu không hợp lệ."""
    if not range_header or file_size <= 0:
        return None
    raw = range_header.strip()
    if not raw.lower().startswith("bytes="):
        return None
    spec = raw[6:].strip()
    if "," in spec:
        # Không hỗ trợ multi-range (PDF.js chỉ dùng single-range); fallback trả toàn bộ file 200
        return None
    if "-" not in spec:
        return None
    start_s, end_s = spec.split("-", 1)
    start_s, end_s = start_s.strip(), end_s.strip()
    try:
        if start_s == "":
            # Suffix range: bytes=-N
            suffix = int(end_s)
            if suffix <= 0:
                return None
            start = max(0, file_size - suffix)
            end = file_size - 1
        else:
            start = int(start_s)
            end = int(end_s) if end_s else file_size - 1
            if start < 0 or end < start or start >= file_size:
                return None
            end = min(end, file_size - 1)
    except ValueError:
        return None
    return start, end


def _iter_file_range(path: Path, start: int, end: int):
    remaining = end - start + 1
    with open(path, "rb") as f:
        f.seek(start)
        while remaining > 0:
            chunk = f.read(min(_RANGE_STREAM_CHUNK_SIZE, remaining))
            if not chunk:
                break
            remaining -= len(chunk)
            yield chunk


def _build_range_file_response(
    request: Optional[Request],
    path: Path,
    media_type: str,
    base_headers: dict[str, str],
) -> Response:
    """Trả tệp hỗ trợ đầy đủ HEAD, HTTP Range (206 Partial Content / 416) và streaming theo khối 64KB."""
    file_size = path.stat().st_size
    headers = {
        **base_headers,
        "Accept-Ranges": "bytes",
    }
    etag = headers.get("ETag")

    if request is not None and request.method == "HEAD":
        return Response(
            status_code=200,
            media_type=media_type,
            headers={**headers, "Content-Length": str(file_size)},
        )

    range_header = request.headers.get("range") if request is not None else None
    if range_header and file_size > 0:
        if_range = (request.headers.get("if-range") or "").strip() if request is not None else ""
        if not if_range or (etag and if_range == etag):
            if "," not in range_header:
                parsed = _parse_single_byte_range(range_header, file_size)
                if parsed is None:
                    return Response(
                        status_code=416,
                        headers={
                            **headers,
                            "Content-Range": f"bytes */{file_size}",
                        },
                    )
                start, end = parsed
                content_length = end - start + 1
                return StreamingResponse(
                    _iter_file_range(path, start, end),
                    status_code=206,
                    media_type=media_type,
                    headers={
                        **headers,
                        "Content-Range": f"bytes {start}-{end}/{file_size}",
                        "Content-Length": str(content_length),
                    },
                )

    return FileResponse(
        path=str(path),
        media_type=media_type,
        headers=headers,
    )


def _resolve_course_document(course_id: str, filename: str) -> tuple[Path, StoredDocument]:
    """Kiểm tra hợp lệ, đảm bảo tệp sẵn sàng trên đĩa cục bộ (tự kéo từ R2 khi cache miss) hoặc báo lỗi 404."""
    try:
        norm_rel = normalize_relative_path(filename)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    storage = get_document_storage()
    try:
        stored_doc = storage.stat_document(course_id, norm_rel)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if stored_doc is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy tài liệu: {norm_rel}")

    try:
        local_path = storage.ensure_local_file(course_id, norm_rel, doc=stored_doc)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy tài liệu: {norm_rel}") from exc
    return local_path, stored_doc


async def _save_uploaded_document(course_id: str, file: UploadFile) -> StoredDocument:
    """Kiểm tra định dạng/dung lượng và lưu tệp giáo trình lên kho lưu trữ chính (R2 hoặc Local)."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="Tên file không hợp lệ.")
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Chỉ hỗ trợ định dạng {', '.join(sorted(ALLOWED_EXTENSIONS))}.",
        )

    safe_name = Path(file.filename).name
    max_bytes = max(1, int(getattr(settings, "max_upload_size_mb", 50) or 50)) * 1024 * 1024

    content = await file.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Kích thước file vượt quá giới hạn cho phép ({settings.max_upload_size_mb} MB).",
        )

    storage = get_document_storage()
    content_type = _DOCUMENT_MEDIA_TYPES.get(
        ext, getattr(file, "content_type", None) or "application/octet-stream"
    )
    stored_doc = await run_in_threadpool(
        storage.put_document,
        course_id=course_id,
        relative_path=safe_name,
        content=content,
        content_type=content_type,
    )
    return stored_doc


@router.post("/upload/file", dependencies=ai_access("write", "form"))
async def upload_document_only(
    course_id: str = Form(default="default"),
    file: UploadFile = File(...),
) -> dict[str, object]:
    """Chỉ lưu tệp giáo trình lên kho lưu trữ chính (không chạy lập chỉ mục đồng bộ).

    UI có thể tải nhiều tệp lần lượt rồi kích hoạt 1 tác vụ chạy nền `/ai/rag/index/start`
    để tách biệt hoàn toàn pha truyền tệp (HTTP) với pha xử lý RAG (chạy nền chịu được chuyển tab/đăng xuất).
    """
    try:
        stored_doc = await _save_uploaded_document(course_id, file)
        return {
            "course_id": rag_service.normalize_course_id(course_id),
            "filename": stored_doc.relative_path,
            "size_bytes": stored_doc.size_bytes,
            "storage_backend": stored_doc.storage_backend,
            "object_key": stored_doc.object_key,
            "status": "uploaded",
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Lỗi khi lưu tài liệu lên máy chủ: {exc}"
        ) from exc


@router.post("/upload", response_model=RagIndexResponse, dependencies=ai_access("write", "form"))
async def upload_and_index_document(
    course_id: str = Form(default="default"),
    force_reindex: bool = Form(default=False),
    embedding_provider: Optional[str] = Form(default=None),
    chunking_strategy: Optional[str] = Form(default=None),
    file: UploadFile = File(...),
) -> RagIndexResponse:
    try:
        await _save_uploaded_document(course_id, file)
        resolved_provider = embedding_provider if isinstance(embedding_provider, str) else None
        resolved_strategy = chunking_strategy if isinstance(chunking_strategy, str) else None
        result = await run_in_threadpool(
            rag_service.index_documents,
            course_id=course_id,
            force_reindex=force_reindex,
            embedding_provider=resolved_provider,
            chunking_strategy=resolved_strategy,
        )
        return RagIndexResponse(**result)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Lỗi khi tải lên và lập chỉ mục tài liệu: {exc}"
        ) from exc


@router.get("/courses/{course_id}/config", response_model=CourseRagConfigResponse, dependencies=ai_access("read", "path"))
def get_course_rag_config_endpoint(course_id: str) -> CourseRagConfigResponse:
    cfg = rag_service.get_course_rag_config(course_id)
    return CourseRagConfigResponse(
        course_id=cfg["course_id"],
        embedding_provider=cfg["embedding_provider"],
        chunking_strategy=cfg["chunking_strategy"],
        embedding_model=rag_service.get_active_embedding_name(cfg["embedding_provider"]),
        reranker_provider=cfg["reranker_provider"],
        reranker_model=rag_service.get_active_reranker_name(cfg["reranker_provider"]),
    )


@router.put("/courses/{course_id}/config", response_model=CourseRagConfigResponse, dependencies=ai_access("write", "path"))
def update_course_rag_config_endpoint(
    course_id: str,
    request: CourseRagConfigUpdateRequest,
) -> CourseRagConfigResponse:
    cfg = rag_service.set_course_rag_config(
        course_id=course_id,
        embedding_provider=request.embedding_provider,
        chunking_strategy=request.chunking_strategy,
        reranker_provider=request.reranker_provider,
    )
    return CourseRagConfigResponse(
        course_id=cfg["course_id"],
        embedding_provider=cfg["embedding_provider"],
        chunking_strategy=cfg["chunking_strategy"],
        embedding_model=rag_service.get_active_embedding_name(cfg["embedding_provider"]),
        reranker_provider=cfg["reranker_provider"],
        reranker_model=rag_service.get_active_reranker_name(cfg["reranker_provider"]),
    )


@router.get("/documents/{course_id}/{filename:path}/preview", dependencies=ai_access("read", "path"))
def preview_course_document(
    course_id: str,
    filename: str,
    around_page: Optional[int] = Query(
        default=None, ge=1, description="Chỉ đọc nhanh cửa sổ trang PDF quanh trang này"
    ),
    page_radius: int = Query(
        default=3, ge=0, le=10, description="Số trang đọc thêm mỗi phía quanh around_page"
    ),
) -> dict[str, object]:
    target_path, stored_doc = _resolve_course_document(course_id, filename)
    digest = get_document_storage().get_content_sha256(course_id, stored_doc.relative_path, doc=stored_doc)
    try:
        return build_document_text_preview(
            course_id=course_id,
            target_path=target_path,
            stored_doc=stored_doc,
            around_page=around_page,
            page_radius=page_radius,
            content_sha256=digest,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Lỗi khi đọc nội dung tài liệu: {exc}"
        ) from exc


@router.api_route(
    "/documents/{course_id}/{filename:path}/preview-pdf",
    methods=["GET", "HEAD"],
    dependencies=ai_access("read", "path"),
)
def preview_course_document_as_pdf(
    course_id: str,
    filename: str,
    request: Request = None,  # type: ignore[assignment]
) -> Response:
    """Trả về bản PDF xem trước cho .pdf gốc hoặc file Office (.docx, .pptx) qua LibreOffice (hỗ trợ Range Request)."""
    target_path, stored_doc = _resolve_course_document(course_id, filename)
    safe_name = stored_doc.relative_path
    ext = target_path.suffix.lower()
    digest = get_document_storage().get_content_sha256(course_id, safe_name, doc=stored_doc)

    if ext == ".pdf":
        pdf_path = target_path
    elif is_office_preview_supported(ext):
        try:
            pdf_path = get_or_convert_office_pdf(course_id, target_path, content_sha256=digest)
        except LibreOfficeUnavailableError as exc:
            raise HTTPException(status_code=501, detail=str(exc)) from exc
        except LibreOfficeBusyError as exc:
            raise HTTPException(
                status_code=503,
                detail=str(exc),
                headers={"Retry-After": "5"},
            ) from exc
        except Exception as exc:
            raise HTTPException(
                status_code=500, detail=f"Lỗi khi chuyển đổi tài liệu sang PDF: {exc}"
            ) from exc
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Định dạng {ext or 'không rõ'} không hỗ trợ xem trước dưới dạng PDF.",
        )

    encoded_name = urllib.parse.quote(f"{Path(safe_name).stem}.pdf")
    return _build_range_file_response(
        request=request,
        path=pdf_path,
        media_type="application/pdf",
        base_headers={
            "Content-Disposition": f"inline; filename*=UTF-8''{encoded_name}",
            "Cache-Control": "private, max-age=0, must-revalidate",
            "ETag": f'"{digest[:32]}"',
        },
    )


class LocatePdfPageRequest(BaseModel):
    excerpt: str = Field(..., min_length=1, max_length=4000)
    position_ratio: Optional[float] = Field(default=None, ge=0.0, le=1.0)


@router.post(
    "/documents/{course_id}/{filename:path}/locate-pdf-page",
    dependencies=ai_access("read", "path"),
)
def locate_course_document_pdf_page(
    course_id: str,
    filename: str,
    payload: LocatePdfPageRequest,
) -> dict[str, object]:
    """Định vị nhanh số trang (1-based) chứa đoạn trích trên PDF gốc hoặc PDF cache của Office (không gọi LibreOffice)."""
    target_path, stored_doc = _resolve_course_document(course_id, filename)
    ext = target_path.suffix.lower()

    if ext == ".pdf":
        pdf_path = target_path
    elif is_office_preview_supported(ext):
        digest = get_document_storage().get_content_sha256(
            course_id, stored_doc.relative_path, doc=stored_doc
        )
        cached_pdf = get_cached_office_pdf(course_id, digest)
        if cached_pdf is None:
            return {"found": False, "page": None, "total_pages": 0, "cached": False}
        pdf_path = cached_pdf
    else:
        return {"found": False, "page": None, "total_pages": 0, "cached": False}

    try:
        matched_page, total_pages = locate_excerpt_page_in_pdf(
            str(pdf_path),
            payload.excerpt,
            position_ratio=payload.position_ratio,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Không thể định vị trang PDF cho đoạn trích: {exc}"
        ) from exc

    return {
        "found": matched_page is not None,
        "page": matched_page,
        "total_pages": total_pages,
        "cached": True,
    }


@router.get("/documents/{course_id}/{filename:path}/presigned-url", dependencies=ai_access("read", "path"))
def get_course_document_presigned_url(
    course_id: str,
    filename: str,
    download: bool = Query(default=False, description="True để tải xuống (attachment), False để xem trực tiếp (inline)"),
    expires_minutes: Optional[int] = Query(default=None, ge=1, le=1440, description="Thời hạn hiệu lực của Presigned URL (phút)"),
) -> dict[str, object]:
    """Tạo Presigned GET URL trực tiếp từ Cloudflare R2 cho tài liệu (nếu đang bật R2)."""
    try:
        norm_rel = normalize_relative_path(filename)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    storage = get_document_storage()
    stored_doc = storage.stat_document(course_id, norm_rel)
    if stored_doc is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy tài liệu: {norm_rel}")

    presigned_url = storage.create_presigned_get_url(
        course_id=course_id,
        relative_path=norm_rel,
        inline=not download,
        expires_minutes=expires_minutes,
    )
    fallback_path = (
        f"/ai/rag/documents/{urllib.parse.quote(course_id, safe='')}/"
        f"{urllib.parse.quote(norm_rel, safe='/')}"
    )
    return {
        "course_id": rag_service.normalize_course_id(course_id),
        "filename": norm_rel,
        "storage_backend": stored_doc.storage_backend,
        "object_key": stored_doc.object_key,
        "url": presigned_url or fallback_path,
        "is_presigned": presigned_url is not None,
        "expires_minutes": expires_minutes or settings.r2_presign_minutes if presigned_url else None,
    }


@router.get("/documents/{course_id}/{filename:path}/ocr-layout",
            response_model=OcrPageLayoutResponse, dependencies=ai_access("read", "path"))
def get_course_document_ocr_layout(course_id: str, filename: str, page: int = Query(..., ge=1)):
    path, doc = _resolve_course_document(course_id, filename)
    if not doc.relative_path.lower().endswith(".pdf"):
        raise HTTPException(400, "OCR chỉ hỗ trợ PDF.")
    digest = get_document_storage().get_content_sha256(course_id, doc.relative_path, doc=doc)
    try:
        return get_or_compute_ocr_page_layout(
            course_id, digest, page, lambda: ocr_single_pdf_page_layout(str(path), page)
        )
    except IndexError as exc:
        raise HTTPException(422, "Trang nằm ngoài phạm vi PDF.") from exc
    except (RuntimeError, OSError) as exc:
        raise HTTPException(503, "Không thể nhận diện chữ trên trang PDF.") from exc


@router.api_route(
    "/documents/{course_id}/{filename:path}",
    methods=["GET", "HEAD"],
    response_model=None,
    dependencies=ai_access("read", "path"),
)
def download_or_open_course_document(
    course_id: str,
    filename: str,
    redirect: bool = Query(
        default=False,
        description="Nếu True và đang bật R2, chuyển hướng 307 sang Presigned GET URL trên Cloudflare R2",
    ),
    download: bool = Query(default=False, description="True để ép tải xuống (attachment)"),
    request: Request = None,  # type: ignore[assignment]
):
    if redirect:
        try:
            norm_rel = normalize_relative_path(filename)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        storage = get_document_storage()
        stored_doc = storage.stat_document(course_id, norm_rel)
        if stored_doc is None:
            raise HTTPException(status_code=404, detail=f"Không tìm thấy tài liệu: {norm_rel}")
        presigned_url = storage.create_presigned_get_url(
            course_id=course_id,
            relative_path=norm_rel,
            inline=not download,
        )
        if presigned_url:
            return RedirectResponse(url=presigned_url, status_code=307)

    target_path, stored_doc = _resolve_course_document(course_id, filename)
    safe_name = stored_doc.relative_path
    digest = get_document_storage().get_content_sha256(course_id, safe_name, doc=stored_doc)
    media_type = _DOCUMENT_MEDIA_TYPES.get(
        target_path.suffix.lower(), "application/octet-stream"
    )
    encoded_name = urllib.parse.quote(Path(safe_name).name)
    disposition = "attachment" if download else "inline"
    return _build_range_file_response(
        request=request,
        path=target_path,
        media_type=media_type,
        base_headers={
            "Content-Disposition": f"{disposition}; filename*=UTF-8''{encoded_name}",
            "Cache-Control": "private, max-age=0, must-revalidate",
            "ETag": f'"{digest[:32]}"',
        },
    )


class CourseFolderSyncRequest(BaseModel):
    course_code: str = Field(..., min_length=1, description="Mã học phần chuẩn hóa (VD: IT2030)")
    old_code: Optional[str] = Field(default=None, description="Mã học phần cũ nếu đang đổi mã")
    legacy_id: Optional[str] = Field(default=None, description="UUID cũ nếu cần gom tài liệu về mã học phần")


@router.post("/courses/sync-folder", dependencies=ai_access("internal"))
def sync_course_folder(request: CourseFolderSyncRequest) -> dict[str, object]:
    """Tạo, đổi tên hoặc di chuyển thư mục lưu trữ tài liệu RAG theo mã học phần."""
    try:
        if request.old_code and request.old_code.strip().upper() != request.course_code.strip().upper():
            return rag_service.rename_course_folder(
                old_code=request.old_code,
                new_code=request.course_code,
                legacy_id=request.legacy_id,
            )
        return rag_service.ensure_course_folder(
            course_code=request.course_code,
            legacy_id=request.legacy_id,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Lỗi khi đồng bộ thư mục học phần: {exc}"
        ) from exc


@router.delete("/courses/{course_code}", dependencies=ai_access("internal"))
def delete_course_rag_folder(
    course_code: str,
    legacy_id: Optional[str] = Query(default=None, description="UUID cũ của học phần nếu có"),
) -> dict[str, object]:
    """Xóa thư mục tài liệu và toàn bộ dữ liệu RAG của học phần."""
    try:
        invalidate_office_preview_cache(course_code)
        invalidate_text_preview_cache(course_code)
        return rag_service.delete_course_folder(course_code=course_code, legacy_id=legacy_id)
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Lỗi khi xóa kho tài liệu học phần: {exc}"
        ) from exc


@router.delete("/documents/{course_id}/{filename:path}", response_model=RagIndexResponse, dependencies=ai_access("write", "path"))
def delete_course_document(course_id: str, filename: str) -> RagIndexResponse:
    try:
        norm_rel = normalize_relative_path(filename)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    storage = get_document_storage()
    stored_doc = storage.stat_document(course_id, norm_rel)
    if stored_doc is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy tài liệu: {norm_rel}")

    try:
        try:
            digest = storage.get_content_sha256(course_id, norm_rel, doc=stored_doc)
        except Exception:
            digest = None
        invalidate_office_preview_cache(course_id, content_sha256=digest)
        invalidate_text_preview_cache(course_id, content_sha256=digest)
        storage.delete_document(course_id, norm_rel)
        result = rag_service.index_documents(course_id=course_id, force_reindex=False)
        return RagIndexResponse(**result)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Lỗi khi xóa tài liệu: {exc}") from exc
