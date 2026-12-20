"""Truy vấn Hybrid RAG (Dense + BM25 + RRF + Cross-Encoder Rerank + Lọc liên quan) và định dạng ngữ cảnh."""

from __future__ import annotations

import re
from typing import Any, Optional

from app.config import settings
from app.services.rag.bm25_index import _get_course_stats, get_bm25_index
from app.services.rag.chroma_client import (
    _resolve_store_dep,
    get_chroma_collection,
    get_collection_name,
)
from app.services.rag.course_config import (
    resolve_course_embedding_provider,
    resolve_course_reranker_provider,
)
from app.services.rag.embeddings import (
    clean_oral_query,
    embed_texts,
    get_min_dense_similarity,
    get_reranker_model,
    is_rerank_score_relevant,
    normalize_course_id,
    tokenize_text,
)
from app.services.rag.index_manifest import active_where
from app.services.rag.noise_filter import compute_noise_profile
from app.services.rag.query_expansion import build_bilingual_query, detect_corpus_languages


_HIGHLIGHT_STOPWORDS = frozenset(
    {
        "la", "là", "gi", "gì", "nao", "nào", "nhu", "như", "the", "thế", "cua", "của",
        "va", "và", "trong", "ve", "về", "cho", "khi", "voi", "với", "tai", "tại", "tu", "từ",
        "hay", "hoac", "hoặc", "cac", "các", "nhung", "những", "mot", "một", "nay", "này",
        "kia", "do", "đó", "duoc", "được", "khong", "không", "co", "có", "de", "để", "neu", "nếu",
        "thi", "thì", "ma", "mà", "da", "đã", "se", "sẽ", "dang", "đang", "bi", "bị", "bang", "bằng",
        "trinh", "trình", "bay", "bày", "neu", "nêu", "giai", "giải", "thich", "thích", "phan", "phân",
        "tich", "tích", "so", "sánh", "sanh", "khai", "khái", "niem", "niệm", "dinh", "định", "nghia", "nghĩa",
        "and", "or", "for", "with", "what", "how", "why", "when", "where", "which", "who",
        "are", "was", "were", "can", "could", "should", "would", "from", "into", "onto",
        "this", "that", "these", "those", "between", "explain", "describe", "define",
        "compare", "contrast", "difference", "differences", "about",
    }
)
_HIGHLIGHT_TOKEN_RE = re.compile(r"[0-9A-Za-zÀ-ỹ]+(?:[-_][0-9A-Za-zÀ-ỹ]+)*")


def extract_matched_terms(chunk_text: str, *queries: Optional[str], limit: int = 16) -> list[str]:
    """Trích các từ khóa từ truy vấn (kể cả truy vấn song ngữ) xuất hiện thực sự trong đoạn chunk."""
    if not chunk_text:
        return []
    text_lower = chunk_text.lower()
    seen: set[str] = set()
    candidates: list[str] = []
    for q in queries:
        if not q or not q.strip():
            continue
        for tok in _HIGHLIGHT_TOKEN_RE.findall(q):
            low = tok.lower()
            if len(low) < 2 or low in _HIGHLIGHT_STOPWORDS or low in seen:
                continue
            seen.add(low)
            candidates.append(tok)

    matched: list[str] = []
    for tok in sorted(candidates, key=len, reverse=True):
        pattern = re.compile(rf"(?<![0-9A-Za-zÀ-ỹ]){re.escape(tok)}(?![0-9A-Za-zÀ-ỹ])", re.IGNORECASE)
        if pattern.search(text_lower):
            matched.append(tok)
            if len(matched) >= limit:
                break
    return matched


