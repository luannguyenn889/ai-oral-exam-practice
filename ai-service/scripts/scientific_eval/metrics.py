"""Bộ chỉ số đánh giá khoa học độc lập cho tầng RAG (5.1.A) và tầng Chấm điểm (5.1.B).

Bao gồm:
- Retrieval (deterministic): Context Recall, Context Precision (AP@K), Hit Rate@K, MRR@K, Noise Rate@K.
- Generation: Faithfulness (Gemini LLM-as-a-Judge với fallback deterministic từ `generation_eval`).
- Grading (AI vs Giảng viên): MAE, RMSE, Pearson Correlation (r, p-value), Quadratic Weighted Kappa (QWK).
"""

from __future__ import annotations

import json
import math
import re
from typing import Any, Callable, Optional, Sequence

try:
    from scipy.stats import pearsonr as _scipy_pearsonr
except Exception:
    _scipy_pearsonr = None

try:
    from sklearn.metrics import cohen_kappa_score as _sklearn_kappa
except Exception:
    _sklearn_kappa = None


_WORD_RE = re.compile(r"[0-9A-Za-zÀ-ỹ]+(?:[-/&][0-9A-Za-zÀ-ỹ]+)*")
_EN_PHRASE_RE = re.compile(r"\b[A-Za-z][A-Za-z0-9\-/]*(?:\s+[A-Za-z][A-Za-z0-9\-/]*){0,3}\b")

_STOPWORDS = frozenset(
    {
        "là", "của", "và", "trong", "về", "cho", "khi", "với", "tại", "từ", "hay", "hoặc",
        "các", "những", "một", "này", "kia", "đó", "được", "không", "có", "để", "nếu", "thì",
        "mà", "đã", "sẽ", "đang", "bị", "bằng", "như", "thế", "nào", "gì", "còn", "cũng",
        "rất", "hơn", "nhất", "theo", "trên", "dưới", "giữa", "sau", "trước", "vào", "ra",
        "hãy", "nêu", "trình", "bày", "giải", "thích", "phân", "tích", "so", "sánh", "ví", "dụ",
        "gồm", "nhiều", "khác", "nhau", "tất", "cả", "mọi", "từng", "phải", "cần", "nên", "có_thể",
        "thể", "việc", "cách", "loại", "kiểu", "bước", "giai", "đoạn", "phần", "người", "dùng",
        "hệ", "thống", "mềm", "tài", "liệu", "chương", "mục", "câu", "hỏi", "trả", "lời",
        "the", "and", "for", "with", "that", "this", "from", "into", "are", "was", "were",
        "what", "how", "why", "when", "where", "which", "can", "could", "should", "would",
        "about", "between", "explain", "describe", "compare", "define", "is", "in", "on", "of", "to",
        "a", "an", "or", "as", "by", "be", "it", "at", "not", "all", "its", "their", "they",
    }
)


