"""Router tiếp nhận tài liệu Word/Excel chứa ngân hàng câu hỏi để AI phân tích và bóc tách."""

from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from app.routers.rag_access import ai_access

from app.schemas.question_import_schema import (
    QuestionExtractResponse,
    RagQuestionGenerateRequest,
)
from app.services import question_extractor_service
from app.services.rag.question_generator import generate_questions_from_rag

router = APIRouter(prefix="/ai/questions", tags=["Question Batch Extraction"])

MAX_DOCUMENT_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB


@router.post(
    "/extract-document",
    response_model=QuestionExtractResponse,
    status_code=status.HTTP_200_OK,
    summary="Bóc tách câu hỏi, đáp án mẫu và Rubric từ file Word (.docx) hoặc Excel (.xlsx)",
)
async def extract_questions_from_document(
    file: UploadFile = File(..., description="File tài liệu .docx, .xlsx hoặc .txt"),
    course_id: Optional[str] = Form(None, description="Mã học phần liên kết"),
) -> QuestionExtractResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Tên file không hợp lệ.")

    lower_name = file.filename.lower()
    if lower_name.endswith(".xls"):
        raise HTTPException(
            status_code=400,
            detail="Định dạng Excel cũ (.xls) không được hỗ trợ. Vui lòng mở bằng Excel và lưu lại dưới dạng .xlsx rồi tải lên.",
        )
    if not (lower_name.endswith(".xlsx") or lower_name.endswith(".docx") or lower_name.endswith(".txt")):
        raise HTTPException(
            status_code=400,
            detail="Hệ thống chỉ hỗ trợ định dạng Excel (.xlsx), Word (.docx) hoặc Text (.txt).",
        )

    file_bytes = await file.read()
    if len(file_bytes) == 0:
        raise HTTPException(status_code=400, detail="File tải lên rỗng.")
    if len(file_bytes) > MAX_DOCUMENT_UPLOAD_BYTES:
        raise HTTPException(
            status_code=400,
            detail="Dung lượng file vượt quá giới hạn tối đa 10 MB.",
        )

    try:
        return question_extractor_service.extract_questions_from_file(
            file_bytes=file_bytes,
            file_name=file.filename,
            course_id=course_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post(
    "/generate-from-rag",
    dependencies=ai_access("write", "json"),
    response_model=QuestionExtractResponse,
    status_code=status.HTTP_200_OK,
    summary="AI tự động sinh bộ câu hỏi vấn đáp (+ đáp án mẫu & Rubric) trực tiếp từ kho tài liệu RAG của học phần",
)
def generate_questions_from_rag_endpoint(
    request: RagQuestionGenerateRequest,
) -> QuestionExtractResponse:
    try:
        return generate_questions_from_rag(
            course_id=request.course_id,
            topic=request.topic,
            source_files=request.source_files,
            num_questions=request.num_questions,
            difficulty=request.difficulty,
            answer_style=request.answer_style,
            include_rubric=request.include_rubric,
            embedding_provider=request.embedding_provider,
            reranker_provider=request.reranker_provider,
            llm_model=request.llm_model,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Lỗi khi AI sinh bộ câu hỏi từ giáo trình RAG: {exc}",
        ) from exc

