"""Các thực nghiệm khoa học độc lập (5.1.A, 5.1.B, 5.2) chạy trên dữ liệu CNPM mà không sửa mã nguồn `app/`."""

from __future__ import annotations

import hashlib
import math
import os
import time
from pathlib import Path
from typing import Any, Optional

import chromadb
from rank_bm25 import BM25Okapi

from app.config import settings
from app.schemas.eval_schema import EvaluationRequest, RagConfig
from app.services.grading_service import evaluate_oral_answer
from app.services.rag.chunking import chunk_text_recursive
from app.services.rag.embeddings import (
    clean_oral_query,
    embed_texts,
    get_active_embedding_name,
    normalize_embedding_provider,
    tokenize_text,
)
from app.services.rag.extractors import extract_document_with_pages
from app.services.rag.retriever import query_relevant_chunks
from app.services.rag.suggest import suggest_reference_answer
from scripts.scientific_eval.dataset import stratified_sample
from scripts.scientific_eval.metrics import (
    compute_context_precision,
    compute_context_recall,
    compute_cross_encoder_retrieval_metrics,
    compute_cross_lingual_retrieval_metrics,
    compute_faithfulness_score,
    compute_hit_rate_at_k,
    compute_llm_judge_rag_metrics,
    compute_mrr_at_k,
    compute_noise_rate_at_k,
    evaluate_grading_alignment,
)


def _avg(vals: list[float]) -> float:
    return round(sum(vals) / len(vals), 4) if vals else 0.0


def _gold_source_recall(chunks: list[dict[str, Any]], gold_sources: list[dict[str, Any]]) -> float | None:
    if not gold_sources:
        return None
    hits = 0
    for gold in gold_sources:
        page = gold.get("page")
        if any(chunk.get("source") == gold["source"] and (
            page is None or (
                chunk.get("page_start") is not None
                and chunk["page_start"] <= page <= (chunk.get("page_end") or chunk["page_start"])
            )
        ) for chunk in chunks):
            hits += 1
    return hits / len(gold_sources)


# ---------------------------------------------------------------------------
# 5.1.A — Thực nghiệm đối chứng: Chỉ Dense vs Chỉ BM25 vs Hybrid (Dense + BM25 + RRF)
# ---------------------------------------------------------------------------