def _search_candidates_for_query(
    query_str: str,
    norm_course: str,
    effective_provider: str,
    collection: Any,
    pool_size: int,
    search_mode: str,
    candidates: dict[str, dict[str, Any]],
    channel: str = "primary",
    source_files: set[str] | None = None,
) -> None:
    """Thực hiện Dense + BM25 cho một truy vấn và điền thứ hạng theo kênh ('primary', 'bilingual', 'secondary')."""
    if not query_str or not query_str.strip():
        return
    if channel == "bilingual":
        dense_rank_key, bm25_rank_key = "bi_dense_rank", "bi_bm25_rank"
    elif channel == "secondary":
        dense_rank_key, bm25_rank_key = "sec_dense_rank", "sec_bm25_rank"
    else:
        dense_rank_key, bm25_rank_key = "dense_rank", "bm25_rank"
    record_primary_metrics = channel in ("primary", "bilingual")

    def _ensure_entry(
        chunk_id: str,
        text: str,
        source: str,
        course_val: str,
        idx_val: Any,
        section_val: str,
        n_score: Any,
        n_type: Any,
        page_start: Any = None,
        page_end: Any = None,
        start_offset: Any = None,
        end_offset: Any = None,
    ) -> dict[str, Any]:
        if chunk_id not in candidates:
            candidates[chunk_id] = {
                "id": chunk_id,
                "text": text,
                "source": source,
                "course_id": course_val,
                "index": idx_val,
                "section_title": section_val,
                "noise_score": n_score,
                "noise_type": n_type,
                "page_start": page_start,
                "page_end": page_end,
                "start_offset": start_offset,
                "end_offset": end_offset,
                "dense_sim": None,
                "dense_distance": None,
                "dense_rank": 999,
                "bm25_score": None,
                "bm25_rank": 999,
                "bi_dense_rank": 999,
                "bi_bm25_rank": 999,
                "sec_dense_rank": 999,
                "sec_bm25_rank": 999,
                "rrf_score": 0.0,
            }
        return candidates[chunk_id]

    if search_mode in ("hybrid", "dense"):
        embed_fn = _resolve_store_dep("embed_texts", embed_texts)
        query_vector = embed_fn([query_str], task="query", provider=effective_provider)
        results = collection.query(
            query_embeddings=query_vector,
            n_results=pool_size,
            where=active_where(norm_course, get_collection_name(effective_provider), source_files),
            include=["documents", "metadatas", "distances"],
        )
        if results and results.get("documents"):
            docs = results["documents"][0]
            metas = results["metadatas"][0] if results.get("metadatas") else [{}] * len(docs)
            distances = results["distances"][0] if results.get("distances") else [0.0] * len(docs)
            ids = results.get("ids", [[]])[0]
            for rank, (chunk_id, doc, meta, dist) in enumerate(zip(ids, docs, metas, distances), 1):
                meta = meta or {}
                sim = round(1.0 - float(dist), 4)
                entry = _ensure_entry(
                    chunk_id,
                    doc,
                    meta.get("source", "Không rõ"),
                    norm_course,
                    meta.get("index", 0),
                    meta.get("section_title", ""),
                    meta.get("noise_score"),
                    meta.get("noise_type"),
                    meta.get("page_start"),
                    meta.get("page_end"),
                    meta.get("start_offset"),
                    meta.get("end_offset"),
                )
                entry[dense_rank_key] = min(entry[dense_rank_key], rank)
                if record_primary_metrics:
                    prev_sim = entry.get("dense_sim")
                    if prev_sim is None or sim > float(prev_sim):
                        entry["dense_sim"] = sim
                        entry["dense_distance"] = round(float(dist), 4)

    if search_mode in ("hybrid", "bm25"):
        bm25_fn = _resolve_store_dep("get_bm25_index", get_bm25_index)
        bm25, bm25_docs = bm25_fn(norm_course, provider=effective_provider)
        if bm25 and bm25_docs:
            tokenized_q = tokenize_text(query_str)
            if tokenized_q:
                bm25_scores = bm25.get_scores(tokenized_q)
                top_bm25_indices = sorted(
                    (i for i, item in enumerate(bm25_docs) if not source_files or item["source"] in source_files),
                    key=lambda i: bm25_scores[i], reverse=True,
                )[:pool_size]

                for rank, idx in enumerate(top_bm25_indices, 1):
                    score = float(bm25_scores[idx])
                    if score <= 0:
                        continue
                    b_doc = bm25_docs[idx]
                    chunk_id = b_doc["id"]
                    entry = _ensure_entry(
                        chunk_id,
                        b_doc["text"],
                        b_doc["source"],
                        b_doc.get("course_id", norm_course),
                        b_doc["index"],
                        b_doc.get("section_title", ""),
                        b_doc.get("noise_score"),
                        b_doc.get("noise_type"),
                        b_doc.get("page_start"),
                        b_doc.get("page_end"),
                        b_doc.get("start_offset"),
                        b_doc.get("end_offset"),
                    )
                    entry[bm25_rank_key] = min(entry[bm25_rank_key], rank)
                    if record_primary_metrics:
                        prev_bm25 = entry.get("bm25_score")
                        rounded_score = round(score, 2)
                        if prev_bm25 is None or rounded_score > float(prev_bm25):
                            entry["bm25_score"] = rounded_score