def extract_expected_terms(
    question: str,
    reference_answer: str,
    max_terms: int = 12,
) -> list[str]:
    """Trích xuất danh sách thuật ngữ / từ khóa cốt lõi từ đáp án tham chiếu (hỗ trợ song ngữ Việt-Anh)."""
    combined_ref = (reference_answer or "").strip()
    combined_q = (question or "").strip()
    if not combined_ref and not combined_q:
        return []

    seen: set[str] = set()
    terms: list[str] = []

    def _add(term: str) -> None:
        cleaned = re.sub(r"\s+", " ", term.strip(" .,;:()[]\"'–-•"))
        low = cleaned.lower()
        if len(low) < 2 or low in _STOPWORDS or low.isdigit() or low in seen:
            return
        seen.add(low)
        terms.append(cleaned)

    # 1. Ưu tiên cụm thuật ngữ tiếng Anh chuyên ngành trong ngoặc hoặc trực tiếp (vd: Waterfall, Scrum, SRS, Logical View)
    for src in (combined_ref, combined_q):
        for match in _EN_PHRASE_RE.findall(src):
            cand = match.strip()
            parts = [p for p in cand.split() if p.lower() not in _STOPWORDS and len(p) >= 2]
            if not parts:
                continue
            # Giữ cụm ngắn 1-3 từ có chứa chữ hoa hoặc thuật ngữ chuyên ngành
            if 1 <= len(parts) <= 3:
                phrase = " ".join(parts)
                if len(phrase) >= 3 or phrase.isupper():
                    _add(phrase)

    # 2. Tách bigram tiếng Việt giàu nghĩa từ đáp án tham chiếu (vd: "đặc tả", "kiểm thử", "kiến trúc", "thẩm định")
    raw_tokens = _WORD_RE.findall(combined_ref)
    for i in range(len(raw_tokens) - 1):
        t1, t2 = raw_tokens[i].lower(), raw_tokens[i + 1].lower()
        if (
            len(t1) >= 2
            and len(t2) >= 2
            and t1 not in _STOPWORDS
            and t2 not in _STOPWORDS
            and not t1.isdigit()
            and not t2.isdigit()
        ):
            _add(f"{t1} {t2}")

    # 3. Bổ sung đơn từ quan trọng nhất nếu chưa đủ số lượng
    freq: dict[str, int] = {}
    for tok in raw_tokens:
        low = tok.lower()
        if len(low) >= 3 and low not in _STOPWORDS and not low.isdigit():
            freq[low] = freq.get(low, 0) + 1
    for tok, _ in sorted(freq.items(), key=lambda x: (-x[1], -len(x[0]))):
        _add(tok)
        if len(terms) >= max_terms:
            break

    return terms[:max_terms]


def _term_in_text(term: str, text_lower: str) -> bool:
    t = term.strip().lower()
    if not t:
        return False
    return t in text_lower


def _chunk_is_relevant(text: str, expected_terms: Sequence[str], min_ratio: float = 0.25) -> bool:
    clean_terms = [t.strip().lower() for t in expected_terms if t and t.strip()]
    if not clean_terms or not text:
        return False
    low = text.lower()
    hits = sum(1 for t in clean_terms if t in low)
    needed = max(1, min(2, math.ceil(len(clean_terms) * min_ratio)))
    return hits >= needed


# ---------------------------------------------------------------------------
# 5.1.A — Tầng Retrieval Metrics
# ---------------------------------------------------------------------------

def compute_hit_rate_at_k(retrieved_texts: Sequence[str], expected_terms: Sequence[str], k: int = 5) -> float:
    """Hit Rate@K = 1.0 nếu có ít nhất 1 đoạn trong Top-K đạt ngưỡng liên quan, ngược lại 0.0."""
    if not expected_terms or not retrieved_texts or k <= 0:
        return 0.0
    for text in list(retrieved_texts)[:k]:
        if _chunk_is_relevant(text, expected_terms):
            return 1.0
    return 0.0


def compute_context_recall(
    retrieved_texts: Sequence[str],
    expected_terms: Sequence[str],
    k: int = 5,
) -> float:
    """Context Recall@K (Độ phủ ý): tỷ lệ các thuật ngữ/ý cốt lõi xuất hiện trên TOÀN BỘ tập Top-K đoạn."""
    clean_terms = [t.strip().lower() for t in expected_terms if t and t.strip()]
    if not clean_terms or not retrieved_texts or k <= 0:
        return 0.0
    merged = "\n".join(str(t) for t in list(retrieved_texts)[:k]).lower()
    covered = sum(1 for t in clean_terms if _term_in_text(t, merged))
    return round(covered / len(clean_terms), 4)


def compute_context_precision(
    retrieved_texts: Sequence[str],
    expected_terms: Sequence[str],
    k: int = 5,
) -> float:
    """Context Precision@K (Độ lọc nhiễu theo thứ hạng — Average Precision@K).

    Ưu tiên các đoạn liên quan nằm ở vị trí đầu bảng trong Top-K.
    Nếu không có đoạn nào liên quan trong Top-K thì trả về 0.0.
    """
    window = list(retrieved_texts)[:k]
    if not expected_terms or not window or k <= 0:
        return 0.0

    rel_count = 0
    precision_sum = 0.0
    for rank, text in enumerate(window, start=1):
        if _chunk_is_relevant(text, expected_terms):
            rel_count += 1
            precision_sum += rel_count / rank

    if rel_count == 0:
        return 0.0
    return round(precision_sum / rel_count, 4)


