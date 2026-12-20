"""Router định tuyến các API chuyển giọng nói thành văn bản (STT) và chuẩn hóa chính tả.

Nhiệm vụ:
- POST /ai/transcriptions/upload:
    + Tiếp nhận file ghi âm được upload trực tiếp từ Frontend (MediaRecorder .webm, .wav, .mp3).
    + Chuyển tiếp tới stt_service để chạy pipeline STT (Groq/Gemini/Whisper/Mock).
    + Tự động gọi Gemini sửa lỗi chính tả & chuẩn hóa thuật ngữ chuyên ngành CNTT theo ngữ cảnh câu hỏi/rubric.
- POST /ai/transcriptions/upload/stream:
    + Phiên bản SSE streaming của upload, yêu cầu quyền `read` theo `course_id`.
- POST /ai/transcriptions:
    + Chỉ dành cho hệ thống nội bộ (`internal`), nhận đường dẫn file âm thanh nằm trong thư mục audio được phép.
- POST /ai/transcriptions/correct:
    + Cho phép người dùng đã đăng nhập yêu cầu AI chạy lại bước hiệu đính chính tả và chuẩn hóa thuật ngữ.
"""

import os
import tempfile
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import StreamingResponse

from app.config import settings
from app.routers.rag_access import ai_access
from app.schemas.stt_schema import (
    SpellCorrectionRequest,
    SpellCorrectionResponse,
    SttProviderLiteral,
    TranscriptionRequest,
    TranscriptionResponse,
)
from app.services import stt_service
from app.services.rate_limit import (
    acquire_stt_slot,
    get_rate_limit_key,
    rate_limit,
    read_upload_with_limit,
    release_stt_slot,
)
from app.services.sse_utils import ProgressEmitter, stream_sync_task

router = APIRouter(prefix="/ai/transcriptions", tags=["transcriptions"])


def _resolve_safe_audio_path(raw_path: str) -> str:
    """Chỉ cho phép đọc file nằm trong thư mục audio được cấu hình."""
    cleaned = (raw_path or "").strip()
    if not cleaned or "\x00" in cleaned:
        raise HTTPException(status_code=400, detail="Đường dẫn file âm thanh không hợp lệ.")
    base_dir = settings.resolved_audio_dir.resolve()
    raw = Path(cleaned)
    candidate = raw.resolve() if raw.is_absolute() else (base_dir / raw).resolve()
    if not candidate.is_relative_to(base_dir):
        raise HTTPException(
            status_code=400,
            detail="Đường dẫn file âm thanh nằm ngoài thư mục được phép.",
        )
    return str(candidate)


def _validate_audio_duration(audio_path: str) -> None:
    """Chặn file âm thanh có thời lượng vượt quá giới hạn cấu hình."""
    max_seconds = settings.max_audio_duration_seconds
    if max_seconds <= 0:
        return
    duration_sec = stt_service.get_audio_duration(audio_path)
    if duration_sec > max_seconds:
        max_minutes = max(1, int(round(max_seconds / 60)))
        raise HTTPException(
            status_code=400,
            detail=f"Thời lượng âm thanh vượt quá giới hạn cho phép ({max_minutes} phút).",
        )


def _remove_temp_file(path: str) -> None:
    if path and os.path.exists(path):
        try:
            os.remove(path)
        except OSError:
            pass


def _max_audio_bytes() -> int:
    return max(1, settings.max_audio_upload_mb) * 1024 * 1024


@router.post(
    "/correct",
    response_model=SpellCorrectionResponse,
    dependencies=[*ai_access("speech"), rate_limit("correct")],
)
def correct_transcript_text(request: SpellCorrectionRequest) -> SpellCorrectionResponse:
    try:
        effective_model = (
            request.correction_model or settings.default_llm_model or "gemini-3.5-flash-lite"
        ).strip()
        print(
            f"[AI-SERVICE][SPELL-CORRECT] Chuan hoa thuat ngu CNTT bang {effective_model}...",
            flush=True,
        )
        corrected = stt_service.correct_transcript_with_gemini(
            transcript=request.transcript,
            question=request.question_text,
            rubric_summary=request.rubric_summary,
            gemini_model=effective_model,
        )
        print(f"   + Sau hieu dinh: {corrected[:120]}...", flush=True)
        return SpellCorrectionResponse(
            raw_transcript=request.transcript,
            corrected_transcript=corrected,
            correction_model=effective_model,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Lỗi khi sửa lỗi chính tả bằng AI: {exc}"
        ) from exc


@router.post(
    "",
    response_model=TranscriptionResponse,
    dependencies=ai_access("internal"),
)
def transcribe_from_path(request: TranscriptionRequest) -> TranscriptionResponse:
    safe_audio_path = _resolve_safe_audio_path(request.audio_path)
    if (request.stt_provider or "").strip().lower() != "mock":
        _validate_audio_duration(safe_audio_path)
    try:
        print(
            f"[AI-SERVICE][STT] Nhan yeu cau STT tu path={safe_audio_path} | Provider={request.stt_provider}",
            flush=True,
        )
        result = stt_service.run_transcription_pipeline(
            audio_path=safe_audio_path,
            question_text=request.question_text,
            rubric_summary=request.rubric_summary,
            stt_provider=request.stt_provider,
            stt_model_name=request.stt_model_name,
            enable_spell_correction=request.enable_spell_correction,
            correction_model=request.correction_model,
        )
        return TranscriptionResponse(**result)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve)) from ve
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Lỗi khi nhận dạng giọng nói: {exc}") from exc