def _compute_heading_match_ratio(
    section_title: str,
    primary_tokens: set[str],
    primary_phrase: str,
    bi_tokens: set[str],
    bi_phrase: str,
) -> tuple[float, bool]:
    """Đo mức độ khớp giữa tiêu đề mục (`section_title`) và truy vấn để ưu tiên mục định nghĩa chính."""
    sec = (section_title or "").strip()
    if not sec:
        return 0.0, False
    sec_lower = sec.lower()
    exact_phrase = (
        (len(primary_phrase) >= 6 and primary_phrase in sec_lower)
        or (len(bi_phrase) >= 6 and bi_phrase in sec_lower)
    )
    sec_tokens = set(tokenize_text(sec))
    if not sec_tokens:
        return (1.0 if exact_phrase else 0.0), exact_phrase
    p_ratio = (len(primary_tokens & sec_tokens) / len(primary_tokens)) if primary_tokens else 0.0
    b_ratio = (len(bi_tokens & sec_tokens) / len(bi_tokens)) if bi_tokens else 0.0
    best_ratio = max(p_ratio, b_ratio)
    if exact_phrase:
        best_ratio = max(best_ratio, 1.0)
    return best_ratio, exact_phrase


def _strip_section_prefix(text: str) -> str:
    s = text.strip()
    if s.startswith("["):
        nl = s.find("]\n")
        if nl != -1:
            return s[nl + 2 :].strip()
    return s


def _extract_tail_excerpt(text: str, max_chars: int = 380) -> str:
    """Lấy phần cuối của chunk liền trước theo ranh giới từ/câu để không cắt ngang chữ."""
    cleaned = text.strip()
    if len(cleaned) <= max_chars:
        return cleaned
    tail = cleaned[-max_chars:].strip()
    first_space = tail.find(" ")
    if first_space != -1 and first_space < len(tail) - 1:
        tail = tail[first_space + 1 :].strip().lstrip(".,:;|-)]} ")
    return tail


def _extract_head_excerpt(text: str, max_chars: int = 380) -> str:
    """Lấy phần đầu của chunk liền sau theo ranh giới từ/câu để không cắt ngang chữ."""
    cleaned = text.strip()
    if len(cleaned) <= max_chars:
        return cleaned
    head = cleaned[:max_chars].strip()
    last_space = head.rfind(" ")
    if last_space > max_chars // 2:
        head = head[:last_space].strip().rstrip(",:;-([ ")
    return head


