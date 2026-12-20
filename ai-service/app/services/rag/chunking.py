"""Module phân đoạn văn bản (Chunking) hỗ trợ đa chiến lược cho hệ thống RAG.

Nhiệm vụ:
- Nhận diện cấu trúc tài liệu tổng quát (`_detect_heading_level`, `_split_into_sections`, `_format_breadcrumb`):
    + Xây dựng ngăn xếp tiêu đề đa cấp (1..4) cho nhiều loại tài liệu (Markdown/Word Heading, Chương/Phần/Mục, đánh số phân cấp 2.1/2.1.1, số La Mã, tiêu đề ngắn).
    + Gắn ngữ cảnh phân cấp dạng `[Chương 2 > 2.1 Mô hình Thác nước]` vào đầu mỗi đoạn.
- Chuẩn hóa dòng PDF & bảo toàn bảng biểu (`_reflow_wrapped_lines`, `_split_sentences`, `_split_table_with_header`):
    + Nối từ bị gạch nối qua dòng và nối các dòng bị ngắt cứng trong PDF; không tách câu sau số thứ tự (`1.`, `2.`).
    + Giữ tách biệt khối bảng biểu và tự động lặp lại dòng tiêu đề cột khi bảng dài phải chia nhiều đoạn.
- Cung cấp 3 chiến lược chia đoạn qua hàm điều phối `chunk_text`:
    + `recursive` (mặc định): Heading-aware Recursive Chunking (750 ký tự, gối đầu 1-2 câu hoàn chỉnh qua `_sentence_overlap`).
    + `semantic`: Kết hợp Heading-aware với Cosine Similarity giữa embedding các câu liên tiếp để tách tại điểm chuyển chủ đề.
    + `legacy`: Giữ nguyên Boundary-Preserved Chunking (600 ký tự, overlap 100 ký tự) phục vụ đối chứng thực nghiệm.
"""

import math
import re
import sys
from typing import Any, Callable, Optional

from app.services.rag.embeddings import embed_texts as _embed_texts_impl
from app.services.rag.embeddings import normalize_course_id, normalize_embedding_provider
from app.services.rag.noise_filter import (
    apply_chunk_context_smoothing as _apply_chunk_context_smoothing,
    compute_noise_profile,
    is_allowed_uppercase_heading,
    is_low_value_rag_chunk,
    is_low_value_section_title as _is_low_value_section_title,
    is_plausible_heading_line,
)
from app.services.rag.text_structure import (
    _detect_heading_level,
    _format_breadcrumb,
    _is_heading_line,
    _merge_units_recursively,
    _recursive_split_piece,
    _reflow_wrapped_lines,
    _sentence_overlap,
    _split_into_sections,
    _split_sentences,
    _split_table_with_header,
    get_clean_overlap,
)

CHUNKING_STRATEGIES = ("recursive", "semantic", "legacy")
DEFAULT_CHUNKING_STRATEGY = "recursive"
CHUNKING_VERSION = "v5"

CHUNKING_STRATEGY_LABELS = {
    "recursive": "Heading-aware Recursive Chunking (750 chars, sentence overlap)",
    "semantic": "Semantic Chunking (Cosine Similarity topic-shift + Heading-aware)",
    "legacy": "Boundary-Preserved Chunking (Cách cũ: 600 chars, 100 overlap)",
}


def normalize_chunking_strategy(strategy: Optional[str]) -> str:
    s = (strategy or "").strip().lower()
    if s in CHUNKING_STRATEGIES:
        return s
    return DEFAULT_CHUNKING_STRATEGY


def get_chunking_strategy_label(strategy: Optional[str]) -> str:
    norm = normalize_chunking_strategy(strategy)
    return CHUNKING_STRATEGY_LABELS.get(norm, CHUNKING_STRATEGY_LABELS[DEFAULT_CHUNKING_STRATEGY])


def _cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def _resolve_embed_fn() -> Callable[..., list[list[float]]]:
    facade = sys.modules.get("app.services.rag_service")
    if facade is not None and hasattr(facade, "embed_texts"):
        return getattr(facade, "embed_texts")
    return _embed_texts_impl


