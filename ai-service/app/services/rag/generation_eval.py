"""Bộ chỉ số đánh giá tầng sinh câu trả lời (Generation Evaluation) cho hệ thống RAG.

Nhiệm vụ:
- `compute_faithfulness`: Đo mức độ bám sát ngữ cảnh giáo trình (Faithfulness / Context Grounding)
  của câu trả lời theo từng câu, giúp phát hiện suy diễn/bịa thông tin (hallucination).
- `compute_answer_relevance`: Đo mức độ câu trả lời đi đúng trọng tâm câu hỏi (Answer Relevance).
- `compute_context_utilization`: Đo tỷ lệ đoạn ngữ cảnh truy xuất thực sự được tận dụng trong câu trả lời.
- `evaluate_rag_end_to_end`: Tổng hợp cả chỉ số Retrieval (Recall@K, MRR@K, Noise Rate@K)
  và Generation (Faithfulness, Answer Relevance, Context Utilization) trên bộ câu hỏi đánh giá.
- Hoạt động hoàn toàn deterministic (không cần gọi API ngoài) để chạy nhanh trong CI/pytest,
  đồng thời hỗ trợ truyền thêm `judge_fn` tùy chọn nếu muốn chấm bằng LLM-as-a-Judge.
"""

from __future__ import annotations

import re
from typing import Any, Callable, Optional

_TOKEN_RE = re.compile(r"[0-9A-Za-zÀ-ỹ]{2,}")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+")

_EVAL_STOPWORDS = frozenset(
    {
        "là", "của", "và", "trong", "về", "cho", "khi", "với", "tại", "từ", "hay", "hoặc",
        "các", "những", "một", "này", "kia", "đó", "được", "không", "có", "để", "nếu", "thì",
        "mà", "đã", "sẽ", "đang", "bị", "bằng", "như", "thế", "nào", "gì", "còn", "cũng",
        "rất", "hơn", "nhất", "theo", "trên", "dưới", "giữa", "sau", "trước", "vào", "ra",
        "hãy", "nêu", "trình", "bày", "giải", "thích", "phân", "tích", "so", "sánh",
        "the", "and", "for", "with", "that", "this", "from", "into", "are", "was", "were",
        "what", "how", "why", "when", "where", "which", "can", "could", "should", "would",
        "about", "between", "explain", "describe", "compare", "define", "is", "in", "on", "of", "to",
    }
)


def _content_tokens(text: str) -> set[str]:
    if not text:
        return set()
    tokens = set()
    for tok in _TOKEN_RE.findall(text.lower()):
        if tok not in _EVAL_STOPWORDS and not tok.isdigit():
            tokens.add(tok)
    return tokens


def _split_claims(answer: str) -> list[str]:
    if not answer or not answer.strip():
        return []
    claims: list[str] = []
    for raw in _SENTENCE_SPLIT_RE.split(answer.strip()):
        cleaned = re.sub(r"^[\-\*\•\d\.\)\s]+", "", raw).strip()
        if len(_content_tokens(cleaned)) >= 2:
            claims.append(cleaned)
    return claims


def compute_faithfulness(
    answer: str,
    context_texts: list[str],
    min_sentence_support: float = 0.45,
    judge_fn: Optional[Callable[[str, list[str]], float]] = None,
) -> float:
    """Đo điểm Faithfulness (0.0..1.0): tỷ lệ câu/mệnh đề trong `answer` được hậu thuẫn bởi `context_texts`."""
    if not answer or not answer.strip() or not context_texts:
        return 0.0
    if judge_fn is not None:
        return round(max(0.0, min(1.0, float(judge_fn(answer, context_texts)))), 4)

    context_tokens: set[str] = set()
    for ctx in context_texts:
        context_tokens.update(_content_tokens(ctx))
    if not context_tokens:
        return 0.0

    claims = _split_claims(answer)
    if not claims:
        ans_tokens = _content_tokens(answer)
        if not ans_tokens:
            return 0.0
        return round(len(ans_tokens & context_tokens) / len(ans_tokens), 4)

    supported = 0
    for claim in claims:
        c_tokens = _content_tokens(claim)
        if not c_tokens:
            continue
        overlap_ratio = len(c_tokens & context_tokens) / len(c_tokens)
        if overlap_ratio >= min_sentence_support:
            supported += 1

    return round(supported / len(claims), 4)


