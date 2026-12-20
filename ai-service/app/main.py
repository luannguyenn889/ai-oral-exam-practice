"""Điểm khởi động chính của AI Service (FastAPI).

Nhiệm vụ:
- Khởi tạo ứng dụng FastAPI và cấu hình CORS cho phép Frontend Angular gọi trực tiếp.
- Quản lý vòng đời (lifespan): tự động khởi tạo thư mục lưu giáo trình và ChromaDB.
- Ghi nhận nhật ký (logging middleware): theo dõi mọi HTTP request/response ra terminal.
- Gắn kết các router chức năng:
    + /ai/transcriptions: Chuyển giọng nói thành văn bản (STT) và sửa lỗi thuật ngữ CNTT.
    + /ai/evaluations: Chấm điểm câu trả lời vấn đáp kết hợp Rubric và RAG.
    + /ai/rag: Quản lý kho giáo trình, lập chỉ mục và tìm kiếm ngữ nghĩa.
- Cung cấp endpoint kiểm tra tình trạng dịch vụ (/health và /ai/health).
"""

import threading
import time
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.config import (
    AVAILABLE_LLM_MODELS,
    build_available_stt_providers,
    get_default_stt_model_for_provider,
    persist_default_llm_model,
    persist_stt_config,
    settings,
)
from app.routers import evaluations, question_import, rag, transcriptions, tts
from app.services import rag_service, stt_service
from app.services.gemini_client import get_gemini_api_keys, has_gemini_api_key
from app.services.groq_client import get_groq_api_keys, has_groq_api_key
from app.services.rag.document_storage import get_document_storage
from app.routers.rag_access import ai_access


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.resolved_documents_dir.mkdir(parents=True, exist_ok=True)
    settings.resolved_documents_cache_dir.mkdir(parents=True, exist_ok=True)
    settings.resolved_chroma_db_dir.mkdir(parents=True, exist_ok=True)
    settings.resolved_tts_cache_dir.mkdir(parents=True, exist_ok=True)
    storage = get_document_storage()
    storage_desc = (
        f"R2(bucket={settings.r2_bucket}, prefix={settings.r2_documents_prefix}, cache={settings.resolved_documents_cache_dir})"
        if storage.backend_name == "r2"
        else f"Local({settings.resolved_documents_dir})"
    )
    print(
        f"[AI-SERVICE] Khoi dong thanh cong! DocumentStorage={storage_desc} | "
        f"ChromaDB={settings.resolved_chroma_db_dir}",
        flush=True,
    )
    threading.Thread(target=rag_service.warmup_rag_background, daemon=True).start()
    yield


app = FastAPI(
    title="Oral Exam AI Service",
    version="0.2.0",
    description=(
        "Microservice xử lý Nhận dạng giọng nói (STT), Chuẩn hóa thuật ngữ CNTT, "
        "Truy xuất Giáo trình Hybrid RAG (Dense + BM25 + RRF) và Chấm điểm theo Rubric."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=[
        "Accept-Ranges",
        "Content-Range",
        "Content-Length",
        "Content-Disposition",
        "ETag",
        "Retry-After",
        "X-TTS-Voice",
        "X-TTS-Cache",
    ],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_ts = time.perf_counter()
    print(f"\n---> [FASTAPI REQUEST] {request.method} {request.url.path}", flush=True)
    response = await call_next(request)
    elapsed_ms = int((time.perf_counter() - start_ts) * 1000)
    print(
        f"<--- [FASTAPI RESPONSE] {request.method} {request.url.path} "
        f"-> Status {response.status_code} ({elapsed_ms} ms)",
        flush=True,
    )
    return response


app.include_router(transcriptions.router)
app.include_router(evaluations.router)
app.include_router(rag.router)
app.include_router(question_import.router)
app.include_router(tts.router)


class AiConfigUpdateRequest(BaseModel):
    default_llm_model: str | None = Field(default=None, min_length=1, max_length=100)
    default_stt_provider: str | None = Field(default=None, min_length=1, max_length=40)
    default_stt_model: str | None = Field(default=None, max_length=120)


def _build_ai_config_payload() -> dict[str, Any]:
    stt_runtime = stt_service.get_stt_runtime_info()
    device = str(stt_runtime.get("device") or "cpu")
    effective_stt_model = (
        settings.default_stt_model.strip()
        or get_default_stt_model_for_provider(settings.default_stt_provider, device=device)
    )
    return {
        "default_llm_model": settings.default_llm_model,
        "available_llm_models": AVAILABLE_LLM_MODELS,
        "default_stt_provider": settings.default_stt_provider,
        "default_stt_model": effective_stt_model,
        "available_stt_providers": build_available_stt_providers(device=device),
        "stt_runtime": stt_runtime,
    }


@app.get("/ai/config", tags=["operations"])
def get_ai_config() -> dict[str, Any]:
    return _build_ai_config_payload()


@app.put("/ai/config", tags=["operations"], dependencies=ai_access("admin"))
def update_ai_config(payload: AiConfigUpdateRequest) -> dict[str, Any]:
    if (
        payload.default_llm_model is None
        and payload.default_stt_provider is None
        and payload.default_stt_model is None
    ):
        raise HTTPException(
            status_code=400,
            detail="Cần truyền ít nhất một cấu hình để cập nhật (default_llm_model hoặc default_stt_provider).",
        )

    try:
        if payload.default_llm_model is not None:
            persist_default_llm_model(payload.default_llm_model)
            try:
                from app.services.rag.query_expansion import _llm_translate_search_query

                _llm_translate_search_query.cache_clear()
            except Exception:
                pass

        if payload.default_stt_provider is not None or payload.default_stt_model is not None:
            target_provider = payload.default_stt_provider or settings.default_stt_provider
            target_model = (
                payload.default_stt_model
                if payload.default_stt_model is not None
                else settings.default_stt_model
            )
            persist_stt_config(target_provider, target_model)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return _build_ai_config_payload()


@app.get("/health", tags=["operations"])
@app.get("/ai/health", tags=["operations"])
def health() -> dict[str, Any]:
    stt_runtime = stt_service.get_stt_runtime_info()
    device = str(stt_runtime.get("device") or "cpu")
    effective_stt_model = (
        settings.default_stt_model.strip()
        or get_default_stt_model_for_provider(settings.default_stt_provider, device=device)
    )
    return {
        "status": "UP",
        "service": "ai-service",
        "version": "0.2.0",
        "default_stt_provider": settings.default_stt_provider,
        "default_stt_model": effective_stt_model,
        "stt_device": device,
        "faster_whisper_installed": bool(stt_runtime.get("faster_whisper_installed")),
        "default_llm_model": settings.default_llm_model,
        "embedding_provider": settings.embedding_provider,
        "embedding_model": settings.embedding_model_name,
        "document_storage_backend": settings.active_document_storage_backend,
        "r2_documents_configured": settings.is_r2_configured,
        "gemini_key_configured": has_gemini_api_key(),
        "gemini_keys_count": len(get_gemini_api_keys()),
        "groq_key_configured": has_groq_api_key(),
        "groq_keys_count": len(get_groq_api_keys()),
    }
