"""Pipeline đồng bộ và lập chỉ mục tài liệu giáo trình vào ChromaDB."""

from __future__ import annotations

import hashlib
import os
import threading
import uuid
from typing import Any, Callable, Optional

from app.config import settings
from app.services.rag.bm25_index import (
    _empty_file_hashes,
    _get_course_stats,
    invalidate_bm25_cache,
)
from app.services.rag.chroma_client import (
    _batched_collection_delete,
    _batched_collection_upsert,
    _get_course_index_lock,
    _resolve_store_dep,
    get_chroma_collection,
    get_collection_name,
)
from app.services.rag.document_storage import get_document_storage
from app.services.rag.chunking import CHUNKING_VERSION, chunk_text
from app.services.rag.course_config import (
    activate_course_index,
    get_course_rag_config,
    resolve_course_chunking_strategy,
    set_course_rag_config,
)
from app.services.rag.embeddings import (
    IndexingCancelledError,
    embed_texts,
    get_active_embedding_name,
    normalize_course_id,
)
from app.services.rag.document_preview import (
    prune_unused_text_preview_caches,
    save_extracted_text_cache,
)
from app.services.rag.office_preview import prune_unused_office_preview_caches
from app.services.rag.ocr_layout_cache import save_ocr_page_layout, prune_unused_course_ocr_caches
from app.services.rag.extractors import extract_document_with_pages
from app.services.rag.index_manifest import active_generations, active_where, publish_generations


def _build_chunk_metadatas(
    file_chunks: list[dict[str, Any]],
    source: str,
    norm_course: str,
    content_hash: str,
    active_embedding_name: str,
    active_strategy: str,
) -> list[dict[str, Any]]:
    metadatas: list[dict[str, Any]] = []
    for chunk in file_chunks:
        meta: dict[str, Any] = {
            "source": source,
            "course_id": norm_course,
            "index": chunk["index"],
            "chunk_count": len(file_chunks),
            "content_hash": content_hash,
            "embedding_model": active_embedding_name,
            "chunking_strategy": active_strategy,
            "chunking_version": CHUNKING_VERSION,
            "section_title": chunk.get("section_title", ""),
            "noise_score": float(chunk.get("noise_score", 0.0)),
            "noise_type": str(chunk.get("noise_type", "clean")),
        }
        if chunk.get("page_start") is not None:
            meta["page_start"] = int(chunk["page_start"])
        if chunk.get("page_end") is not None:
            meta["page_end"] = int(chunk["page_end"])
        if chunk.get("start_offset") is not None:
            meta["start_offset"] = int(chunk["start_offset"])
        if chunk.get("end_offset") is not None:
            meta["end_offset"] = int(chunk["end_offset"])
        metadatas.append(meta)
    return metadatas


def _collect_existing_by_source(collection: Any, where: dict[str, Any]) -> dict[str, dict[str, Any]]:
    existing = collection.get(where=where, include=["metadatas"])

    existing_by_source: dict[str, dict[str, Any]] = {}
    for chunk_id, meta in zip(existing.get("ids", []), existing.get("metadatas", [])):
        meta = meta or {}
        source = meta.get("source")
        if source:
            item = existing_by_source.setdefault(
                source,
                {
                    "ids": [],
                    "content_hash": meta.get("content_hash"),
                    "embedding_model": meta.get("embedding_model"),
                    "chunking_strategy": meta.get("chunking_strategy") or "legacy",
                    "chunking_version": meta.get("chunking_version") or "v1",
                    "chunk_count": meta.get("chunk_count"),
                    "extraction_complete": meta.get("extraction_complete"),
                    "indexes": set(),
                    "consistent": True,
                },
            )
            item["ids"].append(chunk_id)
            item["indexes"].add(meta.get("index"))
            if any(
                item[key] != meta.get(key)
                for key in ("content_hash", "embedding_model", "chunking_strategy", "chunking_version", "chunk_count")
            ):
                item["consistent"] = False
    return existing_by_source


