"""Dịch vụ Chấm điểm bài thi vấn đáp tự động bằng AI kết hợp Rubric và RAG.

Nhiệm vụ:
- build_grading_prompt:
    + Thiết lập System Instruction định hình vai trò Giảng viên đại học ngành CNTT khách quan, công tâm, chuyên nghiệp.
    + Tích hợp kiến thức chuẩn trích xuất từ giáo trình môn học (RAG Context).
    + Truyền danh sách tiêu chí Rubric chi tiết (tên tiêu chí, mô tả yêu cầu, thang điểm con).
    + Truyền transcript câu trả lời đã xác nhận của sinh viên để đối chiếu.
- evaluate_oral_answer:
    + Tự động kích hoạt Hybrid RAG (Dense + BM25 + RRF) lấy Top-K đoạn giáo trình chuẩn sát nhất với câu hỏi.
    + Gọi Gemini (gemini-2.5-flash / gemini-2.5-pro / Ollama gemma3:4b) với Structured Outputs (JSON Schema).
    + Trả về đánh giá từng tiêu chí, bằng chứng trích từ bài nói, điểm mạnh, điểm thiếu sót so với giáo trình, gợi ý cải thiện.
    + Hậu kiểm tra (post-validation): kiểm tra tính hợp lệ của điểm, đảm bảo không vượt quá thang điểm 10 hoặc thang điểm tiêu chí.
"""

import json
import time
from typing import Any, Callable, Optional

from app.config import settings
from app.schemas.eval_schema import (
    CriterionEvaluation,
    ErrorCitation,
    EvaluationMetadata,
    EvaluationRequest,
    EvaluationResponse,
    RagReference,
)
from app.services import rag_service
from app.services.grading_citations import (
    build_ground_truth_secondary_query as _build_ground_truth_secondary_query,
    format_indexed_rag_context as _format_indexed_rag_context,
    resolve_error_citations as _resolve_error_citations,
)
from app.services.grading_llm import generate_validated_grading
from app.services.rag.corrective_retriever import merge_multi_query_chunks, rerank_chunks_once
from app.services.rag.embeddings import normalize_course_id
from app.services.rag.query_rewriter import decompose_query
from app.services.rag.retriever import (
    _attach_neighbor_context,
    _select_diverse_top_k,
    chunks_with_neighbor_references,
)


def _build_default_rubric(request: EvaluationRequest) -> list[dict[str, Any]]:
    if request.rubric:
        return [
            {
                "criterion_id": c.criterion_id,
                "name": c.name,
                "description": c.description,
                "max_score": float(c.max_score),
            }
            for c in request.rubric
        ]
    return [
        {
            "criterion_id": "c1",
            "name": "Độ chính xác kiến thức cốt lõi",
            "description": "Trả lời đúng bản chất lý thuyết và thuật ngữ chuyên ngành",
            "max_score": 6.0,
        },
        {
            "criterion_id": "c2",
            "name": "Tính đầy đủ và giải thích logic",
            "description": "Trình bày mạch lạc, đủ ý và có liên hệ/ví dụ minh họa",
            "max_score": 4.0,
        },
    ]