def compute_answer_relevance(
    query: str,
    answer: str,
    expected_terms: Optional[list[str]] = None,
    judge_fn: Optional[Callable[[str, str], float]] = None,
) -> float:
    """Đo điểm Answer Relevance (0.0..1.0): mức độ câu trả lời bao phủ trọng tâm câu hỏi (và từ khóa kỳ vọng nếu có)."""
    if not query or not query.strip() or not answer or not answer.strip():
        return 0.0
    if judge_fn is not None:
        return round(max(0.0, min(1.0, float(judge_fn(query, answer)))), 4)

    query_tokens = _content_tokens(query)
    answer_tokens = _content_tokens(answer)
    if not answer_tokens:
        return 0.0

    query_coverage = (
        len(query_tokens & answer_tokens) / len(query_tokens)
        if query_tokens
        else 0.5
    )

    if expected_terms:
        ans_lower = answer.lower()
        clean_expected = [t.strip().lower() for t in expected_terms if t and t.strip()]
        expected_coverage = (
            sum(1 for term in clean_expected if term in ans_lower) / len(clean_expected)
            if clean_expected
            else query_coverage
        )
        score = 0.4 * query_coverage + 0.6 * expected_coverage
    else:
        score = query_coverage

    # Phạt nhẹ nếu câu trả lời quá cụt (< 5 từ nội dung)
    if len(answer_tokens) < 5:
        score *= 0.6
    return round(max(0.0, min(1.0, score)), 4)


def compute_context_utilization(
    answer: str,
    context_texts: list[str],
    min_chunk_overlap: int = 2,
) -> float:
    """Đo tỷ lệ đoạn ngữ cảnh được truy xuất thực sự có đóng góp từ khóa vào câu trả lời (0.0..1.0)."""
    if not answer or not answer.strip() or not context_texts:
        return 0.0
    answer_tokens = _content_tokens(answer)
    if not answer_tokens:
        return 0.0

    used = 0
    for ctx in context_texts:
        ctx_tokens = _content_tokens(ctx)
        if len(ctx_tokens & answer_tokens) >= min_chunk_overlap:
            used += 1
    return round(used / len(context_texts), 4)


def evaluate_rag_end_to_end(
    cases: list[dict[str, Any]],
    pipeline: Callable[[str], dict[str, Any]],
    k: int = 4,
) -> dict[str, Any]:
    """Đánh giá đồng bộ cả tầng Retrieval và tầng Generation trên tập câu hỏi kiểm chuẩn.

    Mỗi `case` gồm: `query`, `expected_terms` (tùy chọn).
    `pipeline(query)` trả về dict có `answer` (hoặc `reply`) và `chunks` (list[dict]).
    """
    from app.services.rag.eval_metrics import (
        compute_noise_rate_at_k,
        compute_recall_at_k,
        compute_reciprocal_rank,
    )

    recalls: list[float] = []
    mrrs: list[float] = []
    noise_rates: list[float] = []
    faithfulness_scores: list[float] = []
    relevance_scores: list[float] = []
    utilization_scores: list[float] = []

    for case in cases:
        query = str(case.get("query") or "").strip()
        if not query:
            continue
        expected = list(case.get("expected_terms") or [])
        output = pipeline(query) or {}
        answer = str(output.get("answer") or output.get("reply") or "")
        chunks = list(output.get("chunks") or [])
        texts = [str(c.get("expanded_text") or c.get("text") or "") for c in chunks]

        if expected:
            recalls.append(compute_recall_at_k(texts, expected, k=k))
            mrrs.append(compute_reciprocal_rank(texts, expected, k=k))
        noise_rates.append(compute_noise_rate_at_k(chunks, k=k))
        faithfulness_scores.append(compute_faithfulness(answer, texts[:k]))
        relevance_scores.append(compute_answer_relevance(query, answer, expected_terms=expected))
        utilization_scores.append(compute_context_utilization(answer, texts[:k]))

    def _avg(values: list[float]) -> float:
        return round(sum(values) / len(values), 4) if values else 0.0

    return {
        "total_cases": len(relevance_scores),
        "k": k,
        "recall_at_k": _avg(recalls),
        "mrr_at_k": _avg(mrrs),
        "noise_rate_at_k": _avg(noise_rates),
        "faithfulness": _avg(faithfulness_scores),
        "answer_relevance": _avg(relevance_scores),
        "context_utilization": _avg(utilization_scores),
    }