def chunk_text_legacy(
    text: str,
    source_name: str,
    course_id: str = "default",
    chunk_size: int = 600,
    overlap: int = 100,
) -> list[dict[str, Any]]:
    """[Cách cũ] Boundary-Preserved Chunking: chunk_size=600 ký tự, overlap=100 ký tự."""
    if not text:
        return []

    norm_course = normalize_course_id(course_id)
    paragraphs = text.split("\n")
    chunks: list[dict[str, Any]] = []
    current_chunk = ""
    chunk_index = 1

    for p in paragraphs:
        p = re.sub(r"^#{1,4}\s+", "", p.strip())
        if not p:
            continue

        if len(current_chunk) + len(p) + 1 <= chunk_size:
            current_chunk = f"{current_chunk}\n{p}" if current_chunk else p
        else:
            if current_chunk:
                clean_entry = current_chunk.strip().lstrip(".,:;|-)]} ")
                if len(clean_entry) > 30 and not is_low_value_rag_chunk(clean_entry):
                    chunks.append(
                        {
                            "id": f"{norm_course}::{source_name}_chunk_{chunk_index}",
                            "text": clean_entry,
                            "source": source_name,
                            "course_id": norm_course,
                            "index": chunk_index,
                            "section_title": "",
                        }
                    )
                    chunk_index += 1

                tail_overlap = get_clean_overlap(current_chunk, max_chars=overlap)
                current_chunk = f"{tail_overlap}\n{p}" if tail_overlap else p
            else:
                sentences = re.split(r"(?<=[.?!])\s+", p)
                sub_chunk = ""
                for s in sentences:
                    if len(sub_chunk) + len(s) + 1 <= chunk_size:
                        sub_chunk = f"{sub_chunk} {s}".strip()
                    else:
                        if sub_chunk:
                            clean_s = sub_chunk.strip().lstrip(".,:;|-)]} ")
                            if len(clean_s) > 30 and not is_low_value_rag_chunk(clean_s):
                                chunks.append(
                                    {
                                        "id": f"{norm_course}::{source_name}_chunk_{chunk_index}",
                                        "text": clean_s,
                                        "source": source_name,
                                        "course_id": norm_course,
                                        "index": chunk_index,
                                        "section_title": "",
                                    }
                                )
                                chunk_index += 1
                        sub_chunk = s
                current_chunk = sub_chunk

    if current_chunk.strip():
        clean_entry = current_chunk.strip().lstrip(".,:;|-)]} ")
        if len(clean_entry) > 20 and not is_low_value_rag_chunk(clean_entry):
            chunks.append(
                {
                    "id": f"{norm_course}::{source_name}_chunk_{chunk_index}",
                    "text": clean_entry,
                    "source": source_name,
                    "course_id": norm_course,
                    "index": chunk_index,
                    "section_title": "",
                }
            )

    return chunks


def chunk_text_recursive(
    text: str,
    source_name: str,
    course_id: str = "default",
    chunk_size: int = 750,
    overlap: int = 140,
) -> list[dict[str, Any]]:
    """Heading-aware Recursive Chunking với breadcrumb đa cấp, nối dòng PDF và lặp header bảng."""
    if not text or not text.strip():
        return []

    norm_course = normalize_course_id(course_id)
    sections = _split_into_sections(text)
    chunks: list[dict[str, Any]] = []
    chunk_index = 1

    for section_title, section_body in sections:
        prefix = f"[{section_title}]\n" if section_title else ""
        effective_max = max(250, chunk_size - len(prefix))
        reflowed_body = _reflow_wrapped_lines(section_body)
        raw_pieces = _recursive_split_piece(reflowed_body, effective_max)

        prev_piece = ""
        for piece in raw_pieces:
            piece_clean = piece.strip()
            if not piece_clean:
                continue
            body_text = piece_clean
            if prev_piece and overlap > 0 and not piece_clean.startswith("|"):
                ov = _sentence_overlap(prev_piece, max_chars=overlap)
                if ov and not piece_clean.startswith(ov):
                    body_text = f"{ov}\n{piece_clean}"
            final_text = f"{prefix}{body_text}".strip()
            if (
                len(piece_clean) >= 50
                and not piece_clean.isdigit()
                and not is_low_value_rag_chunk(final_text, section_title)
            ):
                chunks.append(
                    {
                        "id": f"{norm_course}::{source_name}_chunk_{chunk_index}",
                        "text": final_text,
                        "source": source_name,
                        "course_id": norm_course,
                        "index": chunk_index,
                        "section_title": section_title,
                    }
                )
                chunk_index += 1
            prev_piece = piece_clean

    return chunks