def _evaluate_mock(
    request: EvaluationRequest,
    rubric_items: list[dict[str, Any]],
    rag_refs: list[RagReference],
    start_ts: float,
    embedding_provider: Optional[str] = None,
) -> EvaluationResponse:
    criteria_results: list[CriterionEvaluation] = []
    first_ref = rag_refs[0] if rag_refs else None
    for idx, item in enumerate(rubric_items):
        awarded = round(item["max_score"] * 0.8, 2)
        mock_citations: list[ErrorCitation] = []
        if idx == 0:
            mock_citations.append(
                ErrorCitation(
                    error_type="missing",
                    student_claim="",
                    correction="Cần bổ sung thêm ví dụ thực tế và diễn giải đầy đủ cơ chế theo giáo trình.",
                    ref_index=1 if first_ref else None,
                    chunk_id=first_ref.chunk_id if first_ref else None,
                    source=first_ref.source if first_ref else "",
                    section_title=first_ref.section_title if first_ref else "",
                    page_start=first_ref.page_start if first_ref else None,
                    page_end=first_ref.page_end if first_ref else None,
                    evidence_quote=(first_ref.text_preview[:180] if first_ref else ""),
                )
            )
        criteria_results.append(
            CriterionEvaluation(
                criterion_id=item["criterion_id"],
                score=awarded,
                max_score=item["max_score"],
                evidence=request.transcript[:120],
                missing_or_incorrect=["Cần bổ sung thêm ví dụ thực tế chi tiết hơn."],
                error_citations=mock_citations,
                feedback=f"Đạt yêu cầu cơ bản ở tiêu chí '{item['name']}'.",
            )
        )
    max_total = round(sum(i["max_score"] for i in rubric_items), 2)
    total_score = round(sum(c.score for c in criteria_results), 2)
    elapsed_ms = int((time.perf_counter() - start_ts) * 1000)

    return EvaluationResponse(
        total_score=total_score,
        max_score=max_total,
        summary="Bài trả lời nắm được ý chính của câu hỏi theo giáo trình, diễn đạt rõ ràng nhưng cần bổ sung ví dụ thực tế.",
        criteria=criteria_results,
        strengths=[
            "Nêu đúng khái niệm trọng tâm của câu hỏi.",
            "Sử dụng đúng thuật ngữ chuyên ngành.",
            "Bố cục câu trả lời rõ ràng, dễ theo dõi.",
        ],
        weaknesses=[
            "Chưa đưa ra ví dụ thực tế minh họa cho lý thuyết.",
            "Một số ý giải thích còn ngắn gọn so với tài liệu giáo trình.",
        ],
        improvements=[
            "Luôn kèm theo ít nhất 1 ví dụ thực tế sau khi nêu định nghĩa để đạt điểm tối đa.",
            "Đối chiếu kỹ các ý trong Rubric để không bỏ sót phần liên hệ thực tiễn.",
        ],
        uncertainty_notes=[],
        needs_human_review=False,
        rag_references=rag_refs,
        metadata=EvaluationMetadata(
            llm_model="mock",
            embedding_model=rag_service.get_active_embedding_name(embedding_provider),
            processing_time_ms=elapsed_ms,
        ),
    )