def _attach_neighbor_context(
    chunks: list[dict[str, Any]],
    norm_course: str,
    effective_provider: str,
    neighbor_max_chars: int = 380,
) -> None:
    """Mở rộng ngữ cảnh với chunk liền kề cùng tài liệu & cùng mục, tránh trùng lặp giữa các chunk đã chọn."""
    if not chunks:
        return
    bm25_fn = _resolve_store_dep("get_bm25_index", get_bm25_index)
    _, bm25_docs = bm25_fn(norm_course, provider=effective_provider)
    if not bm25_docs:
        return
    by_src_idx: dict[tuple[str, int], dict[str, Any]] = {}
    for doc in bm25_docs:
        try:
            by_src_idx[(str(doc["source"]), int(doc["index"]))] = doc
        except (TypeError, ValueError):
            continue

    selected_keys: set[tuple[str, int]] = set()
    for c in chunks:
        try:
            selected_keys.add((str(c.get("source", "")), int(c.get("index", 0))))
        except (TypeError, ValueError):
            continue

    claimed_neighbors: set[tuple[str, int]] = set()

    for c in chunks:
        src = str(c.get("source", ""))
        sec = str(c.get("section_title", ""))
        try:
            idx = int(c.get("index", 0))
        except (TypeError, ValueError):
            continue

        base_text = str(c.get("text", "")).strip()
        parts: list[str] = [base_text]
        neighbors: list[dict[str, Any]] = []

        prev_key = (src, idx - 1)
        if prev_key not in selected_keys and prev_key not in claimed_neighbors:
            prev_doc = by_src_idx.get(prev_key)
            if prev_doc and str(prev_doc.get("section_title", "")) == sec:
                prev_body = _strip_section_prefix(str(prev_doc.get("text", "")))
                prev_excerpt = _extract_tail_excerpt(prev_body, max_chars=neighbor_max_chars)
                if prev_excerpt and prev_excerpt not in parts[0]:
                    prefix_dots = "..." if len(prev_excerpt) < len(prev_body) else ""
                    parts.insert(0, f"{prefix_dots}{prev_excerpt}")
                    neighbors.append({**prev_doc, "text": prev_excerpt, "retrieved_by": "neighbor"})
                    claimed_neighbors.add(prev_key)

        next_key = (src, idx + 1)
        if next_key not in selected_keys and next_key not in claimed_neighbors:
            next_doc = by_src_idx.get(next_key)
            if next_doc and str(next_doc.get("section_title", "")) == sec:
                next_body = _strip_section_prefix(str(next_doc.get("text", "")))
                next_excerpt = _extract_head_excerpt(next_body, max_chars=neighbor_max_chars)
                if next_excerpt and next_excerpt not in parts[-1]:
                    suffix_dots = "..." if len(next_excerpt) < len(next_body) else ""
                    parts.append(f"{next_excerpt}{suffix_dots}")
                    neighbors.append({**next_doc, "text": next_excerpt, "retrieved_by": "neighbor"})
                    claimed_neighbors.add(next_key)

        if len(parts) > 1:
            c["expanded_text"] = "\n".join(parts)
            c["neighbor_references"] = neighbors


