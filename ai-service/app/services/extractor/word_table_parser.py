"""Bộ tách bảng Rubric và bảng câu hỏi từ tài liệu Word (.docx)."""

from __future__ import annotations

import re
from typing import Callable, Optional

from app.services.extractor.common import (
    _extract_score,
    _make_criterion,
    _strip_score,
    _to_float,
)


def parse_table_block(
    rows: list[list[str]],
    current: Optional[dict],
    current_topic: str,
    new_item_fn: Callable[..., dict],
    start_fn: Callable[[dict], None],
) -> None:
    """Xử lý 1 block bảng Word: bảng Rubric, bảng Câu hỏi, hoặc bảng nội dung bổ sung."""
    if not rows:
        return

    hdr = [c.lower().strip() for c in rows[0]]
    header = " ".join(hdr)

    def _has_any(text: str, keys: tuple[str, ...]) -> bool:
        return any(k in text for k in keys)

    has_explicit_q_col = any(
        _has_any(h, ("câu hỏi", "đề bài", "question")) for h in hdr
    )
    has_content_col = any(
        ("nội dung" in h and "tiêu chí" not in h) for h in hdr
    )
    has_answer_col = any(
        _has_any(h, ("đáp án", "trả lời", "gợi ý", "answer", "lời giải")) for h in hdr
    )
    has_rubric_kw = any(
        _has_any(h, ("tiêu chí", "rubric", "thang điểm", "biểu điểm", "barem", "điểm"))
        for h in hdr
    )

    is_question_table = (
        has_explicit_q_col
        or (has_content_col and (has_answer_col or not has_rubric_kw or len(hdr) >= 4))
    )
    is_rubric_table = (not is_question_table) and (
        (current is not None and current["mode"] == "rubric")
        or (current is not None and has_rubric_kw)
    )

    if is_rubric_table and current is not None:
        current["mode"] = "rubric"
        has_hdr = _has_any(header, ("tiêu chí", "điểm", "stt", "mô tả", "nội dung"))
        col_stt = next((i for i, h in enumerate(hdr) if h in ("stt", "tt") or "stt" in h), -1) if has_hdr else -1
        col_score = (
            next(
                (i for i, h in enumerate(hdr) if _has_any(h, ("điểm", "thang điểm", "score", "max")) and "tiêu chí" not in h),
                -1,
            )
            if has_hdr
            else -1
        )

        for r_idx, row in enumerate(rows):
            joined = " ".join(row).lower()
            numeric_cells = [
                (i, c)
                for i, c in enumerate(row)
                if i != col_stt
                and re.fullmatch(r"\d{1,2}(?:[.,]\d{1,2})?\s*(?:đ|điểm|%)?", c.strip(), re.I)
            ]
            if r_idx == 0 and has_hdr and not numeric_cells:
                continue

            score = None
            if 0 <= col_score < len(row):
                score = _extract_score(row[col_score])
                if score is None and re.fullmatch(r"\d{1,2}(?:[.,]\d{1,2})?", row[col_score].strip()):
                    val = _to_float(row[col_score].strip())
                    if 0 < val <= 10:
                        score = val
            if score is None:
                for _, c in numeric_cells:
                    if "%" in c:
                        val = _extract_score(c)
                    else:
                        val = _to_float(re.sub(r"[^\d.,]", "", c))
                    if val is not None and 0 < val <= 10:
                        score = val
            if score is None:
                non_stt_text = " ".join(c for i, c in enumerate(row) if i != col_stt)
                score = _extract_score(non_stt_text)

            numeric_idx = {i for i, _ in numeric_cells}
            texts = [
                c
                for i, c in enumerate(row)
                if c
                and i != col_stt
                and i != col_score
                and i not in numeric_idx
                and not re.fullmatch(r"\d{1,2}\.?", c.strip())
            ]
            if not texts:
                continue
            name = _strip_score(texts[0])
            desc = _strip_score(" ".join(texts[1:])) or name
            if name:
                current["criteria"].append({"name": name[:120], "description": desc, "max_score": score})
        return

    if is_question_table:
        def col(*keys: str, exclude: tuple[str, ...] = ()) -> int:
            for i, h in enumerate(hdr):
                if any(ex in h for ex in exclude):
                    continue
                if any(k in h for k in keys):
                    return i
            return -1

        c_content = col("câu hỏi", "đề bài", "question")
        if c_content < 0:
            c_content = col("nội dung", exclude=("tiêu chí",))
        c_answer = col("đáp án", "trả lời", "gợi ý", "answer", "lời giải")
        c_rubric = col("tiêu chí", "rubric", "thang điểm", "biểu điểm", "barem")
        c_code = col("mã câu", "code", "mã", "stt")
        c_topic = col("chủ đề", "chương", "topic")
        c_parent = col("câu hỏi cha", "mã cha", "parent")

        for row in rows[1:]:
            def cell(i: int) -> str:
                return row[i].strip() if 0 <= i < len(row) else ""

            content = cell(c_content)
            if not content:
                continue
            code_raw = cell(c_code)
            code = f"Q{code_raw}" if code_raw.isdigit() else (code_raw or None)
            topic = cell(c_topic) or current_topic
            parent_raw = cell(c_parent) or None
            parent_code = f"Q{parent_raw}" if (parent_raw and parent_raw.isdigit()) else parent_raw
            item = new_item_fn(code, topic, content, parent_code, bool(parent_code))
            if cell(c_answer):
                item["answer_lines"].append(cell(c_answer))
            if cell(c_rubric):
                rubric_parts = re.split(
                    r"[;\n]|(?<=\d[đ\)])\s*,|(?<=điểm\))\s*,|(?<=điểm)\s*,",
                    cell(c_rubric),
                    flags=re.IGNORECASE,
                )
                for part in rubric_parts:
                    crit = _make_criterion(part, _extract_score(part))
                    if crit:
                        item["criteria"].append(crit)
            start_fn(item)
        return

    for row in rows:
        text = " | ".join(c for c in row if c)
        if current is None:
            continue
        if current["mode"] == "answer":
            current["answer_lines"].append(text)
        elif current["mode"] == "content":
            current["content_lines"].append(text)
