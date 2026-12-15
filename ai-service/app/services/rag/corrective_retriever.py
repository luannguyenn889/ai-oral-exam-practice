"""Bộ điều phối truy xuất Advanced RAG: Conversational Rewrite + Multi-Query RRF + Corrective RAG (CRAG).

Nhiệm vụ:
- Viết lại câu hỏi nối tiếp dựa trên lịch sử hội thoại (`rewrite_conversational_query`).
- Tách câu hỏi so sánh/đa ý thành các truy vấn con (`decompose_query`) và trộn kết quả bằng RRF
  kèm đa dạng hóa theo mục (`_select_diverse_top_k`) để đảm bảo đủ ngữ cảnh cho mọi vế câu hỏi.
- Tự đánh giá độ tin cậy kết quả truy xuất (`assess_retrieval_confidence`) và thực hiện vòng thử lại
  với truy vấn mở rộng (`broaden_query_for_retry`) khi vòng 1 yếu hoặc rỗng (Corrective RAG).
- Hỗ trợ bật mở rộng ngữ cảnh lân cận (`expand_neighbors=True`) kiểu Small-to-Big.
"""

from __future__ import annotations

from typing import Any, Callable, Optional

from app.services.rag.embeddings import get_min_dense_similarity, is_rerank_score_relevant
from app.services.rag.query_rewriter import (
    broaden_query_for_retry,
    decompose_query,
    rewrite_conversational_query,
)
from app.services.rag.retriever import _select_diverse_top_k
from app.services.rag.store import query_relevant_chunks


def assess_retrieval_confidence(
    chunks: list[dict[str, Any]],
    reranker_provider: Optional[str] = None,
    embedding_provider: Optional[str] = None,
) -> str:
    """Đánh giá mức độ tin cậy của tập chunk truy xuất được: 'high', 'medium', 'low', hoặc 'none'."""
    if not chunks:
        return "none"

    rerank_scores = [
        float(c["rerank_score"])
        for c in chunks
        if c.get("rerank_score") is not None
    ]
    if rerank_scores:
        relevant_hits = sum(
            1 for sc in rerank_scores if is_rerank_score_relevant(sc, reranker_provider)
        )
        if relevant_hits >= 2 or (relevant_hits == 1 and len(chunks) == 1):
            return "high"
        if relevant_hits == 1:
            return "medium"
        return "low"

    dense_sims = [
        float(c["dense_sim"])
        for c in chunks
        if c.get("dense_sim") is not None
    ]
    if dense_sims:
        top_sim = max(dense_sims)
        minimum = get_min_dense_similarity(embedding_provider)
        if top_sim >= min(1.0, minimum + 0.10):
            return "high"
        if top_sim >= minimum:
            return "medium"
        return "low"

    bm25_scores = [
        float(c["bm25_score"])
        for c in chunks
        if c.get("bm25_score") is not None
    ]
    if bm25_scores and max(bm25_scores) < 2.0:
        return "low"

    return "medium"


def merge_multi_query_chunks(
    per_query_results: list[list[dict[str, Any]]],
    top_k: int,
    rrf_k: int = 60,
    max_per_section: int = 2,
) -> list[dict[str, Any]]:
    """Trộn kết quả từ nhiều truy vấn con bằng Reciprocal Rank Fusion (RRF) và giữ đa dạng mục."""
    merged: dict[str, dict[str, Any]] = {}
    scores: dict[str, float] = {}

    for query_idx, chunk_list in enumerate(per_query_results):
        # Truy vấn đầu (thường là câu tổng thể) được ưu tiên nhẹ nếu có >= 3 truy vấn
        weight = 1.15 if (query_idx == 0 and len(per_query_results) >= 3) else 1.0
        for rank, chunk in enumerate(chunk_list, start=1):
            cid = str(chunk.get("id") or f"{chunk.get('source')}::{chunk.get('index')}")
            rrf_add = weight / (rrf_k + rank)
            scores[cid] = scores.get(cid, 0.0) + rrf_add

            if cid not in merged:
                merged[cid] = dict(chunk)
            else:
                existing = merged[cid]
                # Giữ rerank_score/dense_sim tốt hơn và giữ expanded_text nếu có
                if (chunk.get("rerank_score") or -999.0) > (existing.get("rerank_score") or -999.0):
                    existing["rerank_score"] = chunk.get("rerank_score")
                if (chunk.get("dense_sim") or -1.0) > (existing.get("dense_sim") or -1.0):
                    existing["dense_sim"] = chunk.get("dense_sim")
                if chunk.get("expanded_text") and not existing.get("expanded_text"):
                    existing["expanded_text"] = chunk["expanded_text"]
                # Gộp matched_terms
                old_terms = list(existing.get("matched_terms") or [])
                for term in chunk.get("matched_terms") or []:
                    if term not in old_terms:
                        old_terms.append(term)
                if old_terms:
                    existing["matched_terms"] = old_terms[:16]

    ranked = sorted(
        merged.values(),
        key=lambda c: scores.get(
            str(c.get("id") or f"{c.get('source')}::{c.get('index')}"),
            0.0,
        ),
        reverse=True,
    )
    for c in ranked:
        cid = str(c.get("id") or f"{c.get('source')}::{c.get('index')}")
        c["multi_query_rrf"] = round(scores.get(cid, 0.0), 6)

    return _select_diverse_top_k(ranked, top_k=top_k, max_per_section=max_per_section)