def index_documents(
    course_id: str = "default",
    force_reindex: bool = False,
    embedding_provider: Optional[str] = None,
    chunking_strategy: Optional[str] = None,
    progress_callback: Optional[Callable[[dict[str, Any]], None]] = None,
    cancel_event: Optional[threading.Event] = None,
) -> dict[str, Any]:
    """Đồng bộ tài liệu trong data/documents/{course_id}/ với ChromaDB (khóa theo học phần, cô lập lỗi từng file)."""

    def _report(**payload: Any) -> None:
        if progress_callback is not None:
            try:
                progress_callback(payload)
            except Exception:
                pass

    norm_course = normalize_course_id(course_id)
    with _get_course_index_lock(norm_course):
        if (isinstance(embedding_provider, str) and embedding_provider.strip()) or (
            isinstance(chunking_strategy, str) and chunking_strategy.strip()
        ):
            set_course_rag_config(
                norm_course,
                embedding_provider=embedding_provider,
                chunking_strategy=chunking_strategy,
            )
        config = get_course_rag_config(norm_course)
        effective_provider = config["embedding_provider"]
        effective_strategy = resolve_course_chunking_strategy(norm_course, chunking_strategy)
        storage = get_document_storage()
        get_coll = _resolve_store_dep("get_chroma_collection", get_chroma_collection)
        embed_fn = _resolve_store_dep("embed_texts", embed_texts)
        collection = get_coll(effective_provider)
        coll_name = get_collection_name(effective_provider)
        active_embedding_name = get_active_embedding_name(effective_provider)
        if force_reindex:
            invalidate_bm25_cache(norm_course, clear_empty_cache=True)

        all_docs = storage.list_documents(norm_course)
        total_files = len(all_docs)
        _report(
            phase="scanning",
            percent=3,
            total_files=total_files,
            processed_files=0,
            message=f"Đang kiểm tra {total_files} tài liệu trong kho học phần {norm_course}...",
        )

        generations = active_generations(norm_course, coll_name)
        existing_by_source = _collect_existing_by_source(collection, active_where(norm_course, coll_name))
        published = dict(generations)
        obsolete_ids: list[str] = []
        staged_ids: list[str] = []
        file_results: dict[str, str] = {}
        current_sources: set[str] = set()
        added_or_updated = 0
        removed = 0
        warnings: list[str] = []

        def discard_staged() -> None:
            try:
                _batched_collection_delete(collection, staged_ids)
            except Exception as exc:
                print(f"[AI-SERVICE] Chưa dọn được các đoạn chưa công bố của {norm_course}: {exc}", flush=True)

        active_hashes = set()
        hashes_complete = True

        def cache_layout(layout):
            try:
                save_ocr_page_layout(norm_course, content_hash, layout["page"], layout)
            except OSError as exc:
                warnings.append(f"{source}: OCR cache: {exc}")

        for file_idx, stored_doc in enumerate(all_docs):
            if cancel_event is not None and cancel_event.is_set():
                discard_staged()
                raise IndexingCancelledError("Tác vụ lập chỉ mục đã bị hủy.")
            source = stored_doc.relative_path
            current_sources.add(source)
            file_start_pct = 5 + int((file_idx / max(1, total_files)) * 88)
            file_span_pct = max(1, int(88 / max(1, total_files)))

            try:
                content_hash = storage.get_content_sha256(norm_course, source, doc=stored_doc)
                active_hashes.add(content_hash)
            except Exception as exc:
                hashes_complete = False
                warnings.append(f"Không đọc được file {source}: {exc}")
                file_results[source] = "stale" if source in existing_by_source else "failed"
                continue

            previous = existing_by_source.get(source)
            empty_key = (norm_course, coll_name, source)
            if not force_reindex and _empty_file_hashes.get(empty_key) == content_hash and not previous:
                file_results[source] = "empty"
                _report(
                    phase="scanning",
                    percent=min(94, file_start_pct + file_span_pct),
                    processed_files=file_idx + 1,
                    total_files=total_files,
                    current_file=source,
                    message=f"Bỏ qua file rỗng đã kiểm tra ({file_idx + 1}/{total_files}): {source}",
                )
                continue

            if (
                not force_reindex
                and previous
                and previous["content_hash"] == content_hash
                and previous.get("embedding_model") == active_embedding_name
                and previous.get("chunking_strategy") == effective_strategy
                and previous.get("chunking_version") == CHUNKING_VERSION
                and previous["consistent"]
                and previous["extraction_complete"] is not False
                and len(previous["indexes"]) == len(previous["ids"])
                and (previous["chunk_count"] is None or previous["chunk_count"] == len(previous["ids"]))
            ):
                file_results[source] = "unchanged"
                _report(
                    phase="scanning",
                    percent=min(94, file_start_pct + file_span_pct),
                    processed_files=file_idx + 1,
                    total_files=total_files,
                    current_file=source,
                    message=f"Giữ nguyên chỉ mục đã có ({file_idx + 1}/{total_files}): {source}",
                )
                continue

            _report(
                phase="extracting",
                percent=min(94, file_start_pct + max(1, file_span_pct // 10)),
                processed_files=file_idx,
                total_files=total_files,
                current_file=source,
                processed_chunks=0,
                total_chunks=0,
                message=f"Đang đọc & cắt đoạn tài liệu ({file_idx + 1}/{total_files}): {source}",
            )

            try:
                local_file_path = storage.ensure_local_file(norm_course, source, doc=stored_doc)
                extraction_warnings: list[str] = []
                raw_text, page_entries = extract_document_with_pages(
                    str(local_file_path), raise_on_error=True,
                    on_warning=extraction_warnings.append,
                    on_ocr_page_layout=cache_layout,
                )
                warnings.extend(f"{source}: {message}" for message in extraction_warnings)
                if extraction_warnings and previous and previous["extraction_complete"] is not False:
                    file_results[source] = "stale"
                    continue
                if raw_text and not extraction_warnings:
                    try:
                        save_extracted_text_cache(norm_course, content_hash, raw_text)
                    except OSError:
                        pass
                file_chunks = chunk_text(
                    raw_text,
                    source_name=source,
                    course_id=norm_course,
                    strategy=effective_strategy,
                    embedding_provider=effective_provider,
                    page_entries=page_entries or None,
                )
                old_ids = previous["ids"] if previous else []
                if file_chunks:
                    _empty_file_hashes.pop(empty_key, None)
                    texts = [chunk["text"] for chunk in file_chunks]
                    chunk_total = len(texts)

                    _report(
                        phase="embedding",
                        percent=min(94, file_start_pct + max(2, file_span_pct // 6)),
                        processed_files=file_idx,
                        total_files=total_files,
                        current_file=source,
                        processed_chunks=0,
                        total_chunks=chunk_total,
                        message=f"Đang tạo vector (0/{chunk_total} đoạn) — {source}",
                    )

                    def _on_embed_progress(done: int, total: int) -> None:
                        ratio = done / max(1, total)
                        embed_pct = file_start_pct + int(file_span_pct * (0.15 + 0.75 * ratio))
                        _report(
                            phase="embedding",
                            percent=min(94, embed_pct),
                            processed_files=file_idx,
                            total_files=total_files,
                            current_file=source,
                            processed_chunks=done,
                            total_chunks=total,
                            message=f"Đang tạo vector ({done}/{total} đoạn) — {source}",
                        )

                    embed_kwargs: dict[str, Any] = {
                        "task": "document",
                        "provider": effective_provider,
                    }
                    if progress_callback is not None:
                        embed_kwargs["progress_callback"] = _on_embed_progress
                    if cancel_event is not None:
                        embed_kwargs["cancel_event"] = cancel_event
                    embeddings = embed_fn(texts, **embed_kwargs)
                    if storage.get_content_sha256(norm_course, source) != content_hash:
                        raise RuntimeError("Tài liệu đã thay đổi trong lúc lập chỉ mục. Hãy đồng bộ lại.")

                    _report(
                        phase="storing",
                        percent=min(95, file_start_pct + int(file_span_pct * 0.95)),
                        processed_files=file_idx,
                        total_files=total_files,
                        current_file=source,
                        processed_chunks=chunk_total,
                        total_chunks=chunk_total,
                        message=f"Đang lưu {chunk_total} đoạn vào ChromaDB — {source}",
                    )

                    metadatas = _build_chunk_metadatas(
                        file_chunks,
                        source,
                        norm_course,
                        content_hash,
                        active_embedding_name,
                        effective_strategy,
                    )
                    generation = uuid.uuid4().hex
                    generation_key = f"{norm_course}::{generation}"
                    new_ids = [f"{chunk['id']}::{generation}" for chunk in file_chunks]
                    for metadata in metadatas:
                        metadata["course_id"] = generation_key
                        metadata["logical_course_id"] = norm_course
                        metadata["extraction_complete"] = not extraction_warnings
                    try:
                        _batched_collection_upsert(collection, new_ids, texts, metadatas, embeddings)
                    except Exception:
                        try:
                            _batched_collection_delete(collection, new_ids)
                        except Exception as cleanup_error:
                            warnings.append(f"Chưa dọn được bản chỉ mục chưa công bố của {source}: {cleanup_error}")
                        raise
                    published[source] = generation_key
                    staged_ids.extend(new_ids)
                    obsolete_ids.extend(old_ids)
                    added_or_updated += len(file_chunks)
                    file_results[source] = "indexed"
                else:
                    if old_ids:
                        published[source] = None
                        obsolete_ids.extend(old_ids)
                    _empty_file_hashes[empty_key] = content_hash
                    warnings.append(f"Tài liệu '{source}' không trích xuất được đoạn nội dung hợp lệ nào.")
                    file_results[source] = "empty"
            except IndexingCancelledError:
                discard_staged()
                raise
            except Exception as exc:
                # Giữ nguyên chỉ mục cũ (old_ids) nếu file gặp lỗi tạm thời khi đọc/embed để tránh mất dữ liệu đã lập chỉ mục
                warn_msg = (
                    f"Lỗi xử lý file '{source}' (giữ nguyên chỉ mục cũ nếu có để tiếp tục các file khác): {exc}"
                )
                warnings.append(warn_msg)
                file_results[source] = "stale" if previous else "failed"
                print(f"[AI-SERVICE] {warn_msg}", flush=True)

            _report(
                phase="storing",
                percent=min(95, file_start_pct + file_span_pct),
                processed_files=file_idx + 1,
                total_files=total_files,
                current_file=source,
                message=f"Hoàn tất tài liệu ({file_idx + 1}/{total_files}): {source}",
            )

        if hashes_complete:
            prune_unused_course_ocr_caches(norm_course, active_hashes)
            prune_unused_text_preview_caches(norm_course, active_hashes)
            prune_unused_office_preview_caches(norm_course, active_hashes)

        for source, item in existing_by_source.items():
            if source not in current_sources and item["ids"]:
                published[source] = None
                obsolete_ids.extend(item["ids"])

        if cancel_event is not None and cancel_event.is_set():
            discard_staged()
            raise IndexingCancelledError("Tác vụ lập chỉ mục đã bị hủy.")
        if effective_strategy != config["active_chunking_strategy"] and any(
            state in ("stale", "failed") for state in file_results.values()
        ):
            discard_staged()
            added_or_updated = 0
            published = generations
            obsolete_ids = []
            warnings.append("Chưa kích hoạt cấu hình chia đoạn mới vì có tài liệu đồng bộ lỗi.")
            for source in file_results:
                if file_results[source] == "indexed":
                    file_results[source] = "stale" if source in existing_by_source else "failed"
        if published != generations:
            publish_generations(norm_course, coll_name, published)
            invalidate_bm25_cache(norm_course)
        if not any(state in ("stale", "failed") for state in file_results.values()):
            activate_course_index(norm_course, effective_provider, effective_strategy)
        try:
            retained = set(published.values())
            versions = collection.get(where={"logical_course_id": norm_course}, include=["metadatas"])
            retired_ids = {
                chunk_id for chunk_id, metadata in zip(versions.get("ids", []), versions.get("metadatas", []))
                if metadata and metadata.get("logical_course_id") == norm_course and metadata.get("course_id") not in retained
            }
            ids_to_delete = list(retired_ids.union(obsolete_ids))
            _batched_collection_delete(collection, ids_to_delete)
            removed = len(ids_to_delete)
        except Exception as exc:
            warnings.append(f"Chưa dọn xong các đoạn đã ngừng sử dụng: {exc}")

        _report(
            phase="finalizing",
            percent=97,
            processed_files=total_files,
            total_files=total_files,
            message="Đang làm mới chỉ mục BM25 và kiểm đếm dữ liệu...",
        )
        invalidate_bm25_cache(norm_course)

        stats = _get_course_stats(collection, norm_course, coll_name)
        course_chunk_count = int(stats.get("count", 0))

        result = {
            "course_id": norm_course,
            "status": "partial" if warnings else ("ready" if course_chunk_count > 0 else "empty"),
            "total_files": len(all_docs),
            "added_or_updated_chunks": added_or_updated,
            "removed_chunks": removed,
            "total_chunks": course_chunk_count,
            "embedding_model": active_embedding_name,
            "chunking_strategy": effective_strategy,
            "warnings": warnings,
            "files": file_results,
        }
        _report(
            phase="completed",
            percent=100,
            processed_files=total_files,
            total_files=total_files,
            message=f"Hoàn tất đồng bộ ({course_chunk_count} đoạn từ {total_files} tài liệu).",
        )
        return result