def run_retrieval_mode_comparison(
    items: list[dict[str, Any]],
    course_id: str = "CNPM",
    top_k: int = 5,
    modes: tuple[str, ...] = ("dense", "bm25", "hybrid", "hybrid_rerank", "hybrid_rerank_bilingual"),
    judge_mode: str = "llm",
    sample_size: Optional[int] = None,
    llm_model: Optional[str] = None,
) -> dict[str, Any]:
    """Đo riêng Dense, BM25, hợp nhất hybrid, rerank và mở rộng song ngữ."""
    eval_items = (
        stratified_sample(items, sample_size=min(sample_size, len(items)), seed=42)
        if sample_size and sample_size < len(items)
        else list(items)
    )

    # Nạp sẵn Cross-Encoder 1 lần duy nhất (dùng trực tiếp nếu judge_mode='cross-encoder' hoặc làm fallback nếu Gemini lỗi)
    _reranker_cache: dict[str, Any] = {}

    def _ce_score_pairs(pairs: list[tuple[str, str]]) -> list[float]:
        if "model" not in _reranker_cache:
            from app.services.rag.embeddings import get_reranker_model

            _reranker_cache["model"] = get_reranker_model(provider="bge-m3")
        raw = _reranker_cache["model"].predict(pairs)
        return [float(x) for x in raw]

    summary_by_mode: dict[str, dict[str, Any]] = {}
    details_by_mode: dict[str, list[dict[str, Any]]] = {}

    for mode in modes:
        variants = {
            "dense": ("dense", False, False),
            "bm25": ("bm25", False, False),
            "hybrid": ("hybrid", False, False),
            "hybrid_rerank": ("hybrid", True, False),
            "hybrid_rerank_bilingual": ("hybrid", True, True),
        }
        search_mode, rerank, bilingual = variants[mode]
        t0 = time.perf_counter()
        hit_rates: list[float] = []
        recalls: list[float] = []
        precisions: list[float] = []
        mrrs: list[float] = []
        noises: list[float] = []
        faiths: list[float] = []
        latencies: list[float] = []
        gold_recalls: list[float] = []
        judge_counts: dict[str, int] = {}
        mode_details: list[dict[str, Any]] = []

        print(
            f"[RETRIEVAL] Đang chạy chế độ '{mode}' trên {len(eval_items)} câu hỏi "
            f"(course={course_id}, top_k={top_k}, judge={judge_mode})...",
            flush=True,
        )

        for idx, item in enumerate(eval_items, start=1):
            q = item["question"]
            ref_answer = item.get("reference_answer") or ""
            print(f"  [{mode.upper()} {idx}/{len(eval_items)}] Câu #{item['id']}: {q[:65]}...", flush=True)

            query_start = time.perf_counter()
            chunks = query_relevant_chunks(
                query_text=q,
                course_id=course_id,
                top_k=top_k,
                search_mode=search_mode,
                use_rerank=rerank,
                expand_bilingual=bilingual,
            )
            latency_ms = (time.perf_counter() - query_start) * 1000
            latencies.append(latency_ms)
            gold_recall = _gold_source_recall(chunks, item.get("gold_sources") or [])
            if gold_recall is not None:
                gold_recalls.append(gold_recall)
            texts = [str(c.get("expanded_text") or c.get("text") or "") for c in chunks]

            if judge_mode == "llm":
                judged = compute_llm_judge_rag_metrics(
                    question=q,
                    reference_answer=ref_answer,
                    retrieved_texts=texts,
                    k=top_k,
                    llm_model=llm_model,
                    fallback_score_pairs_fn=_ce_score_pairs,
                )
                faith_val = judged.get("faithfulness")
            else:
                judged = compute_cross_encoder_retrieval_metrics(
                    retrieved_texts=texts,
                    reference_answer=ref_answer,
                    k=top_k,
                    score_pairs_fn=_ce_score_pairs,
                )
                faith_val = judged.get("mean_chunk_prob")

            hr = float(judged["hit_rate"])
            cr = float(judged["context_recall"])
            cp = float(judged["context_precision"])
            mrr = float(judged["mrr"])
            nr = compute_noise_rate_at_k(chunks, k=top_k)
            used_judge = str(judged.get("judge", judge_mode))

            hit_rates.append(hr)
            recalls.append(cr)
            precisions.append(cp)
            mrrs.append(mrr)
            noises.append(nr)
            if faith_val is not None:
                faiths.append(float(faith_val))
            judge_counts[used_judge] = judge_counts.get(used_judge, 0) + 1

            mode_details.append(
                {
                    "id": item["id"],
                    "chapter": item.get("chapter", ""),
                    "retrieved_count": len(chunks),
                    "retrieval_ms": round(latency_ms, 2),
                    "gold_recall_at_k": gold_recall,
                    "retrieved_sources": [{"source": chunk.get("source"), "page_start": chunk.get("page_start"), "page_end": chunk.get("page_end")} for chunk in chunks],
                    "hit_rate": hr,
                    "context_recall": cr,
                    "context_precision": cp,
                    "mrr": mrr,
                    "noise_rate": nr,
                    "faithfulness": faith_val,
                    "judge_used": used_judge,
                }
            )

        elapsed_s = round(time.perf_counter() - t0, 2)
        summary_by_mode[mode] = {
            "mode": mode,
            "n_questions": len(eval_items),
            "top_k": top_k,
            "judge_mode": judge_mode,
            "judge_counts": judge_counts,
            "context_recall": _avg(recalls),
            "gold_recall_at_k": _avg(gold_recalls) if gold_recalls else None,
            "gold_samples": len(gold_recalls),
            "retrieval_p95_ms": round(sorted(latencies)[math.ceil(len(latencies) * 0.95) - 1], 2) if latencies else None,
            "context_precision": _avg(precisions),
            "hit_rate_at_k": _avg(hit_rates),
            "mrr_at_k": _avg(mrrs),
            "noise_rate_at_k": _avg(noises),
            "faithfulness": _avg(faiths) if faiths else None,
            "faithfulness_samples": len(faiths),
            "elapsed_seconds": elapsed_s,
        }
        details_by_mode[mode] = mode_details
        print(
            f"  -> {mode.upper()}: Context Recall={summary_by_mode[mode]['context_recall']:.4f}, "
            f"Context Precision={summary_by_mode[mode]['context_precision']:.4f}, "
            f"Hit@{top_k}={summary_by_mode[mode]['hit_rate_at_k']:.4f}, "
            f"MRR@{top_k}={summary_by_mode[mode]['mrr_at_k']:.4f}, "
            f"Faithfulness={summary_by_mode[mode]['faithfulness']} ({elapsed_s}s)",
            flush=True,
        )

    return {
        "course_id": course_id,
        "top_k": top_k,
        "judge_mode": judge_mode,
        "summary": summary_by_mode,
        "details": details_by_mode,
    }