def retrieve_with_advanced_rag(
    query_text: str,
    course_id: str,
    history: Optional[list[dict[str, str]]] = None,
    top_k: int = 4,
    search_mode: str = "hybrid",
    use_rerank: bool = True,
    embedding_provider: Optional[str] = None,
    reranker_provider: Optional[str] = None,
    expand_neighbors: bool = True,
    allow_llm: bool = True,
    llm_model: Optional[str] = None,
    enable_multi_query: bool = True,
    enable_crag_retry: bool = True,
    retriever_fn: Optional[Callable[..., list[dict[str, Any]]]] = None,
) -> dict[str, Any]:
    """Thực thi pipeline Advanced RAG hoàn chỉnh và trả về chunks kèm siêu dữ liệu chẩn đoán."""
    search_fn = retriever_fn or query_relevant_chunks

    # 1. Conversational Query Rewriting
    rewritten_query = rewrite_conversational_query(
        query=query_text,
        history=history,
        allow_llm=allow_llm,
        llm_model=llm_model,
    )

    # 2. Query Decomposition / Multi-Query
    sub_queries = (
        decompose_query(
            rewritten_query,
            max_sub_queries=3,
            allow_llm=allow_llm,
            llm_model=llm_model,
        )
        if enable_multi_query
        else [rewritten_query]
    )
    if not sub_queries:
        sub_queries = [rewritten_query]

    if len(sub_queries) == 1:
        chunks = search_fn(
            query_text=sub_queries[0],
            course_id=course_id,
            top_k=top_k,
            search_mode=search_mode,
            use_rerank=use_rerank,
            embedding_provider=embedding_provider,
            reranker_provider=reranker_provider,
            expand_neighbors=expand_neighbors,
        )
    else:
        per_sub_k = max(2, min(top_k, (top_k + 1) // 2 + 1))
        per_query_results: list[list[dict[str, Any]]] = []
        for sq in sub_queries:
            res = search_fn(
                query_text=sq,
                course_id=course_id,
                top_k=per_sub_k,
                search_mode=search_mode,
                use_rerank=use_rerank,
                embedding_provider=embedding_provider,
                reranker_provider=reranker_provider,
                expand_neighbors=expand_neighbors,
            )
            if res:
                per_query_results.append(res)
        chunks = merge_multi_query_chunks(per_query_results, top_k=top_k) if per_query_results else []

    confidence = assess_retrieval_confidence(chunks, reranker_provider, embedding_provider)
    retried = False
    retry_query: Optional[str] = None

    # 3. Corrective RAG (CRAG): thử lại 1 vòng với truy vấn rộng hơn nếu kết quả rỗng hoặc yếu
    if enable_crag_retry and confidence in ("none", "low"):
        candidate_retry = broaden_query_for_retry(
            rewritten_query,
            allow_llm=allow_llm,
            llm_model=llm_model,
        )
        if candidate_retry and candidate_retry.lower() != rewritten_query.lower():
            retried = True
            retry_query = candidate_retry
            retry_chunks = search_fn(
                query_text=candidate_retry,
                course_id=course_id,
                top_k=top_k,
                search_mode=search_mode,
                use_rerank=use_rerank,
                embedding_provider=embedding_provider,
                reranker_provider=reranker_provider,
                expand_neighbors=expand_neighbors,
            )
            retry_confidence = assess_retrieval_confidence(
                retry_chunks, reranker_provider, embedding_provider
            )
            rank_order = {"none": 0, "low": 1, "medium": 2, "high": 3}
            if rank_order[retry_confidence] > rank_order[confidence] or (
                not chunks and retry_chunks
            ):
                chunks = retry_chunks
                confidence = retry_confidence
            elif chunks and retry_chunks:
                chunks = merge_multi_query_chunks([chunks, retry_chunks], top_k=top_k)
                confidence = assess_retrieval_confidence(
                    chunks, reranker_provider, embedding_provider
                )

    return {
        "chunks": chunks,
        "rewritten_query": rewritten_query,
        "sub_queries": sub_queries,
        "retried": retried,
        "retry_query": retry_query,
        "confidence": confidence,
    }