def chunk_text_semantic(
    text: str,
    source_name: str,
    course_id: str = "default",
    min_chars: int = 420,
    max_chars: int = 1000,
    embedding_provider: Optional[str] = None,
) -> list[dict[str, Any]]:
    """Semantic Chunking kết hợp Heading-aware và Cosine Similarity phát hiện chuyển chủ đề."""
    if not text or not text.strip():
        return []

    norm_course = normalize_course_id(course_id)
    sections = _split_into_sections(text)
    chunks: list[dict[str, Any]] = []
    chunk_index = 1
    embed_fn = _resolve_embed_fn()

    for section_title, section_body in sections:
        prefix = f"[{section_title}]\n" if section_title else ""
        effective_max = max(350, max_chars - len(prefix))
        reflowed_body = _reflow_wrapped_lines(section_body)

        if len(reflowed_body) <= effective_max:
            final_text = f"{prefix}{reflowed_body}".strip()
            if (
                len(reflowed_body) >= 50
                and not reflowed_body.isdigit()
                and not is_low_value_rag_chunk(final_text, section_title)
            ):
                chunks.append(
                    {
                        "id": f"{norm_course}::{source_name}_chunk_{chunk_index}",
                        "text": final_text,
                        "source": source_name,
                        "course_id": norm_course,
                        "index": chunk_index,
                        "section_title": section_title,
                    }
                )
                chunk_index += 1
            continue

        sentences: list[str] = []
        for para in reflowed_body.split("\n\n"):
            para_s = para.strip()
            if para_s:
                sentences.extend(_split_sentences(para_s))

        if len(sentences) <= 2:
            sub_pieces = _recursive_split_piece(reflowed_body, effective_max)
        else:
            try:
                units = (
                    [
                        " ".join(sentences[i : i + 2]).strip()
                        for i in range(0, len(sentences), 2)
                    ]
                    if len(sentences) > 36
                    else sentences
                )
                sent_embeddings = embed_fn(
                    units, task="document", provider=embedding_provider
                )
                sims = [
                    _cosine_similarity(sent_embeddings[i], sent_embeddings[i + 1])
                    for i in range(len(units) - 1)
                ]
                if sims:
                    sorted_sims = sorted(sims)
                    p25_idx = max(0, int(len(sorted_sims) * 0.25) - 1)
                    p25_val = sorted_sims[p25_idx]
                    mean_sim = sum(sims) / len(sims)
                    variance = sum((s - mean_sim) ** 2 for s in sims) / len(sims)
                    std_sim = math.sqrt(variance)
                    # Ngưỡng thích nghi theo phân bố embedding thực tế (hỗ trợ cả E5 có baseline 0.75-0.90 lẫn MiniLM)
                    adaptive_thr = mean_sim - max(0.03, 0.8 * std_sim)
                    threshold = min(0.95, p25_val, adaptive_thr)
                else:
                    threshold = 0.55

                groups: list[str] = []
                buf_sents: list[str] = [units[0]]
                buf_len = len(units[0])

                for idx in range(len(sims)):
                    next_sent = units[idx + 1]
                    sim = sims[idx]
                    should_split = (
                        (sim <= threshold and buf_len >= min_chars)
                        or (buf_len + len(next_sent) + 1 > effective_max)
                    )
                    if should_split and buf_sents:
                        groups.append(" ".join(buf_sents).strip())
                        buf_sents = [next_sent]
                        buf_len = len(next_sent)
                    else:
                        buf_sents.append(next_sent)
                        buf_len += len(next_sent) + 1

                if buf_sents:
                    tail_group = " ".join(buf_sents).strip()
                    if groups and len(tail_group) < min_chars and len(groups[-1]) + len(tail_group) + 1 <= effective_max:
                        groups[-1] = f"{groups[-1]} {tail_group}".strip()
                    else:
                        groups.append(tail_group)

                sub_pieces = []
                for g in groups:
                    if len(g) > effective_max:
                        sub_pieces.extend(_recursive_split_piece(g, effective_max))
                    elif g:
                        sub_pieces.append(g)
            except Exception as exc:
                print(f"[AI-SERVICE] Semantic chunking fallback sang recursive: {exc}", flush=True)
                sub_pieces = _recursive_split_piece(reflowed_body, effective_max)

        for piece in sub_pieces:
            piece_s = piece.strip()
            if len(piece_s) < 50 or piece_s.isdigit():
                continue
            final_text = f"{prefix}{piece_s}".strip()
            if is_low_value_rag_chunk(final_text, section_title):
                continue
            chunks.append(
                {
                    "id": f"{norm_course}::{source_name}_chunk_{chunk_index}",
                    "text": final_text,
                    "source": source_name,
                    "course_id": norm_course,
                    "index": chunk_index,
                    "section_title": section_title,
                }
            )
            chunk_index += 1

    return chunks


