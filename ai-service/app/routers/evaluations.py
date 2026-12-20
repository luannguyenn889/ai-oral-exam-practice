"""Router định tuyến API chấm điểm câu trả lời vấn đáp (Grading & Evaluation).

Nhiệm vụ:
- POST /ai/evaluations:
    + Tiếp nhận thông tin bài làm: session_id, course_id, câu hỏi, đáp án tham chiếu, transcript bài làm của sinh viên, danh sách tiêu chí Rubric và cấu hình RAG.
    + Điều phối tới grading_service để thực hiện truy xuất giáo trình chuẩn (RAG Context) và gọi LLM (Gemini) chấm điểm chi tiết.
    + Trả về kết quả có cấu trúc: điểm tổng, điểm từng tiêu chí kèm bằng chứng (evidence), điểm mạnh, thiếu sót, gợi ý cải thiện và danh sách đoạn trích dẫn giáo trình RAG.
"""

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse

from app.config import settings
from app.routers.rag_access import ai_access
from app.schemas.eval_schema import EvaluationRequest, EvaluationResponse
from app.schemas.grading_output import GradingOutputInvalidError
from app.services import grading_service
from app.services.sse_utils import ProgressEmitter, stream_sync_task

router = APIRouter(prefix="/ai/evaluations", tags=["evaluations"])


@router.post("", response_model=EvaluationResponse, dependencies=ai_access("read", "json"))
def evaluate_submission(request: EvaluationRequest) -> EvaluationResponse:
    try:
        effective_model = (request.llm_model or settings.default_llm_model or "gemini-3.5-flash-lite").strip()
        print(
            f"[AI-SERVICE][EVALUATION] Bat dau cham diem | Session={request.session_id} | "
            f"Course={request.course_id} | Model={effective_model} | "
            f"RAG={request.rag_config.enabled} ({request.rag_config.search_mode}, top_k={request.rag_config.top_k})",
            flush=True,
        )
        print(f"   + Cau hoi    : {request.question[:120]}...", flush=True)
        result = grading_service.evaluate_oral_answer(request)
        print(
            f"[AI-SERVICE][EVALUATION DONE] Tong diem: {result.total_score}/{result.max_score} | "
            f"RAG Chunks={len(result.rag_references)} | Time={result.metadata.processing_time_ms}ms",
            flush=True,
        )
        return result
    except GradingOutputInvalidError as goi:
        print(
            f"[AI-SERVICE][EVALUATION ERROR 502] {goi.code} (attempts={goi.attempts}): "
            f"{'; '.join(goi.validation_errors)[:300]}",
            flush=True,
        )
        return JSONResponse(status_code=502, content=goi.to_payload())
    except ValueError as ve:
        print(f"[AI-SERVICE][EVALUATION ERROR 400] {ve}", flush=True)
        raise HTTPException(status_code=400, detail=str(ve)) from ve
    except Exception as exc:
        print(f"[AI-SERVICE][EVALUATION ERROR 500] {exc}", flush=True)
        raise HTTPException(status_code=500, detail=f"Lỗi khi chấm điểm AI: {exc}") from exc


@router.post("/stream", dependencies=ai_access("read", "json"))
async def evaluate_submission_stream(
    http_request: Request,
    request: EvaluationRequest,
) -> StreamingResponse:
    effective_model = (request.llm_model or settings.default_llm_model or "gemini-3.5-flash-lite").strip()
    print(
        f"[AI-SERVICE][EVALUATION-STREAM] Bat dau cham diem | Session={request.session_id} | "
        f"Course={request.course_id} | Model={effective_model} | "
        f"RAG={request.rag_config.enabled} ({request.rag_config.search_mode}, top_k={request.rag_config.top_k})",
        flush=True,
    )

    def _run(emit: ProgressEmitter) -> EvaluationResponse:
        result = grading_service.evaluate_oral_answer(request, on_progress=emit)
        print(
            f"[AI-SERVICE][EVALUATION-STREAM DONE] Tong diem: {result.total_score}/{result.max_score} | "
            f"RAG Chunks={len(result.rag_references)} | Time={result.metadata.processing_time_ms}ms",
            flush=True,
        )
        return result

    return stream_sync_task(
        http_request,
        _run,
        error_prefix="Lỗi khi chấm điểm AI",
    )