@router.post(
    "/upload",
    response_model=TranscriptionResponse,
    dependencies=[*ai_access("speech"), rate_limit("stt")],
)
async def transcribe_uploaded_audio(
    request: Request,
    file: UploadFile = File(...),
    question_text: str = Form(default=""),
    rubric_summary: str = Form(default=""),
    stt_provider: Optional[SttProviderLiteral] = Form(default=None),
    stt_model_name: Optional[str] = Form(default=None),
    enable_spell_correction: bool = Form(default=True),
    correction_model: Optional[str] = Form(default=None),
) -> TranscriptionResponse:
    content = await read_upload_with_limit(file, _max_audio_bytes())
    ext = os.path.splitext(file.filename or "audio.webm")[1] or ".webm"
    with tempfile.NamedTemporaryFile(suffix=ext, prefix="oral_upload_", delete=False) as tmp:
        temp_path = tmp.name
        tmp.write(content)

    user_key = get_rate_limit_key(request)
    slot_acquired = False
    try:
        if (stt_provider or "").strip().lower() != "mock":
            _validate_audio_duration(temp_path)
        acquire_stt_slot(user_key)
        slot_acquired = True
        print(
            f"[AI-SERVICE][STT-UPLOAD] File={file.filename} ({len(content)} bytes) | "
            f"Provider={stt_provider} | SpellCorrection={enable_spell_correction}",
            flush=True,
        )
        result = stt_service.run_transcription_pipeline(
            audio_path=temp_path,
            question_text=question_text,
            rubric_summary=rubric_summary,
            stt_provider=stt_provider,
            stt_model_name=stt_model_name,
            enable_spell_correction=enable_spell_correction,
            correction_model=correction_model,
        )
        print(
            f"[AI-SERVICE][STT-UPLOAD DONE] Model={result['stt_model']} | "
            f"Time={result['processing_time_ms']}ms",
            flush=True,
        )
        return TranscriptionResponse(**result)
    except HTTPException:
        raise
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve)) from ve
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Lỗi khi nhận dạng giọng nói: {exc}") from exc
    finally:
        if slot_acquired:
            release_stt_slot(user_key)
        _remove_temp_file(temp_path)


@router.post(
    "/upload/stream",
    dependencies=[*ai_access("read", "form"), rate_limit("stt")],
)
async def transcribe_uploaded_audio_stream(
    request: Request,
    file: UploadFile = File(...),
    course_id: str = Form(default=""),
    session_id: str = Form(default=""),
    question_text: str = Form(default=""),
    rubric_summary: str = Form(default=""),
    stt_provider: Optional[SttProviderLiteral] = Form(default=None),
    stt_model_name: Optional[str] = Form(default=None),
    enable_spell_correction: bool = Form(default=True),
    correction_model: Optional[str] = Form(default=None),
) -> StreamingResponse:
    content = await read_upload_with_limit(file, _max_audio_bytes())
    ext = os.path.splitext(file.filename or "audio.webm")[1] or ".webm"
    with tempfile.NamedTemporaryFile(suffix=ext, prefix="oral_upload_", delete=False) as tmp:
        temp_path = tmp.name
        tmp.write(content)

    user_key = get_rate_limit_key(request)
    slot_acquired = False
    try:
        if (stt_provider or "").strip().lower() != "mock":
            _validate_audio_duration(temp_path)
        acquire_stt_slot(user_key)
        slot_acquired = True
    except BaseException:
        if slot_acquired:
            release_stt_slot(user_key)
        _remove_temp_file(temp_path)
        raise

    print(
        f"[AI-SERVICE][STT-UPLOAD-STREAM] File={file.filename} ({len(content)} bytes) | "
        f"Session={session_id or '-'} | Course={course_id or '-'} | "
        f"Provider={stt_provider} | SpellCorrection={enable_spell_correction}",
        flush=True,
    )

    def _run(emit: ProgressEmitter) -> TranscriptionResponse:
        result = stt_service.run_transcription_pipeline(
            audio_path=temp_path,
            question_text=question_text,
            rubric_summary=rubric_summary,
            stt_provider=stt_provider,
            stt_model_name=stt_model_name,
            enable_spell_correction=enable_spell_correction,
            correction_model=correction_model,
            on_progress=emit,
        )
        print(
            f"[AI-SERVICE][STT-UPLOAD-STREAM DONE] Model={result['stt_model']} | "
            f"Time={result['processing_time_ms']}ms",
            flush=True,
        )
        return TranscriptionResponse(**result)

    def _cleanup() -> None:
        release_stt_slot(user_key)
        _remove_temp_file(temp_path)

    return stream_sync_task(
        request,
        _run,
        error_prefix="Lỗi khi nhận dạng giọng nói",
        on_cleanup=_cleanup,
    )