def chunks_with_neighbor_references(chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    result = list(chunks)
    seen = {item.get("id") for item in chunks}
    for chunk in chunks:
        for neighbor in chunk.get("neighbor_references", []):
            if neighbor.get("id") not in seen:
                result.append(neighbor)
                seen.add(neighbor.get("id"))
    return result


def _select_diverse_top_k(
    candidate_list: list[dict[str, Any]],
    top_k: int,
    max_per_section: int = 2,
) -> list[dict[str, Any]]:
    """Chọn Top-K ưu tiên thứ hạng nhưng tránh dồn toàn bộ kết quả vào duy nhất 1 mục trùng lặp."""
    if len(candidate_list) <= top_k:
        return candidate_list[:top_k]

    selected: list[dict[str, Any]] = []
    deferred: list[dict[str, Any]] = []
    section_counts: dict[tuple[str, str], int] = {}

    for c in candidate_list:
        sec = str(c.get("section_title", "") or "").strip()
        src = str(c.get("source", "") or "").strip()
        if sec:
            key = (src, sec)
            if section_counts.get(key, 0) >= max_per_section:
                deferred.append(c)
                continue
            section_counts[key] = section_counts.get(key, 0) + 1
        selected.append(c)
        if len(selected) >= top_k:
            return selected

    for c in deferred:
        if len(selected) >= top_k:
            break
        selected.append(c)
    return selected


def query_relevant_chunks(
    query_text: str,
    course_id: str = "default",
    top_k: int = 3,
    score_threshold: Optional[float] = None,
    search_mode: str = "hybrid",
    use_rerank: bool = False,
    embedding_provider: Optional[str] = None,
    reranker_provider: Optional[str] = None,
    secondary_query: Optional[str] = None,
    secondary_weight: float = 0.35,
    expand_neighbors: bool = False,
    expand_bilingual: bool = True,
    source_files: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Truy vấn nâng cao các đoạn giáo trình liên quan nhất (Hybrid Dense + BM25 + Song ngữ Việt-Anh + RRF + Rerank + Lọc liên quan)."""
    if not query_text or not query_text.strip():
        return []
    if search_mode not in {"dense", "bm25", "hybrid"}:
        raise ValueError("search_mode phải là 'dense', 'bm25' hoặc 'hybrid'.")
    if top_k < 1:
        return []

    norm_course = normalize_course_id(course_id)
    effective_provider = resolve_course_embedding_provider(norm_course, embedding_provider)
    get_coll = _resolve_store_dep("get_chroma_collection", get_chroma_collection)
    collection = get_coll(effective_provider)
    coll_name = get_collection_name(effective_provider)

    stats = _get_course_stats(collection, norm_course, coll_name)
    course_count = int(stats.get("count", 0))

    if course_count == 0:
        return []

    cleaned_query = clean_oral_query(query_text)
    candidate_pool_size = min(max(top_k * 6, 20), course_count)
    candidates: dict[str, dict[str, Any]] = {}

    _search_candidates_for_query(
        query_str=cleaned_query,
        norm_course=norm_course,
        effective_provider=effective_provider,
        collection=collection,
        pool_size=candidate_pool_size,
        search_mode=search_mode,
        candidates=candidates,
        channel="primary",
        source_files=source_files,
    )

    bilingual_query = ""
    if expand_bilingual:
        bm25_fn = _resolve_store_dep("get_bm25_index", get_bm25_index)
        _, corpus_docs = bm25_fn(norm_course, provider=effective_provider)
        corpus_langs = detect_corpus_languages(corpus_docs) if corpus_docs else None
        bilingual_query = build_bilingual_query(cleaned_query, corpus_languages=corpus_langs)
    if bilingual_query and bilingual_query.lower() != cleaned_query.lower():
        _search_candidates_for_query(
            query_str=bilingual_query,
            norm_course=norm_course,
            effective_provider=effective_provider,
            collection=collection,
            pool_size=candidate_pool_size,
            search_mode=search_mode,
            candidates=candidates,
            channel="bilingual",
            source_files=source_files,
        )

    if secondary_query and secondary_query.strip():
        cleaned_secondary = clean_oral_query(secondary_query)
        if (
            cleaned_secondary
            and len(cleaned_secondary) >= 6
            and cleaned_secondary.lower() != cleaned_query.lower()
        ):
            sec_pool = min(max(top_k * 3, 10), course_count)
            _search_candidates_for_query(
                query_str=cleaned_secondary,
                norm_course=norm_course,
                effective_provider=effective_provider,
                collection=collection,
                pool_size=sec_pool,
                search_mode=search_mode,
                candidates=candidates,
                channel="secondary",
                source_files=source_files,
            )

    if not candidates:
        return []

    drop_thr = float(getattr(settings, "rag_noise_drop_threshold", 0.70) or 0.70)
    penalty_thr = float(getattr(settings, "rag_noise_penalty_threshold", 0.40) or 0.40)
    raw_candidates = list(candidates.values())
    filtered_candidates: list[dict[str, Any]] = []
    for c in raw_candidates:
        stored_score = c.get("noise_score")
        stored_type = c.get("noise_type")
        if isinstance(stored_score, (int, float)) and stored_type:
            n_score = float(stored_score)
            n_type = str(stored_type)
        else:
            prof = compute_noise_profile(
                str(c.get("text", "")), str(c.get("section_title", ""))
            )
            n_score = float(prof["noise_score"])
            n_type = str(prof["noise_type"])
        c["noise_score"] = n_score
        c["noise_type"] = n_type
        if n_score < drop_thr:
            filtered_candidates.append(c)

    primary_tokens = set(tokenize_text(cleaned_query))
    primary_phrase = " ".join(cleaned_query.lower().split()).strip("?.!,;:")
    bi_tokens = set(tokenize_text(bilingual_query)) if bilingual_query else set()
    bi_phrase = " ".join(bilingual_query.lower().split()).strip("?.!,;:") if bilingual_query else ""

    candidate_list = filtered_candidates if filtered_candidates else raw_candidates
    k_constant = 60.0
    bilingual_weight = 0.85
    for c in candidate_list:
        retrieval_sources = []
        if (
            c.get("dense_rank", 999) != 999
            or c.get("bi_dense_rank", 999) != 999
            or c.get("sec_dense_rank", 999) != 999
        ):
            retrieval_sources.append("dense")
        if (
            c.get("bm25_rank", 999) != 999
            or c.get("bi_bm25_rank", 999) != 999
            or c.get("sec_bm25_rank", 999) != 999
        ):
            retrieval_sources.append("BM25")
        c["retrieved_by"] = " + ".join(retrieval_sources) or "unknown"

        score_dense = (
            1.0 / (k_constant + c["dense_rank"]) if c.get("dense_rank", 999) < 999 else 0.0
        )
        score_bm25 = (
            1.0 / (k_constant + c["bm25_rank"]) if c.get("bm25_rank", 999) < 999 else 0.0
        )
        bi_dense = (
            bilingual_weight / (k_constant + c["bi_dense_rank"])
            if c.get("bi_dense_rank", 999) < 999
            else 0.0
        )
        bi_bm25 = (
            bilingual_weight / (k_constant + c["bi_bm25_rank"])
            if c.get("bi_bm25_rank", 999) < 999
            else 0.0
        )
        sec_dense = (
            secondary_weight / (k_constant + c["sec_dense_rank"])
            if c.get("sec_dense_rank", 999) < 999
            else 0.0
        )
        sec_bm25 = (
            secondary_weight / (k_constant + c["sec_bm25_rank"])
            if c.get("sec_bm25_rank", 999) < 999
            else 0.0
        )
        base_rrf = score_dense + score_bm25 + bi_dense + bi_bm25 + sec_dense + sec_bm25
        heading_ratio, exact_heading = _compute_heading_match_ratio(
            str(c.get("section_title", "")),
            primary_tokens,
            primary_phrase,
            bi_tokens,
            bi_phrase,
        )
        heading_boost = 0.0
        if exact_heading:
            heading_boost = 0.012
        elif heading_ratio >= 0.5:
            heading_boost = 0.008 * heading_ratio
        base_rrf += heading_boost
        c["_heading_rerank_bonus"] = (
            0.15 if exact_heading else (0.08 * heading_ratio if heading_ratio >= 0.6 else 0.0)
        )

        n_score = float(c.get("noise_score", 0.0))
        if penalty_thr <= n_score < drop_thr:
            base_rrf *= max(0.3, 1.0 - 0.5 * n_score)
        c["rrf_score"] = round(base_rrf, 5)
        c.pop("bi_dense_rank", None)
        c.pop("bi_bm25_rank", None)
        c.pop("sec_dense_rank", None)
        c.pop("sec_bm25_rank", None)

    candidate_list.sort(key=lambda x: x["rrf_score"], reverse=True)

    effective_reranker = resolve_course_reranker_provider(norm_course, reranker_provider)
    rerank_applied = False
    if use_rerank and len(candidate_list) > 1:
        reranker_fn = _resolve_store_dep("get_reranker_model", get_reranker_model)
        reranker = reranker_fn(provider=effective_reranker)
        if reranker is not None:
            rerank_limit = min(len(candidate_list), max(top_k * 4, 12))
            rerank_head = candidate_list[:rerank_limit]
            rerank_tail = candidate_list[rerank_limit:]
            rerank_query = (
                f"{cleaned_query} | {bilingual_query}"
                if bilingual_query
                else cleaned_query
            )
            pairs = [[rerank_query, c["text"]] for c in rerank_head]
            try:
                rerank_scores = reranker.predict(pairs)
                rerank_scale = 5.0 if effective_reranker == "minilm" else 1.0
                for c, r_score in zip(rerank_head, rerank_scores):
                    c["rerank_score"] = round(float(r_score), 4)
                    c["method"] = f"{search_mode.title()} + Cross-Encoder Rerank"
                rerank_head.sort(
                    key=lambda x: float(x.get("rerank_score") or 0.0)
                    + float(x.get("_heading_rerank_bonus") or 0.0) * rerank_scale,
                    reverse=True,
                )
                for c in rerank_tail:
                    c["method"] = f"{search_mode.title()} RRF"
                candidate_list = rerank_head + rerank_tail
                rerank_applied = True
            except Exception:
                for c in candidate_list:
                    c["method"] = f"{search_mode.title()} RRF"
        else:
            for c in candidate_list:
                c["method"] = f"{search_mode.title()} RRF"
    else:
        for c in candidate_list:
            c["method"] = f"{search_mode.title()} RRF"

    if score_threshold is not None:
        candidate_list = [
            c
            for c in candidate_list
            if c.get("dense_sim") is None or c["dense_sim"] >= score_threshold
        ]
    elif getattr(settings, "rag_min_relevance_enabled", True) and search_mode != "bm25":
        min_dense = get_min_dense_similarity(effective_provider)
        relevant: list[dict[str, Any]] = []
        backfill_candidates: list[dict[str, Any]] = []
        for c in candidate_list:
            dense_val = c.get("dense_sim")
            bm25_val = float(c.get("bm25_score") or 0.0)
            passes_lexical_or_dense = (
                (dense_val is not None and float(dense_val) >= min_dense)
                or bm25_val >= (8.0 if dense_val is None else 6.0)
            )
            if rerank_applied:
                r_score = c.get("rerank_score")
                if r_score is not None and is_rerank_score_relevant(float(r_score), effective_reranker):
                    relevant.append(c)
                elif passes_lexical_or_dense:
                    # Giữ lại các đoạn có độ tương đồng ngữ nghĩa/từ khóa cao để bổ sung nếu reranker lọc quá gắt
                    backfill_candidates.append(c)
            else:
                if passes_lexical_or_dense:
                    relevant.append(c)
        # Chỉ bổ sung khi truy vấn đã có ít nhất 1 đoạn vượt ngưỡng reranker (tránh lọt truy vấn ngoài chủ đề)
        if rerank_applied and 0 < len(relevant) < top_k and backfill_candidates:
            seen_ids = {c["id"] for c in relevant}
            for extra in backfill_candidates:
                if extra["id"] in seen_ids:
                    continue
                relevant.append(extra)
                seen_ids.add(extra["id"])
                if len(relevant) >= top_k:
                    break
        candidate_list = relevant

    selected = _select_diverse_top_k(candidate_list, top_k=top_k)
    active_queries = [cleaned_query, bilingual_query]
    if secondary_query and secondary_query.strip():
        active_queries.append(clean_oral_query(secondary_query))
    for c in selected:
        c.pop("_heading_rerank_bonus", None)
        c["matched_terms"] = extract_matched_terms(str(c.get("text") or ""), *active_queries)
    if expand_neighbors and selected:
        _attach_neighbor_context(selected, norm_course, effective_provider)
    return selected


def format_rag_context(chunks: list[dict[str, Any]]) -> str:
    """Định dạng danh sách đoạn trích xuất ngắn gọn, tự gộp các chunk liền kề cùng mục để tránh lặp ngữ cảnh."""
    if not chunks:
        return ""

    # Gom các chunk liền kề cùng (source, section_title) thành 1 đoạn liên tục trước khi format
    merged_blocks: list[dict[str, Any]] = []
    block_by_tail: dict[tuple[str, str, int], dict[str, Any]] = {}

    for c in chunks:
        src = str(c.get("source", "Không rõ"))
        sec = str(c.get("section_title", ""))
        raw_idx = c.get("index")
        try:
            idx = int(raw_idx) if raw_idx is not None else None
        except (TypeError, ValueError):
            idx = None
        body_text = str(c.get("expanded_text") or c.get("text") or "").strip()
        p_start = c.get("page_start")
        p_end = c.get("page_end") or p_start

        if idx is not None and (src, sec, idx - 1) in block_by_tail:
            prev_block = block_by_tail.pop((src, sec, idx - 1))
            cont_body = _strip_section_prefix(body_text) if sec else body_text
            if cont_body and cont_body not in prev_block["body"]:
                prev_block["body"] = f"{prev_block['body']}\n{cont_body}"
            if p_end is not None:
                prev_block["page_end"] = p_end
            block_by_tail[(src, sec, idx)] = prev_block
            continue

        block = {
            "source": src,
            "page_start": p_start,
            "page_end": p_end,
            "body": body_text,
        }
        merged_blocks.append(block)
        if idx is not None:
            block_by_tail[(src, sec, idx)] = block

    formatted = []
    for i, blk in enumerate(merged_blocks, 1):
        header_parts = [f"Đoạn trích {i}", f"Nguồn: {blk['source']}"]
        page_start = blk.get("page_start")
        page_end = blk.get("page_end") or page_start
        if page_start is not None:
            header_parts.append(
                f"Trang/Slide: {page_start}"
                if page_end == page_start
                else f"Trang/Slide: {page_start}-{page_end}"
            )
        formatted.append(f"[{' | '.join(header_parts)}]\n{blk['body']}")
    return "\n\n---\n\n".join(formatted)