def compute_mrr_at_k(retrieved_texts: Sequence[str], expected_terms: Sequence[str], k: int = 5) -> float:
    """MRR@K: nghịch đảo thứ hạng của đoạn liên quan đầu tiên trong Top-K."""
    if not expected_terms or not retrieved_texts or k <= 0:
        return 0.0
    for rank, text in enumerate(list(retrieved_texts)[:k], start=1):
        if _chunk_is_relevant(text, expected_terms):
            return round(1.0 / rank, 4)
    return 0.0


def split_reference_claims(reference_answer: str) -> list[str]:
    """Tách đáp án tham chiếu thành các ý/mệnh đề độc lập để đo Context Recall xuyên ngôn ngữ."""
    if not reference_answer or not reference_answer.strip():
        return []
    raw_parts = re.split(r"(?<=[.!?])\s+|\n+|;\s*", reference_answer.strip())
    claims: list[str] = []
    for part in raw_parts:
        cleaned = re.sub(r"^[\-\*\•\d\.\)\(\s]+", "", part).strip()
        if len(cleaned.split()) >= 4:
            claims.append(cleaned)
    return claims or [reference_answer.strip()]


def _cosine_dot(vec_a: Sequence[float], vec_b: Sequence[float]) -> float:
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(float(a) * float(b) for a, b in zip(vec_a, vec_b))
    na = math.sqrt(sum(float(a) * float(a) for a in vec_a))
    nb = math.sqrt(sum(float(b) * float(b) for b in vec_b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def compute_cross_lingual_retrieval_metrics(
    retrieved_texts: Sequence[str],
    reference_answer: str,
    expected_terms: Sequence[str],
    k: int = 5,
    embed_fn: Optional[Callable[[list[str], str], list[list[float]]]] = None,
    chunk_sim_threshold: float = 0.78,
    claim_sim_threshold: float = 0.78,
) -> dict[str, float]:
    """Đánh giá xuyên ngôn ngữ Việt ↔ Anh cho Context Recall, Context Precision, Hit Rate@K và MRR@K.

    Kết hợp giữa khớp từ khóa (lexical) và tương đồng ngữ nghĩa đa ngôn ngữ (cosine trên e5-small)
    để đánh giá công bằng khi giáo trình chứa cả tiếng Việt và tiếng Anh (vd: Sommerville).
    """
    window = [str(t) for t in list(retrieved_texts)[:k] if str(t).strip()]
    if not window or k <= 0:
        return {
            "hit_rate": 0.0,
            "context_recall": 0.0,
            "context_precision": 0.0,
            "mrr": 0.0,
        }

    # Nếu không có embed_fn (hoặc không có reference_answer), fallback về lexical
    if embed_fn is None or not (reference_answer or "").strip():
        return {
            "hit_rate": compute_hit_rate_at_k(window, expected_terms, k=k),
            "context_recall": compute_context_recall(window, expected_terms, k=k),
            "context_precision": compute_context_precision(window, expected_terms, k=k),
            "mrr": compute_mrr_at_k(window, expected_terms, k=k),
        }

    claims = split_reference_claims(reference_answer)
    chunk_vecs = embed_fn(window, "document")
    query_inputs = [reference_answer.strip()] + claims
    query_vecs = embed_fn(query_inputs, "query")
    ref_vec = query_vecs[0]
    claim_vecs = query_vecs[1:]

    # 1. Xác định độ liên quan từng đoạn trong Top-K (lexical OR semantic >= threshold)
    rel_flags: list[bool] = []
    for txt, c_vec in zip(window, chunk_vecs):
        lex_rel = _chunk_is_relevant(txt, expected_terms)
        sim_ref = _cosine_dot(ref_vec, c_vec)
        max_claim_sim = max((_cosine_dot(cv, c_vec) for cv in claim_vecs), default=0.0)
        sem_rel = max(sim_ref, max_claim_sim) >= chunk_sim_threshold
        rel_flags.append(bool(lex_rel or sem_rel))

    # Hit Rate@K
    hit_rate = 1.0 if any(rel_flags) else 0.0

    # MRR@K
    mrr = 0.0
    for rank, is_rel in enumerate(rel_flags, start=1):
        if is_rel:
            mrr = round(1.0 / rank, 4)
            break

    # Context Precision@K (Average Precision@K)
    rel_count = 0
    prec_sum = 0.0
    for rank, is_rel in enumerate(rel_flags, start=1):
        if is_rel:
            rel_count += 1
            prec_sum += rel_count / rank
    context_precision = round(prec_sum / rel_count, 4) if rel_count > 0 else 0.0

    # Context Recall@K: tỷ lệ mệnh đề trong đáp án chuẩn được bao phủ bởi tập Top-K (semantic OR lexical)
    merged_lower = "\n".join(window).lower()
    covered_claims = 0
    for claim, cv in zip(claims, claim_vecs):
        best_sim = max((_cosine_dot(cv, c_vec) for c_vec in chunk_vecs), default=0.0)
        if best_sim >= claim_sim_threshold:
            covered_claims += 1
            continue
        # Fallback lexical trên từng claim
        claim_terms = extract_expected_terms("", claim, max_terms=6)
        if claim_terms and sum(1 for t in claim_terms if t.lower() in merged_lower) >= max(1, len(claim_terms) // 2):
            covered_claims += 1

    context_recall = round(covered_claims / max(1, len(claims)), 4)
    return {
        "hit_rate": hit_rate,
        "context_recall": context_recall,
        "context_precision": context_precision,
        "mrr": mrr,
    }


def _sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def _metrics_from_rel_flags(rel_flags: Sequence[bool]) -> tuple[float, float, float]:
    """Tính (hit_rate, context_precision_ap, mrr) từ danh sách cờ liên quan theo thứ hạng Top-K."""
    if not rel_flags:
        return 0.0, 0.0, 0.0
    hit_rate = 1.0 if any(rel_flags) else 0.0
    mrr = 0.0
    for rank, is_rel in enumerate(rel_flags, start=1):
        if is_rel:
            mrr = round(1.0 / rank, 4)
            break
    rel_count = 0
    prec_sum = 0.0
    for rank, is_rel in enumerate(rel_flags, start=1):
        if is_rel:
            rel_count += 1
            prec_sum += rel_count / rank
    ap = round(prec_sum / rel_count, 4) if rel_count > 0 else 0.0
    return hit_rate, ap, mrr


def _to_probability(x: float) -> float:
    """Chuyển logit sang xác suất [0, 1]; nếu điểm đã nằm trong [0, 1] (đã qua sigmoid) thì giữ nguyên."""
    if 0.0 <= x <= 1.0:
        return x
    return _sigmoid(x)


def compute_cross_encoder_retrieval_metrics(
    retrieved_texts: Sequence[str],
    reference_answer: str,
    k: int = 5,
    score_pairs_fn: Optional[Callable[[list[tuple[str, str]]], list[float]]] = None,
    chunk_prob_threshold: float = 0.50,
    claim_prob_threshold: float = 0.45,
) -> dict[str, Any]:
    """Đánh giá độc lập xuyên ngôn ngữ bằng Cross-Encoder (`BAAI/bge-reranker-v2-m3`).

    Không bị hiệu ứng anisotropy / bão hòa 1.0000 như cosine trên `e5-small`.
    """
    window = [str(t)[:1800] for t in list(retrieved_texts)[:k] if str(t).strip()]
    if not window or k <= 0 or not (reference_answer or "").strip():
        return {
            "hit_rate": 0.0,
            "context_recall": 0.0,
            "context_precision": 0.0,
            "mrr": 0.0,
            "mean_chunk_prob": 0.0,
            "judge": "cross_encoder",
        }

    if score_pairs_fn is None:
        from app.services.rag.embeddings import get_reranker_model

        reranker = get_reranker_model(provider="bge-m3")

        def _default_score(pairs: list[tuple[str, str]]) -> list[float]:
            raw = reranker.predict(pairs)
            return [float(x) for x in raw]

        score_pairs_fn = _default_score

    ref_text = reference_answer.strip()[:1200]
    claims = split_reference_claims(reference_answer)

    # 1. Chấm xác suất liên quan của từng chunk với đáp án chuẩn
    ref_pairs = [(ref_text, chunk) for chunk in window]
    ref_raw = score_pairs_fn(ref_pairs)
    ref_probs = [_to_probability(x) for x in ref_raw]
    rel_flags = [p >= chunk_prob_threshold for p in ref_probs]

    hit_rate, context_precision, mrr = _metrics_from_rel_flags(rel_flags)

    # 2. Chấm độ phủ ý (Context Recall): mỗi mệnh đề chuẩn có được ít nhất 1 chunk trong Top-K hậu thuẫn không
    claim_pairs: list[tuple[str, str]] = []
    for cl in claims:
        for chunk in window:
            claim_pairs.append((cl[:600], chunk))

    claim_raw = score_pairs_fn(claim_pairs) if claim_pairs else []
    n_chunks = len(window)
    covered = 0
    for c_idx in range(len(claims)):
        slice_raw = claim_raw[c_idx * n_chunks : (c_idx + 1) * n_chunks]
        best_prob = max((_to_probability(x) for x in slice_raw), default=0.0)
        if best_prob >= claim_prob_threshold:
            covered += 1

    context_recall = round(covered / max(1, len(claims)), 4)
    return {
        "hit_rate": hit_rate,
        "context_recall": context_recall,
        "context_precision": context_precision,
        "mrr": mrr,
        "mean_chunk_prob": round(sum(ref_probs) / len(ref_probs), 4),
        "judge": "cross_encoder",
    }


def compute_llm_judge_rag_metrics(
    question: str,
    reference_answer: str,
    retrieved_texts: Sequence[str],
    k: int = 5,
    llm_model: Optional[str] = None,
    fallback_score_pairs_fn: Optional[Callable[[list[tuple[str, str]]], list[float]]] = None,
) -> dict[str, Any]:
    """Giám khảo độc lập Gemini LLM-as-a-Judge cho Mục 5.1.A (không thiên lệch Dense, BM25 hay BGE-M3).

    Chỉ tốn 1 lời gọi Gemini duy nhất cho mỗi câu để đánh giá đồng thời:
    - Độ liên quan từng đoạn trong Top-K -> tính chính xác Hit Rate@K, MRR@K, Context Precision (AP@K).
    - Tỷ lệ ý cốt lõi của đáp án chuẩn được bao phủ -> Context Recall.
    - Mức độ bám sát giáo trình -> Faithfulness.
    Tự động fallback sang Cross-Encoder Judge nếu hết quota hoặc lỗi mạng.
    """
    window = [str(t)[:1500] for t in list(retrieved_texts)[:k] if str(t).strip()]
    if not window or k <= 0:
        return {
            "hit_rate": 0.0,
            "context_recall": 0.0,
            "context_precision": 0.0,
            "mrr": 0.0,
            "faithfulness": 0.0,
            "judge": "empty",
        }

    claims = split_reference_claims(reference_answer)
    claims_text = "\n".join(f"  {i + 1}. {c}" for i, c in enumerate(claims))
    chunks_text = "\n\n".join(f"[Đoạn {i + 1}]\n{txt}" for i, txt in enumerate(window))

    prompt = (
        "Bạn là giám khảo khoa học đánh giá hệ thống RAG học thuật (hỗ trợ song ngữ Việt - Anh).\n"
        "Hãy đánh giá khách quan các ĐOẠN TRÍCH GIÁO TRÌNH bên dưới so với CÂU HỎI và các Ý CHUẨN.\n"
        "Lưu ý: Đoạn trích có thể bằng tiếng Anh hoặc tiếng Việt; nếu đúng kiến thức chuyên môn thì vẫn tính là liên quan.\n"
        "Chỉ trả về DUY NHẤT một JSON hợp lệ theo đúng cấu trúc sau (không giải thích thêm):\n"
        "{\n"
        f'  "chunk_relevant": [<đúng {len(window)} giá trị true/false cho Đoạn 1..{len(window)}>],\n'
        f'  "covered_claims": <số nguyên từ 0 đến {len(claims)} — số ý chuẩn được bao phủ bởi tập đoạn trích>,\n'
        '  "faithfulness_score": <số thực 0.0..1.0 — mức độ các đoạn trích hậu thuẫn trực tiếp và không mâu thuẫn với đáp án chuẩn>\n'
        "}\n\n"
        f"CÂU HỎI: {question}\n\n"
        f"CÁC Ý CHUẨN ({len(claims)} ý):\n{claims_text}\n\n"
        f"CÁC ĐOẠN TRÍCH GIÁO TRÌNH ({len(window)} đoạn):\n{chunks_text}"
    )

    try:
        from app.config import settings
        from app.services.gemini_client import run_with_gemini_client

        target_model = llm_model or settings.default_llm_model

        def _call(client: Any) -> str:
            resp = client.models.generate_content(model=target_model, contents=prompt)
            return getattr(resp, "text", "") or ""

        raw = run_with_gemini_client(_call)
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if not match:
            raise ValueError(f"Phản hồi không chứa JSON hợp lệ: {raw[:180]}")
        data = json.loads(match.group(0))

        raw_flags = list(data.get("chunk_relevant") or [])
        rel_flags = [bool(raw_flags[i]) if i < len(raw_flags) else False for i in range(len(window))]
        hit_rate, context_precision, mrr = _metrics_from_rel_flags(rel_flags)

        covered = max(0, min(len(claims), int(data.get("covered_claims", 0))))
        context_recall = round(covered / max(1, len(claims)), 4)
        faithfulness = round(max(0.0, min(1.0, float(data.get("faithfulness_score", context_recall)))), 4)

        return {
            "hit_rate": hit_rate,
            "context_recall": context_recall,
            "context_precision": context_precision,
            "mrr": mrr,
            "faithfulness": faithfulness,
            "judge": "gemini_judge",
        }
    except Exception:
        ce = compute_cross_encoder_retrieval_metrics(
            retrieved_texts=window,
            reference_answer=reference_answer,
            k=k,
            score_pairs_fn=fallback_score_pairs_fn,
        )
        ce["faithfulness"] = ce.get("mean_chunk_prob", 0.0)
        ce["judge"] = "cross_encoder_fallback"
        return ce


def compute_noise_rate_at_k(retrieved_chunks: Sequence[dict[str, Any]], k: int = 5) -> float:
    """Tỷ lệ đoạn nhiễu học thuật (TOC/References/Index) trong Top-K."""
    window = list(retrieved_chunks)[:k]
    if not window:
        return 0.0
    try:
        from app.services.rag.noise_filter import compute_noise_profile
    except Exception:
        compute_noise_profile = None

    noisy = 0
    for chunk in window:
        n_score = chunk.get("noise_score")
        if n_score is not None:
            is_noisy = float(n_score) >= 0.70
        elif compute_noise_profile is not None:
            prof = compute_noise_profile(
                str(chunk.get("text", "")),
                str(chunk.get("section_title", "")),
            )
            is_noisy = bool(prof.get("is_noise"))
        else:
            is_noisy = False
        if is_noisy:
            noisy += 1
    return round(noisy / len(window), 4)


# ---------------------------------------------------------------------------
# 5.1.A — Tầng Generation Metrics (Faithfulness)
# ---------------------------------------------------------------------------

def build_gemini_faithfulness_judge(llm_model: Optional[str] = None) -> Callable[[str, list[str]], float]:
    """Tạo hàm chấm Faithfulness bằng Gemini LLM-as-a-Judge (trả về điểm 0.0..1.0)."""
    from app.config import settings
    from app.services.gemini_client import run_with_gemini_client

    target_model = llm_model or settings.default_llm_model

    def _judge(answer: str, context_texts: list[str]) -> float:
        context_block = "\n\n---\n\n".join(
            f"[Đoạn {i + 1}]\n{txt[:1500]}" for i, txt in enumerate(context_texts[:5])
        )
        prompt = (
            "Bạn là giám khảo kiểm định tính trung thực (Faithfulness) cho hệ thống RAG học thuật.\n"
            "Hãy kiểm tra từng luận điểm trong CÂU TRẢ LỜI xem có được hậu thuẫn bởi NGỮ CẢNH GIÁO TRÌNH bên dưới hay không.\n"
            "Chỉ trả về duy nhất một JSON hợp lệ theo định dạng:\n"
            '{"supported_claims": <int>, "total_claims": <int>, "faithfulness_score": <float từ 0.0 đến 1.0>}\n\n'
            f"NGỮ CẢNH GIÁO TRÌNH:\n{context_block}\n\n"
            f"CÂU TRẢ LỜI CẦN KIỂM ĐỊNH:\n{answer}"
        )

        def _call(client: Any) -> str:
            resp = client.models.generate_content(model=target_model, contents=prompt)
            return getattr(resp, "text", "") or ""

        raw = run_with_gemini_client(_call)
        match = re.search(r"\{.*?\}", raw, re.DOTALL)
        if not match:
            raise ValueError(f"Không trích xuất được JSON từ phản hồi LLM Judge: {raw[:200]}")
        data = json.loads(match.group(0))
        if "faithfulness_score" in data:
            return max(0.0, min(1.0, float(data["faithfulness_score"])))
        total = max(1, int(data.get("total_claims", 1)))
        supported = max(0, int(data.get("supported_claims", 0)))
        return max(0.0, min(1.0, supported / total))

    return _judge


def compute_faithfulness_score(
    answer: str,
    context_texts: list[str],
    use_llm_judge: bool = False,
    llm_model: Optional[str] = None,
) -> tuple[float, str]:
    """Tính Faithfulness (0.0..1.0), trả về `(score, method_used)`.

    Tự động fallback sang thuật toán deterministic nếu Gemini gặp lỗi / hết quota.
    """
    from app.services.rag.generation_eval import compute_faithfulness as _det_faithfulness

    if not answer or not answer.strip() or not context_texts:
        return 0.0, "empty"

    if use_llm_judge:
        try:
            judge = build_gemini_faithfulness_judge(llm_model=llm_model)
            score = _det_faithfulness(answer, context_texts, judge_fn=judge)
            return score, "gemini_judge"
        except Exception:
            pass

    return _det_faithfulness(answer, context_texts), "deterministic"


# ---------------------------------------------------------------------------
# 5.1.B — Tầng Chấm điểm Tổng thể (AI vs Giảng viên)
# ---------------------------------------------------------------------------

def compute_mae(y_true: Sequence[float], y_pred: Sequence[float]) -> float:
    """Mean Absolute Error (MAE)."""
    if len(y_true) != len(y_pred) or not y_true:
        raise ValueError("y_true và y_pred phải có cùng độ dài và không rỗng.")
    err = sum(abs(float(a) - float(b)) for a, b in zip(y_true, y_pred)) / len(y_true)
    return round(err, 4)


def compute_rmse(y_true: Sequence[float], y_pred: Sequence[float]) -> float:
    """Root Mean Square Error (RMSE)."""
    if len(y_true) != len(y_pred) or not y_true:
        raise ValueError("y_true và y_pred phải có cùng độ dài và không rỗng.")
    mse = sum((float(a) - float(b)) ** 2 for a, b in zip(y_true, y_pred)) / len(y_true)
    return round(math.sqrt(mse), 4)


def compute_pearson_r(y_true: Sequence[float], y_pred: Sequence[float]) -> dict[str, Optional[float]]:
    """Hệ số tương quan Pearson (r) và giá trị kiểm định p-value."""
    if len(y_true) != len(y_pred) or len(y_true) < 2:
        raise ValueError("Cần ít nhất 2 cặp điểm để tính Pearson Correlation.")

    yt = [float(x) for x in y_true]
    yp = [float(x) for x in y_pred]
    if len(set(yt)) < 2 or len(set(yp)) < 2:
        return {"r": 0.0, "p_value": None}

    if _scipy_pearsonr is not None:
        res = _scipy_pearsonr(yt, yp)
        r_val = float(res.statistic) if hasattr(res, "statistic") else float(res[0])
        p_val = float(res.pvalue) if hasattr(res, "pvalue") else float(res[1])
        return {"r": round(r_val, 4), "p_value": round(p_val, 6)}

    mean_t = sum(yt) / len(yt)
    mean_p = sum(yp) / len(yp)
    num = sum((a - mean_t) * (b - mean_p) for a, b in zip(yt, yp))
    den_t = math.sqrt(sum((a - mean_t) ** 2 for a in yt))
    den_p = math.sqrt(sum((b - mean_p) ** 2 for b in yp))
    if den_t == 0 or den_p == 0:
        return {"r": 0.0, "p_value": None}
    return {"r": round(num / (den_t * den_p), 4), "p_value": None}


def _quantize_scores(
    scores: Sequence[float],
    step: float = 0.5,
    min_score: float = 0.0,
    max_score: float = 10.0,
) -> list[int]:
    max_bin = int(round((max_score - min_score) / step))
    bins: list[int] = []
    for s in scores:
        clamped = max(min_score, min(max_score, float(s)))
        idx = int(round((clamped - min_score) / step))
        bins.append(max(0, min(max_bin, idx)))
    return bins


def compute_qwk(
    y_true: Sequence[float],
    y_pred: Sequence[float],
    step: float = 0.5,
    min_score: float = 0.0,
    max_score: float = 10.0,
) -> float:
    """Quadratic Weighted Kappa (QWK) trên thang điểm lượng tử hóa (mặc định bước 0.5 điểm -> 21 mức 0..20)."""
    if len(y_true) != len(y_pred) or len(y_true) < 2:
        raise ValueError("Cần ít nhất 2 cặp điểm để tính QWK.")

    q_true = _quantize_scores(y_true, step=step, min_score=min_score, max_score=max_score)
    q_pred = _quantize_scores(y_pred, step=step, min_score=min_score, max_score=max_score)

    if q_true == q_pred:
        return 1.0

    num_ratings = int(round((max_score - min_score) / step)) + 1
    if _sklearn_kappa is not None:
        val = _sklearn_kappa(q_true, q_pred, labels=list(range(num_ratings)), weights="quadratic")
        return 0.0 if math.isnan(val) else round(float(val), 4)

    # Pure-Python fallback cho Quadratic Weighted Kappa
    n = len(q_true)
    conf = [[0] * num_ratings for _ in range(num_ratings)]
    hist_t = [0] * num_ratings
    hist_p = [0] * num_ratings
    for a, b in zip(q_true, q_pred):
        conf[a][b] += 1
        hist_t[a] += 1
        hist_p[b] += 1

    num = 0.0
    den = 0.0
    denom_sq = max(1, (num_ratings - 1) ** 2)
    for i in range(num_ratings):
        for j in range(num_ratings):
            w = ((i - j) ** 2) / denom_sq
            expected = (hist_t[i] * hist_p[j]) / n
            num += w * conf[i][j]
            den += w * expected

    if den == 0.0:
        return 0.0
    return round(1.0 - (num / den), 4)


def evaluate_grading_alignment(
    lecturer_scores: Sequence[float],
    ai_scores: Sequence[float],
) -> dict[str, Any]:
    """Tổng hợp đầy đủ bộ chỉ số đối chiếu điểm AI vs Giảng viên."""
    mae = compute_mae(lecturer_scores, ai_scores)
    rmse = compute_rmse(lecturer_scores, ai_scores)
    pearson = compute_pearson_r(lecturer_scores, ai_scores)
    qwk = compute_qwk(lecturer_scores, ai_scores)

    diffs = [float(p) - float(t) for t, p in zip(lecturer_scores, ai_scores)]
    abs_diffs = [abs(d) for d in diffs]
    n = len(diffs)

    return {
        "n_samples": n,
        "mae": mae,
        "rmse": rmse,
        "pearson_r": pearson["r"],
        "pearson_p_value": pearson["p_value"],
        "qwk": qwk,
        "mean_bias_ai_minus_lecturer": round(sum(diffs) / n, 4),
        "within_0_5_pt_rate": round(sum(1 for d in abs_diffs if d <= 0.5) / n, 4),
        "within_1_0_pt_rate": round(sum(1 for d in abs_diffs if d <= 1.0) / n, 4),
    }