# ---------------------------------------------------------------------------
# 5.2 — Grid Search / Ablation Study cho chunk_size (256, 512, 768, 1024 tokens, overlap 15%)
# ---------------------------------------------------------------------------

def _estimate_chars_per_token(sample_texts: list[str], provider: str) -> tuple[float, str]:
    """Đo tỷ lệ ký tự / token thực tế bằng tokenizer của model embedding (fallback 4.0 nếu offline)."""
    joined = "\n".join(t[:6000] for t in sample_texts if t).strip()
    if not joined:
        return 4.0, "default_heuristic"
    try:
        from transformers import AutoTokenizer

        model_name = get_active_embedding_name(provider)
        tok = AutoTokenizer.from_pretrained(model_name, local_files_only=False)
        token_ids = tok.encode(joined, add_special_tokens=False)
        if token_ids:
            ratio = len(joined) / len(token_ids)
            return round(max(2.5, min(6.0, ratio)), 3), f"tokenizer:{model_name}"
    except Exception:
        pass
    return 4.0, "heuristic_4chars_per_token"


def _list_course_docs(course_id: str) -> list[Path]:
    course_dir = settings.resolve_course_documents_dir(course_id)
    if not course_dir.exists():
        raise FileNotFoundError(f"Không tìm thấy thư mục giáo trình: {course_dir}")
    files: list[Path] = []
    for ext in ("*.pdf", "*.docx", "*.txt", "*.pptx"):
        files.extend(p for p in course_dir.rglob(ext) if not p.name.startswith("~$"))
    return sorted(set(files))


def _hybrid_search_isolated(
    query: str,
    collection: Any,
    bm25: BM25Okapi,
    bm25_ids: list[str],
    id_to_chunk: dict[str, dict[str, Any]],
    provider: str,
    top_k: int = 5,
    rrf_k: int = 60,
) -> list[dict[str, Any]]:
    """Truy vấn Hybrid (Dense + BM25 + RRF) hoàn toàn cô lập trên collection thực nghiệm."""
    cleaned_q = clean_oral_query(query)
    pool_size = max(top_k * 4, 20)

    # 1. Dense search
    q_emb = embed_texts([cleaned_q], task="query", provider=provider)[0]
    dense_res = collection.query(
        query_embeddings=[q_emb],
        n_results=min(pool_size, max(1, collection.count())),
        include=["documents", "metadatas", "distances"],
    )
    dense_ids = (dense_res.get("ids") or [[]])[0]

    # 2. BM25 search
    q_tokens = tokenize_text(cleaned_q)
    bm25_ranked_ids: list[str] = []
    if q_tokens and bm25_ids:
        scores = bm25.get_scores(q_tokens)
        ranked_idx = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:pool_size]
        bm25_ranked_ids = [bm25_ids[i] for i in ranked_idx if scores[i] > 0]

    # 3. Reciprocal Rank Fusion (RRF)
    rrf_scores: dict[str, float] = {}
    for rank, cid in enumerate(dense_ids, start=1):
        rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (rrf_k + rank)
    for rank, cid in enumerate(bm25_ranked_ids, start=1):
        rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (rrf_k + rank)

    ranked_cids = sorted(rrf_scores.keys(), key=lambda cid: rrf_scores[cid], reverse=True)[:top_k]
    results: list[dict[str, Any]] = []
    for cid in ranked_cids:
        chunk = dict(id_to_chunk.get(cid, {}))
        if chunk:
            chunk["rrf_score"] = round(rrf_scores[cid], 6)
            results.append(chunk)
    return results