def evaluate_oral_answer(
    request: EvaluationRequest,
    on_progress: Optional[Callable[[str, dict[str, Any]], None]] = None,
) -> EvaluationResponse:
    """
    Thực hiện chấm điểm câu trả lời vấn đáp sử dụng bộ Prompt từ speed-to-text-demo
    kết hợp Hybrid RAG (Dense + BM25 + RRF) và chấm chi tiết từng tiêu chí trong Rubric.
    """
    start_ts = time.perf_counter()
    rubric_items = _build_default_rubric(request)
    max_total_score = round(sum(item["max_score"] for item in rubric_items), 2)
    effective_provider = rag_service.resolve_course_embedding_provider(
        request.course_id, request.rag_config.embedding_provider
    )
    effective_reranker = rag_service.resolve_course_reranker_provider(
        request.course_id, request.rag_config.reranker_provider
    )

    # 1. Truy xuất ngữ cảnh giáo trình bằng Hybrid RAG (nếu bật)
    rag_chunks: list[dict[str, Any]] = []
    rag_context_str = ""
    rag_refs: list[RagReference] = []
    rag_warning = ""

    if request.rag_config.enabled:
        if on_progress is not None:
            on_progress("stage", {"stage": "retrieving_rag"})
        # Truy vấn RAG bằng Câu hỏi + Đáp án mẫu & Rubric (nguồn chuẩn),
        # KHÔNG dùng transcript của sinh viên để tránh kéo đoạn nhiễu khi SV trả lời sai/lạc đề.
        ground_truth_secondary_query = _build_ground_truth_secondary_query(
            request.reference_answer or "",
            rubric_items,
        )
        try:
            sub_queries = decompose_query(
                request.question,
                max_sub_queries=3,
                allow_llm=False,
            )
            if len(sub_queries) > 1:
                per_sub_k = max(request.rag_config.top_k * 2, 6)
                per_query_results: list[list[dict[str, Any]]] = []
                for idx, sq in enumerate(sub_queries):
                    res = rag_service.query_relevant_chunks(
                        query_text=sq,
                        course_id=request.course_id,
                        top_k=per_sub_k,
                        score_threshold=request.rag_config.score_threshold,
                        search_mode=request.rag_config.search_mode,
                        use_rerank=False,
                        embedding_provider=effective_provider,
                        reranker_provider=effective_reranker,
                        secondary_query=(ground_truth_secondary_query if idx == 0 else None),
                        expand_neighbors=False,
                    )
                    if res:
                        per_query_results.append(res)
                if per_query_results:
                    merged_pool = merge_multi_query_chunks(
                        per_query_results,
                        top_k=max(request.rag_config.top_k * 3, 12),
                    )
                    if request.rag_config.use_rerank:
                        rag_chunks = rerank_chunks_once(
                            query_text=request.question,
                            chunks=merged_pool,
                            course_id=request.course_id,
                            top_k=request.rag_config.top_k,
                            reranker_provider=effective_reranker,
                            embedding_provider=effective_provider,
                            search_mode=request.rag_config.search_mode,
                        )
                    else:
                        rag_chunks = _select_diverse_top_k(merged_pool, top_k=request.rag_config.top_k)
                    if request.rag_config.expand_neighbors and rag_chunks:
                        try:
                            _attach_neighbor_context(
                                rag_chunks,
                                normalize_course_id(request.course_id),
                                effective_provider,
                            )
                        except Exception:
                            pass
            else:
                rag_chunks = rag_service.query_relevant_chunks(
                    query_text=request.question,
                    course_id=request.course_id,
                    top_k=request.rag_config.top_k,
                    score_threshold=request.rag_config.score_threshold,
                    search_mode=request.rag_config.search_mode,
                    use_rerank=request.rag_config.use_rerank,
                    embedding_provider=effective_provider,
                    reranker_provider=effective_reranker,
                    secondary_query=ground_truth_secondary_query,
                    expand_neighbors=request.rag_config.expand_neighbors,
                )
        except Exception as exc:
            print(f"[AI-SERVICE] Không truy xuất được nguồn đối chiếu khi chấm: {exc}", flush=True)
            rag_warning = "Truy xuất giáo trình gặp lỗi. Cần giảng viên kiểm tra kết quả."
        if not rag_chunks and not rag_warning:
            rag_warning = "Chưa tìm thấy đoạn giáo trình phù hợp để đối chiếu."
        rag_chunks = chunks_with_neighbor_references(rag_chunks)
        rag_context_str = _format_indexed_rag_context(rag_chunks)
        for chunk in rag_chunks:
            preview = chunk.get("text", "")
            if len(preview) > 280:
                preview = preview[:277] + "..."
            rag_refs.append(
                RagReference(
                    chunk_id=str(chunk.get("id", "")),
                    source=str(chunk.get("source", "Không rõ")),
                    section_title=str(chunk.get("section_title", "") or ""),
                    page_start=chunk.get("page_start"),
                    page_end=chunk.get("page_end"),
                    retrieved_by=str(chunk.get("retrieved_by", "hybrid")),
                    dense_sim=chunk.get("dense_sim"),
                    rrf_score=float(chunk.get("rrf_score", 0.0)),
                    text_preview=preview,
                )
            )

    llm_model = (request.llm_model or settings.default_llm_model or "gemini-3.5-flash-lite").strip()
    if llm_model.lower() == "mock":
        if on_progress is not None:
            on_progress("stage", {"stage": "grading_rubric"})
        result = _evaluate_mock(request, rubric_items, rag_refs, start_ts, effective_provider)
        if on_progress is not None:
            on_progress("stage", {"stage": "verifying_citations"})
        if rag_warning:
            result.uncertainty_notes.append(rag_warning)
            result.needs_human_review = True
        return result

    # 2. Xây dựng Prompt chấm điểm phân định rõ trọng số: Đáp án mẫu & Rubric (chính) > RAG Context (bổ trợ)
    rubric_json_str = json.dumps(rubric_items, ensure_ascii=False, indent=2)
    rag_section = ""
    if rag_context_str and rag_context_str.strip():
        rag_section = f"""
NGUỒN BỔ TRỢ / DỰ PHÒNG - NGỮ CẢNH GIÁO TRÌNH TRUY XUẤT TỰ ĐỘNG (RAG CONTEXT):
----------------------------------------------------------------------
{rag_context_str}
----------------------------------------------------------------------
Lưu ý sử dụng RAG Context:
- Đây chỉ là nguồn tham khảo BỔ TRỢ (trọng số phụ) dùng khi sinh viên diễn đạt mở rộng hoặc dùng cách giải thích khác trong giáo trình mà Đáp án mẫu chưa liệt kê hết.
- Nếu đoạn RAG có thông tin nhiễu, không liên quan trực tiếp đến câu hỏi hoặc mâu thuẫn với Đáp án mẫu của giảng viên, BẮT BUỘC bỏ qua đoạn RAG đó và tuân theo Đáp án mẫu + Rubric.
"""

    ref_section = (
        f"""
NGUỒN ĐỐI CHIẾU CHÍNH (ƯU TIÊN CAO NHẤT) - ĐÁP ÁN MẪU CỦA GIẢNG VIÊN:
======================================================================
{request.reference_answer.strip()}
======================================================================
"""
        if request.reference_answer.strip()
        else "\n(Chưa có Đáp án mẫu riêng; sử dụng Tiêu chí Rubric làm nguồn đối chiếu chính và RAG Context làm ngữ cảnh tham khảo.)\n"
    )

    prompt = f"""
Bạn là giảng viên đại học chuyên ngành Công nghệ thông tin. Hãy đánh giá câu trả lời vấn đáp của sinh viên theo thang điểm {max_total_score}.

Câu hỏi:
{request.question}
{ref_section}
NGUỒN ĐỐI CHIẾU CHÍNH - TIÊU CHÍ CHẤM ĐIỂM (RUBRIC):
{rubric_json_str}
{rag_section}
Văn bản câu trả lời của sinh viên (đã chuyển từ giọng nói sang văn bản):
{request.transcript}

Nguyên tắc phân định trọng số khi chấm điểm:
1. Ưu tiên cao nhất cho **Đáp án mẫu của giảng viên** và **Tiêu chí Rubric**: đây là chuẩn mực quyết định điểm số. Mọi ý trả lời khớp với Đáp án mẫu và đáp ứng mô tả trong Rubric đều phải được ghi nhận điểm đầy đủ.
2. Sử dụng **RAG Context** làm nguồn dự phòng/bổ trợ: chỉ dùng để kiểm tra độ chính xác học thuật hoặc ghi nhận thêm điểm nếu sinh viên trình bày đúng kiến thức giáo trình theo cách diễn đạt mở rộng. Tuyệt đối không trừ điểm chỉ vì bài làm thiếu chi tiết phụ nằm ngoài Đáp án mẫu & Rubric, và không để đoạn RAG nhiễu làm sai lệch kết quả.
3. Cho điểm từng tiêu chí trong danh sách `criteria` (giữ nguyên `criterion_id`, điểm `score` không vượt quá `max_score` của tiêu chí đó, chấp nhận điểm lẻ như 0.5, 1.25, 1.5). Trích dẫn nguyên văn câu nói của sinh viên vào `evidence` và liệt kê các ý thiếu/sai vào `missing_or_incorrect`.
4. **Cơ chế trích dẫn đối chứng khi sinh viên trả lời SAI hoặc THIẾU (`error_citations`):**
   - Với mỗi ý sinh viên phát biểu **SAI kiến thức** ở tiêu chí đó (`error_type = "incorrect"`): trích nguyên văn mệnh đề SV nói sai vào `student_claim`, nêu kiến thức đúng ngắn gọn vào `correction`, chọn đúng chỉ số `ref_index` của đoạn `[REF-k]` trong RAG Context chứng minh kiến thức đúng, và trích nguyên văn 1–2 câu gốc từ `[REF-k]` vào `evidence_quote`.
   - Với mỗi ý quan trọng sinh viên **BỎ SÓT** (`error_type = "missing"`): để `student_claim = ""`, nêu ý cần bổ sung vào `correction`, gắn `ref_index` và `evidence_quote` từ `[REF-k]` nếu có.
   - TUYỆT ĐỐI KHÔNG bịa `ref_index` hoặc câu trích dẫn không có trong RAG Context; nếu không có đoạn `[REF-k]` nào khớp thì đặt `ref_index = 0` và `evidence_quote = ""`. Nếu tiêu chí đạt tối đa không có lỗi/thiếu sót thì để `error_citations = []`.
5. Nhận xét chi tiết (`summary`) về tính logic, độ chính xác kiến thức và cách diễn đạt.
6. Chỉ ra tối đa 3 điểm mạnh cụ thể (`strengths`), tối đa 3 điểm yếu/thiếu sót (`weaknesses`) và 2–3 gợi ý cải thiện (`improvements`).
7. Nếu câu trả lời quá mơ hồ hoặc có dấu hiệu mâu thuẫn giữa các nguồn cần giảng viên kiểm tra lại, hãy ghi rõ vào `uncertainty_notes` và đặt `needs_human_review = true`.

BẮT BUỘC TRẢ VỀ DUY NHẤT 1 ĐỐI TƯỢNG JSON (không kèm bất kỳ lời dẫn nào) khớp với schema.
"""

    if on_progress is not None:
        on_progress("stage", {"stage": "grading_rubric"})

    llm_output, validation_attempts = generate_validated_grading(
        llm_model=llm_model,
        prompt=prompt,
        rubric_items=rubric_items,
        rag_chunks=rag_chunks,
    )

    if on_progress is not None:
        on_progress("stage", {"stage": "verifying_citations"})

    # 3. Ánh xạ từ LLMGradingOutput đã xác thực sang EvaluationResponse và tự cộng lại total_score
    llm_criteria_map = {c.criterion_id.strip(): c for c in llm_output.criteria}

    validated_criteria: list[CriterionEvaluation] = []
    for item in rubric_items:
        cid = item["criterion_id"]
        c_max = float(item["max_score"])
        llm_c = llm_criteria_map[cid]
        awarded_score = round(float(llm_c.score), 2)

        resolved_citations = _resolve_error_citations(
            [cit.model_dump() for cit in llm_c.error_citations],
            rag_chunks,
        )
        missing_list = [str(x).strip() for x in llm_c.missing_or_incorrect if str(x).strip()]
        if not missing_list and resolved_citations:
            for cit in resolved_citations:
                if cit.error_type == "incorrect" and cit.student_claim:
                    missing_list.append(f"Chưa chính xác (\"{cit.student_claim}\"): {cit.correction}")
                elif cit.correction:
                    missing_list.append(cit.correction)

        validated_criteria.append(
            CriterionEvaluation(
                criterion_id=cid,
                score=awarded_score,
                max_score=c_max,
                evidence=llm_c.evidence.strip(),
                missing_or_incorrect=missing_list,
                error_citations=resolved_citations,
                feedback=llm_c.feedback.strip(),
            )
        )

    total_score = round(sum(c.score for c in validated_criteria), 2)
    elapsed_ms = int((time.perf_counter() - start_ts) * 1000)

    strengths_list = [str(s).strip() for s in llm_output.strengths if str(s).strip()][:3]
    weaknesses_list = [str(w).strip() for w in llm_output.weaknesses if str(w).strip()][:3]
    improvements_list = [str(i).strip() for i in llm_output.improvements if str(i).strip()][:3]
    uncertainty_list = [
        str(u).strip() for u in llm_output.uncertainty_notes if str(u).strip()
    ] + ([rag_warning] if rag_warning else [])

    return EvaluationResponse(
        total_score=total_score,
        max_score=max_total_score,
        summary=llm_output.summary.strip(),
        criteria=validated_criteria,
        strengths=strengths_list,
        weaknesses=weaknesses_list,
        improvements=improvements_list,
        uncertainty_notes=uncertainty_list,
        needs_human_review=bool(rag_warning or llm_output.needs_human_review),
        rag_references=rag_refs,
        metadata=EvaluationMetadata(
            llm_model=llm_model,
            embedding_model=rag_service.get_active_embedding_name(effective_provider),
            processing_time_ms=elapsed_ms,
            validation_attempts=validation_attempts,
        ),
    )