def get_chunk_sizing_for_provider(embedding_provider: Optional[str] = None) -> tuple[int, int, int, int]:
    """Trả về kích thước chunk tối ưu theo giới hạn token của từng embedding model.

    Trả về `(rec_chunk_size, rec_overlap, sem_min_chars, sem_max_chars)`.
    Riêng `local` (MiniLM-L12-v2) bị cắt cụt ở 128 token (~420-450 ký tự) nên cần đoạn ngắn hơn.
    """
    prov = normalize_embedding_provider(embedding_provider)
    if prov == "local":
        return (420, 75, 220, 440)
    return (750, 140, 420, 1000)


def _strip_section_header(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("["):
        nl = cleaned.find("]\n")
        if nl != -1:
            return cleaned[nl + 2 :].strip()
    return cleaned


def _normalize_for_page_match(text: str) -> str:
    """Chuẩn hóa đồng nhất nội dung trang gốc và nội dung chunk (nối gạch nối, bỏ số trang đứng riêng, gộp dấu câu)."""
    if not text:
        return ""
    s = text.replace("\r\n", "\n").replace("\r", "\n")
    s = re.sub(r"([A-Za-zÀ-ỹ])-\s*\n\s*([a-zà-ỹ])", r"\1\2", s)
    lines = [ln.strip() for ln in s.split("\n") if ln.strip() and not re.fullmatch(r"\d{1,4}", ln.strip())]
    joined = " ".join(lines).lower()
    joined = re.sub(r"[^\wÀ-ỹ]+", " ", joined)
    return re.sub(r"\s+", " ", joined).strip()


def _build_page_probes(norm_body: str) -> tuple[list[str], list[str]]:
    """Tạo danh sách chuỗi neo ở đầu/giữa và cuối chunk (tối thiểu 18 ký tự) để dò số trang bền vững."""
    n = len(norm_body)
    if n < 18:
        return ([norm_body] if n >= 10 else []), ([norm_body] if n >= 10 else [])

    head_probes: list[str] = []
    for start, length in ((0, 44), (0, 28), (min(24, max(0, n - 28)), 30), (n // 2, 28)):
        seg = norm_body[start : start + length].strip()
        if len(seg) >= 18 and seg not in head_probes:
            head_probes.append(seg)

    tail_probes: list[str] = []
    for length in (40, 26):
        seg = norm_body[-length:].strip()
        if len(seg) >= 18 and seg not in tail_probes:
            tail_probes.append(seg)

    return head_probes, tail_probes


def _attach_page_numbers(
    chunks: list[dict[str, Any]],
    page_entries: Optional[list[tuple[int, str]]],
) -> list[dict[str, Any]]:
    """Ánh xạ số trang/slide bắt đầu và kết thúc cho từng chunk theo thứ tự tăng dần của tài liệu."""
    if not chunks or not page_entries:
        return chunks

    normalized_pages = [
        (page_num, _normalize_for_page_match(page_text))
        for page_num, page_text in page_entries
        if page_text and page_text.strip()
    ]
    normalized_pages = [(p, t) for p, t in normalized_pages if t]
    if not normalized_pages:
        return chunks

    cursor = 0
    total_pages = len(normalized_pages)

    def _find_in_range(probes: list[str], start_i: int, end_i: int) -> Optional[int]:
        for probe in probes:
            for idx in range(start_i, end_i):
                if probe in normalized_pages[idx][1]:
                    return idx
        return None

    for chunk in chunks:
        body = _normalize_for_page_match(_strip_section_header(str(chunk.get("text", ""))))
        if len(body) < 12:
            continue

        head_probes, tail_probes = _build_page_probes(body)
        if not head_probes:
            continue

        near_forward_end = min(total_pages, cursor + 30)
        matched_idx = _find_in_range(head_probes, cursor, near_forward_end)
        if matched_idx is None and near_forward_end < total_pages:
            matched_idx = _find_in_range(head_probes, near_forward_end, total_pages)

        if matched_idx is not None:
            cursor = matched_idx
        else:
            # Chỉ dò ngược tối đa 5 trang gần nhất (xử lý overlap cuối trang) để không kéo giật lùi cursor về đầu sách
            near_back_start = max(0, cursor - 5)
            matched_idx = _find_in_range(head_probes, near_back_start, cursor)
            if matched_idx is None and near_back_start > 0:
                matched_idx = _find_in_range(head_probes[:1], 0, near_back_start)

        if matched_idx is not None:
            start_page = normalized_pages[matched_idx][0]
            end_page = start_page
            tail_end_limit = min(total_pages, matched_idx + 5)
            for tail_probe in tail_probes:
                for idx in range(tail_end_limit - 1, matched_idx - 1, -1):
                    if tail_probe in normalized_pages[idx][1]:
                        end_page = max(start_page, normalized_pages[idx][0])
                        break
                if end_page > start_page:
                    break
            chunk["page_start"] = start_page
            chunk["page_end"] = end_page

    return chunks


def _attach_char_offsets(
    chunks: list[dict[str, Any]],
    raw_text: str,
) -> list[dict[str, Any]]:
    """Gắn vị trí ký tự (start_offset, end_offset) tương đối trên raw_text cho từng chunk theo thứ tự tăng dần."""
    if not chunks or not raw_text:
        return chunks

    text_len = len(raw_text)
    cursor = 0

    def _find_slice(probe: str, start_from: int, end_at: int) -> Optional[tuple[int, int]]:
        if not probe:
            return None
        pos = raw_text.find(probe, start_from, end_at)
        if pos != -1:
            return pos, pos + len(probe)
        words = [w for w in probe.split() if w]
        if len(words) < 4:
            return None
        pattern = r"\s+".join(re.escape(w) for w in words[:10])
        m = re.search(pattern, raw_text[start_from:end_at])
        if m:
            return start_from + m.start(), start_from + m.end()
        return None

    for chunk in chunks:
        body = _strip_section_header(str(chunk.get("text", "")))
        if len(body) < 16:
            continue

        # Lấy đoạn đầu thực sự (tránh dòng tiêu đề/ngắt dòng ngắn)
        first_line = next((ln.strip() for ln in body.split("\n") if len(ln.strip()) >= 16), body)
        head_probes = [first_line[:48].strip(), first_line[:28].strip()]
        search_start = max(0, cursor - 260)
        near_end = min(text_len, search_start + 12000)

        hit: Optional[tuple[int, int]] = None
        for probe in head_probes:
            if len(probe) < 12:
                continue
            hit = _find_slice(probe, search_start, near_end)
            if hit is None and near_end < text_len:
                hit = _find_slice(probe, near_end, text_len)
            if hit is None and search_start > 0:
                hit = _find_slice(probe, 0, search_start)
            if hit is not None:
                break

        if hit is None:
            continue

        start_offset = hit[0]
        end_offset = min(text_len, max(hit[1], start_offset + len(body)))
        tail_words = body.split()
        if len(tail_words) >= 6:
            tail_probe = " ".join(tail_words[-6:])
            tail_limit = min(text_len, start_offset + len(body) + 320)
            tail_hit = _find_slice(tail_probe, start_offset, tail_limit)
            if tail_hit is not None and tail_hit[1] > start_offset:
                end_offset = tail_hit[1]

        chunk["start_offset"] = int(start_offset)
        chunk["end_offset"] = int(end_offset)
        if start_offset >= cursor - 260:
            cursor = max(cursor, start_offset)

    return chunks


def chunk_text(
    text: str,
    source_name: str,
    course_id: str = "default",
    chunk_size: Optional[int] = None,
    overlap: Optional[int] = None,
    strategy: Optional[str] = None,
    embedding_provider: Optional[str] = None,
    page_entries: Optional[list[tuple[int, str]]] = None,
) -> list[dict[str, Any]]:
    """Điều phối chia văn bản theo chiến lược được chọn và tự động khớp kích thước theo embedding model."""
    norm_strategy = normalize_chunking_strategy(strategy)
    rec_size, rec_overlap, sem_min, sem_max = get_chunk_sizing_for_provider(embedding_provider)

    if norm_strategy == "legacy":
        raw_chunks = chunk_text_legacy(
            text=text,
            source_name=source_name,
            course_id=course_id,
            chunk_size=chunk_size if chunk_size is not None else min(rec_size, 600),
            overlap=overlap if overlap is not None else min(rec_overlap, 100),
        )
    elif norm_strategy == "semantic":
        raw_chunks = chunk_text_semantic(
            text=text,
            source_name=source_name,
            course_id=course_id,
            min_chars=sem_min,
            max_chars=chunk_size if chunk_size is not None else sem_max,
            embedding_provider=embedding_provider,
        )
    else:
        raw_chunks = chunk_text_recursive(
            text=text,
            source_name=source_name,
            course_id=course_id,
            chunk_size=chunk_size if chunk_size is not None else rec_size,
            overlap=overlap if overlap is not None else rec_overlap,
        )
    raw_chunks = _attach_page_numbers(raw_chunks, page_entries)
    raw_chunks = _attach_char_offsets(raw_chunks, text)
    return _apply_chunk_context_smoothing(raw_chunks)