def run_chunk_size_ablation(
    items: list[dict[str, Any]],
    course_id: str = "CNPM",
    chunk_sizes_tokens: tuple[int, ...] = (256, 512, 768, 1024),
    overlap_ratio: float = 0.15,
    sample_size: int = 30,
    top_k: int = 5,
    eval_db_dir: Optional[Path] = None,
    graded_records: Optional[list[dict[str, Any]]] = None,
    judge_mode: str = "llm",
    llm_model: Optional[str] = None,
) -> dict[str, Any]:
    """Grid Search trên 4 cấu hình chunk_size (tokens) với overlap 15% trong ChromaDB tạm riêng biệt."""
    provider = normalize_embedding_provider(settings.embedding_provider)
    docs = _list_course_docs(course_id)
    if not docs:
        raise FileNotFoundError(f"Không có file giáo trình nào trong môn {course_id}.")

    # Đọc toàn bộ tài liệu 1 lần duy nhất để tiết kiệm thời gian extract PDF
    extracted_docs: list[tuple[str, str, list[tuple[int, str]]]] = []
    for doc_idx, doc_path in enumerate(docs, start=1):
        print(f"[CHUNK ABLATION] Đang đọc tài liệu ({doc_idx}/{len(docs)}): {doc_path.name}...", flush=True)
        raw_text, page_entries = extract_document_with_pages(str(doc_path), raise_on_error=True)
        extracted_docs.append((doc_path.name, raw_text, page_entries or []))

    print("[CHUNK ABLATION] Đang đo tỷ lệ ký tự/token trên bộ giáo trình...", flush=True)
    chars_per_token, tok_source = _estimate_chars_per_token([d[1] for d in extracted_docs], provider)
    sampled_items = stratified_sample(items, sample_size=min(sample_size, len(items)), seed=42)

    db_path = eval_db_dir or (settings.resolved_documents_dir.parent / "eval_chroma_db")
    db_path.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(db_path))

    # Lazy-load Cross-Encoder chỉ khi cần (judge_mode='cross-encoder' hoặc fallback nếu Gemini lỗi)
    _ce_cache: dict[str, Any] = {}

    def _ablation_ce_score(pairs: list[tuple[str, str]]) -> list[float]:
        if "model" not in _ce_cache:
            from app.services.rag.embeddings import get_reranker_model

            _ce_cache["model"] = get_reranker_model(provider="bge-m3")
        raw = _ce_cache["model"].predict(pairs)
        return [float(x) for x in raw]

    # Map câu hỏi đã có điểm giảng viên (nếu có) để tính MAE theo từng chunk_size
    graded_by_id = {int(r["id"]): r for r in (graded_records or []) if str(r.get("id", "")).isdigit()}

    results_list: list[dict[str, Any]] = []
    print(
        f"[CHUNK ABLATION] course={course_id}, docs={len(extracted_docs)}, "
        f"N={len(sampled_items)} câu, ratio={chars_per_token} chars/token ({tok_source}), judge={judge_mode}",
        flush=True,
    )

    for tok_size in chunk_sizes_tokens:
        overlap_tok = max(1, int(round(tok_size * overlap_ratio)))
        char_size = max(250, int(round(tok_size * chars_per_token)))
        char_overlap = max(40, int(round(overlap_tok * chars_per_token)))

        t0 = time.perf_counter()
        all_chunks: list[dict[str, Any]] = []
        for source_name, raw_text, _pages in extracted_docs:
            file_chunks = chunk_text_recursive(
                text=raw_text,
                source_name=source_name,
                course_id=course_id,
                chunk_size=char_size,
                overlap=char_overlap,
            )
            all_chunks.extend(file_chunks)

        coll_name = f"eval_{course_id.lower()}_tok{tok_size}"
        # Tạo mới hoặc tái sử dụng collection nếu số lượng chunk khớp hoàn toàn
        collection = client.get_or_create_collection(name=coll_name, metadata={"hnsw:space": "cosine"})

        ids: list[str] = []
        texts: list[str] = []
        metas: list[dict[str, Any]] = []
        id_to_chunk: dict[str, dict[str, Any]] = {}

        for idx, ch in enumerate(all_chunks):
            cid = hashlib.md5(f"{coll_name}:{ch['source']}:{idx}:{len(ch['text'])}".encode("utf-8")).hexdigest()
            ids.append(cid)
            texts.append(ch["text"])
            metas.append(
                {
                    "source": ch["source"],
                    "index": idx,
                    "section_title": ch.get("section_title", ""),
                    "noise_score": float(ch.get("noise_score", 0.0)),
                }
            )
            id_to_chunk[cid] = {
                "id": cid,
                "text": ch["text"],
                "source": ch["source"],
                "section_title": ch.get("section_title", ""),
                "noise_score": float(ch.get("noise_score", 0.0)),
            }

        if collection.count() != len(ids):
            try:
                client.delete_collection(name=coll_name)
            except Exception:
                pass
            collection = client.get_or_create_collection(name=coll_name, metadata={"hnsw:space": "cosine"})
            print(f"  [tok={tok_size}] Đang tạo embedding cho {len(texts)} chunks (char_size={char_size}, overlap={char_overlap})...", flush=True)

            def _on_embed_progress(done: int, total: int) -> None:
                pct = int(round(100.0 * done / max(1, total)))
                print(f"    [tok={tok_size}] Embedding: {done}/{total} chunks ({pct}%)", flush=True)

            embeddings = embed_texts(
                texts,
                task="document",
                provider=provider,
                progress_callback=_on_embed_progress,
            )
            batch_sz = 500
            for start in range(0, len(ids), batch_sz):
                end = start + batch_sz
                collection.upsert(
                    ids=ids[start:end],
                    documents=texts[start:end],
                    metadatas=metas[start:end],
                    embeddings=embeddings[start:end],
                )
        else:
            print(f"  [tok={tok_size}] Tái sử dụng index tạm có sẵn ({len(ids)} chunks).")

        # Build isolated BM25
        tokenized_corpus = [tokenize_text(t) for t in texts]
        bm25 = BM25Okapi(tokenized_corpus)

        recalls: list[float] = []
        precisions: list[float] = []
        hit_rates: list[float] = []
        mrrs: list[float] = []
        noises: list[float] = []

        # Nếu có graded_records, tính thêm MAE khi truyền ngữ cảnh của chunk_size này vào chấm điểm
        lecturer_scores: list[float] = []
        ai_scores: list[float] = []

        for q_idx, item in enumerate(sampled_items, start=1):
            if q_idx == 1 or q_idx % 5 == 0 or q_idx == len(sampled_items):
                print(f"  [tok={tok_size} | {q_idx}/{len(sampled_items)}] Đang truy xuất & chấm ({judge_mode}) câu #{item['id']}...", flush=True)
            chunks = _hybrid_search_isolated(
                query=item["question"],
                collection=collection,
                bm25=bm25,
                bm25_ids=ids,
                id_to_chunk=id_to_chunk,
                provider=provider,
                top_k=top_k,
            )
            c_texts = [c["text"] for c in chunks]
            ref_answer = item.get("reference_answer") or ""

            if judge_mode == "llm":
                judged = compute_llm_judge_rag_metrics(
                    question=item["question"],
                    reference_answer=ref_answer,
                    retrieved_texts=c_texts,
                    k=top_k,
                    llm_model=llm_model,
                    fallback_score_pairs_fn=_ablation_ce_score,
                )
            else:
                judged = compute_cross_encoder_retrieval_metrics(
                    retrieved_texts=c_texts,
                    reference_answer=ref_answer,
                    k=top_k,
                    score_pairs_fn=_ablation_ce_score,
                )
            recalls.append(float(judged["context_recall"]))
            precisions.append(float(judged["context_precision"]))
            hit_rates.append(float(judged["hit_rate"]))
            mrrs.append(float(judged["mrr"]))
            noises.append(compute_noise_rate_at_k(chunks, k=top_k))

            graded_row = graded_by_id.get(int(item["id"]))
            if graded_row is not None and c_texts:
                try:
                    # Gắn ngữ cảnh đã truy xuất của chunk_size hiện tại vào reference_answer để đánh giá MAE theo chunk_size
                    combined_ref = (
                        f"{graded_row.get('reference_answer') or ''}\n\n"
                        f"[NGỮ CẢNH GIÁO TRÌNH - chunk_size={tok_size} tokens]\n"
                        + "\n---\n".join(c_texts[:top_k])
                    ).strip()
                    req = EvaluationRequest(
                        course_id=course_id,
                        question=graded_row["question"],
                        reference_answer=combined_ref,
                        transcript=graded_row["student_answer"],
                        rag_config=RagConfig(enabled=False, top_k=top_k),
                        llm_model=llm_model,
                    )
                    res = evaluate_oral_answer(req)
                    lecturer_scores.append(float(graded_row["lecturer_score"]))
                    ai_scores.append(float(res.total_score))
                except Exception:
                    pass

        grading_stats = (
            evaluate_grading_alignment(lecturer_scores, ai_scores)
            if len(lecturer_scores) >= 2
            else None
        )
        elapsed_s = round(time.perf_counter() - t0, 2)
        row_summary = {
            "chunk_size_tokens": tok_size,
            "overlap_tokens": overlap_tok,
            "overlap_ratio": overlap_ratio,
            "chunk_size_chars": char_size,
            "overlap_chars": char_overlap,
            "total_chunks": len(all_chunks),
            "n_questions": len(sampled_items),
            "context_recall": _avg(recalls),
            "context_precision": _avg(precisions),
            "hit_rate_at_k": _avg(hit_rates),
            "mrr_at_k": _avg(mrrs),
            "noise_rate_at_k": _avg(noises),
            "mae": grading_stats["mae"] if grading_stats else None,
            "rmse": grading_stats["rmse"] if grading_stats else None,
            "qwk": grading_stats["qwk"] if grading_stats else None,
            "graded_samples": len(lecturer_scores),
            "elapsed_seconds": elapsed_s,
        }
        results_list.append(row_summary)
        print(
            f"  -> tok={tok_size} (chunks={len(all_chunks)}): "
            f"Context Recall={row_summary['context_recall']:.4f}, "
            f"Context Precision={row_summary['context_precision']:.4f}, "
            f"MRR@{top_k}={row_summary['mrr_at_k']:.4f}, "
            f"MAE={row_summary['mae']} ({elapsed_s}s)"
        )

    return {
        "course_id": course_id,
        "embedding_provider": provider,
        "chars_per_token": chars_per_token,
        "tokenizer_source": tok_source,
        "overlap_ratio": overlap_ratio,
        "top_k": top_k,
        "sample_size": len(sampled_items),
        "results": results_list,
    }


# ---------------------------------------------------------------------------
# 5.1.B — Đánh giá chất lượng chấm điểm tổng thể (AI vs Giảng viên)
# ---------------------------------------------------------------------------

def run_grading_evaluation(
    graded_records: list[dict[str, Any]],
    course_id: str = "CNPM",
    llm_model: Optional[str] = None,
    use_rag: bool = True,
    rag_top_k: int = 4,
    sleep_between_calls: float = 0.5,
) -> dict[str, Any]:
    """Chạy chấm điểm AI qua `evaluate_oral_answer` và đối chiếu với điểm Giảng viên (MAE, RMSE, Pearson r, QWK)."""
    if len(graded_records) < 2:
        raise ValueError("Cần ít nhất 2 câu đã có cột `lecturer_score` để chạy đánh giá AI vs Giảng viên.")

    lecturer_scores: list[float] = []
    ai_scores: list[float] = []
    details: list[dict[str, Any]] = []

    print(f"[GRADING] Đang chấm {len(graded_records)} câu trả lời (course={course_id}, model={llm_model or settings.default_llm_model})...")
    for idx, rec in enumerate(graded_records, start=1):
        req = EvaluationRequest(
            course_id=course_id,
            question=rec["question"],
            reference_answer=rec.get("reference_answer") or "",
            transcript=rec["student_answer"],
            rag_config=RagConfig(enabled=use_rag, search_mode="hybrid", top_k=rag_top_k, use_rerank=True),
            llm_model=llm_model,
        )
        res = evaluate_oral_answer(req)
        citations = [citation for criterion in res.criteria for citation in criterion.error_citations]
        lec = float(rec["lecturer_score"])
        ai = float(res.total_score)

        lecturer_scores.append(lec)
        ai_scores.append(ai)
        details.append(
            {
                "id": rec["id"],
                "chapter": rec.get("chapter", ""),
                "answer_tier": rec.get("answer_tier", ""),
                "lecturer_score": lec,
                "ai_score": ai,
                "abs_error": round(abs(ai - lec), 4),
                "signed_error": round(ai - lec, 4),
                "rag_refs_count": len(res.rag_references or []),
                "error_citations": len(citations),
                "verified_quotes": sum(bool(citation.ref_index and citation.evidence_quote) for citation in citations),
            }
        )
        print(f"  [{idx}/{len(graded_records)}] Câu #{rec['id']}: Giảng viên={lec:.1f} | AI={ai:.2f} | |err|={abs(ai - lec):.2f}")
        if sleep_between_calls > 0 and idx < len(graded_records):
            time.sleep(sleep_between_calls)

    summary = evaluate_grading_alignment(lecturer_scores, ai_scores)
    if (llm_model or settings.default_llm_model).lower() != "mock":
        citation_count = sum(item["error_citations"] for item in details)
        summary["verified_quote_rate"] = (
            sum(item["verified_quotes"] for item in details) / citation_count if citation_count else None
        )
    return {
        "course_id": course_id,
        "llm_model": llm_model or settings.default_llm_model,
        "use_rag": use_rag,
        "rag_top_k": rag_top_k,
        "summary": summary,
        "details": details,
    }
