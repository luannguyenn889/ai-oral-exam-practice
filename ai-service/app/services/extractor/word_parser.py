"""Module bóc tách cấu trúc theo vùng (State Machine) cho đề thi Word (.docx) và Text (.txt)."""

from __future__ import annotations

import re
from typing import Optional

from app.services.extractor.common import (
    _BULLET_RE,
    _ENUM_PREFIX_RE,
    _SCORE_RE,
    _SUB_NUMBERED_RE,
    _extract_score,
    _make_criterion,
    _reconcile_parent_child_criteria,
    _strip_score,
)
from app.services.extractor.word_blocks import (
    _blocks_to_text,
    _detect_word_list_info,
    _read_document_blocks,
)
from app.services.extractor.word_table_parser import parse_table_block

_TOPIC_RE = re.compile(
    r"^(?:phần|chương|chủ đề|học phần|part|chapter|unit)\s*(?:[\dIVXLivxl]+|[A-Z])\s*[:\.\-–)]?\s*",
    re.IGNORECASE,
)
_SECTION_RE = re.compile(r"^(?:[A-D]|[IVX]{1,4})[\.\)]\s+\S")

_QUESTION_PREFIX_RE = re.compile(
    r"^(?:câu(?:\s*hỏi)?|bài|question|q)\s*(\d+(?:\.\d+)*)\s*(\([^)]*\))?\s*[:\.\)\-–]?\s*(.*)$",
    re.IGNORECASE,
)
_NUMBERED_RE = re.compile(r"^(\d{1,3})\s*[\.\)]\s+(.+)$")

_ANSWER_HEADER_RE = re.compile(
    r"^(?:đáp\s*án(?:\s*(?:tham\s*chiếu|mẫu|gợi\s*ý|đề\s*xuất))?|trả\s*lời|lời\s*giải|"
    r"gợi\s*ý(?:\s*(?:trả\s*lời|đáp\s*án))?|hướng\s*dẫn\s*(?:giải|trả\s*lời)|"
    r"reference\s*answer|sample\s*answer|answer|key\s*points?|ý\s*chính(?:\s*cần\s*đạt)?)"
    r"\s*(?:\([^)]*\))?\s*[:\.\-–]?\s*(.*)$",
    re.IGNORECASE,
)
_RUBRIC_HEADER_RE = re.compile(
    r"^(?:tiêu\s*chí(?:\s*(?:chấm(?:\s*điểm)?|đánh\s*giá))?|rubric|thang\s*điểm|biểu\s*điểm|"
    r"barem[e]?|hướng\s*dẫn\s*chấm(?:\s*điểm)?|cách\s*chấm(?:\s*điểm)?|grading\s*criteria|criteria)"
    r"\s*(?:\([^)]*\))?\s*[:\.\-–]?\s*(.*)$",
    re.IGNORECASE,
)

_QUESTION_CUE_START_RE = re.compile(
    r"^(?:hãy|trình\s*bày|nêu|phân\s*biệt|so\s*sánh|giải\s*thích|phân\s*tích|mô\s*tả|cho\s*biết|"
    r"vì\s*sao|tại\s*sao|thế\s*nào|liệt\s*kê|định\s*nghĩa|xây\s*dựng|thiết\s*kế|viết|vẽ|đánh\s*giá|"
    r"chứng\s*minh|làm\s*thế\s*nào|khi\s*nào|bằng\s*cách\s*nào|kể\s*tên|lấy\s*ví\s*dụ|cho\s*ví\s*dụ|"
    r"explain|describe|compare|contrast|analyze|analyse|discuss|define|list|name|state|"
    r"summarize|summarise|justify|evaluate|prove|how|why|what|when|which)\b",
    re.IGNORECASE,
)
_QUESTION_CUE_ANY_RE = re.compile(
    r"\?|\bhãy\s|\blà\s*gì\b|\bnhư\s*thế\s*nào\b|\bvì\s*sao\b|\btại\s*sao\b|"
    r"\bwhat\s+is\b|\bhow\s+does\b|\bwhy\s+does\b",
    re.IGNORECASE,
)

_GLOBAL_KEY_HEADER_RE = re.compile(
    r"^(?:đáp\s*án(?:\s*(?:đề\s*thi|và\s*(?:thang\s*điểm|biểu\s*điểm|hướng\s*dẫn\s*chấm)))?|"
    r"hướng\s*dẫn\s*chấm(?:\s*(?:và\s*thang\s*điểm|đề\s*thi))?|"
    r"thang\s*điểm\s*(?:và|&)\s*đáp\s*án|"
    r"answer\s*key|grading\s*guide|marking\s*scheme)\s*[:\.\-–]?$",
    re.IGNORECASE,
)

_IGNORE_LINE_PATTERNS = [
    r"^nội dung ôn tập",
    r"^đề cương(?: ôn tập)?",
    r"^ngân hàng câu hỏi",
    r"^bộ câu hỏi",
    r"^danh sách câu hỏi",
    r"^--+\s*hết\s*--+",
    r"^hết$",
    r"^giáo viên|^giảng viên(?: phụ trách)?\s*:",
    r"^năm học",
    r"^trường đại học|^khoa\s",
    r"^thời gian(?: làm bài)?\s*:",
]


def _is_topic_line(text: str) -> bool:
    if _TOPIC_RE.match(text) and not text.rstrip().endswith("?"):
        return True
    if (
        _QUESTION_PREFIX_RE.match(text)
        or _NUMBERED_RE.match(text)
        or _BULLET_RE.match(text)
        or _ANSWER_HEADER_RE.match(text)
        or _RUBRIC_HEADER_RE.match(text)
        or _looks_like_question(text)
    ):
        return False
    letters = [c for c in text if c.isalpha()]
    return bool(
        len(letters) >= 3
        and len(text) <= 90
        and text.isupper()
        and not text.rstrip().endswith(("?", "."))
        and not _SCORE_RE.search(text)
    )


def _looks_like_question(text: str) -> bool:
    body = _ENUM_PREFIX_RE.sub("", text, count=1)
    return bool(_QUESTION_CUE_START_RE.match(body) or _QUESTION_CUE_ANY_RE.search(body))


def _new_item(
    code: Optional[str],
    topic: str,
    content: str,
    parent: Optional[str] = None,
    is_followup: bool = False,
) -> dict:
    return {
        "code": code,
        "topic": topic,
        "content_lines": [content] if content else [],
        "answer_lines": [],
        "criteria": [],
        "parent_code": parent,
        "is_followup": is_followup,
        "mode": "content",
    }


def _append_criterion_line(
    current: dict,
    text: str,
    is_list: bool = False,
    list_kind: Optional[str] = None,
    list_level: int = 0,
) -> None:
    score = _extract_score(text)
    text_s = text.strip()
    is_sub_num = bool(_SUB_NUMBERED_RE.match(text_s))
    is_explicit_bullet = bool(_BULLET_RE.match(text_s))
    is_explicit_major = bool(_NUMBERED_RE.match(text_s)) and not is_sub_num

    is_major_num = is_explicit_major or (
        is_list and list_kind == "ordered" and list_level == 0 and not is_explicit_bullet and not is_sub_num
    )
    is_child_item = (
        is_sub_num
        or is_explicit_bullet
        or (is_list and (list_kind == "bullet" or list_level >= 1))
    )

    if is_major_num:
        m = _NUMBERED_RE.match(text_s)
        body = m.group(2).strip() if m else text_s
        crit = _make_criterion(body, score)
        if crit:
            crit["is_parent"] = True
            crit["children"] = []
            current["criteria"].append(crit)
        return

    if is_child_item and current["criteria"]:
        last_parent = next((c for c in reversed(current["criteria"]) if c.get("is_parent")), None)
        crit = _make_criterion(text_s, score)
        if crit:
            if last_parent:
                crit["name"] = f"[{last_parent['name']}] {crit['name']}"
                crit["is_child"] = True
                last_parent["children"].append(crit)
            else:
                current["criteria"].append(crit)
        return

    if score is None and current["criteria"] and not is_child_item and not is_major_num:
        target = current["criteria"][-1]
        if target.get("children"):
            target = target["children"][-1]
        target["description"] = (target["description"] + " " + text_s).strip()
        return

    crit = _make_criterion(text_s, score)
    if crit:
        current["criteria"].append(crit)


def _structure_parse(blocks: list[dict]) -> list[dict]:
    """Máy trạng thái phân vùng: chia tài liệu thành các câu hỏi với 3 vùng content/answer/rubric."""
    lines = [b for b in blocks if b["type"] == "line"]
    uses_prefix = sum(1 for b in lines if _QUESTION_PREFIX_RE.match(b["text"])) >= 2

    items: list[dict] = []
    current: Optional[dict] = None
    attached_existing = False
    in_key_section = False
    key_default_mode = "answer"
    current_topic = "Kiến thức chuyên ngành"

    def flush_current() -> None:
        nonlocal current, attached_existing
        if current is not None and not attached_existing:
            items.append(current)
        current = None
        attached_existing = False

    def start(item: dict) -> None:
        nonlocal current, attached_existing
        flush_current()
        current = item
        attached_existing = False

    def attach_existing(target: dict, mode: str) -> None:
        nonlocal current, attached_existing
        flush_current()
        current = target
        current["mode"] = mode
        attached_existing = True

    def find_next_line_text(start_idx: int) -> Optional[str]:
        for nxt in blocks[start_idx + 1 :]:
            if nxt["type"] != "line":
                return None
            t = nxt["text"]
            if any(re.search(p, t.lower()) for p in _IGNORE_LINE_PATTERNS):
                continue
            return t
        return None

    for block_idx, block in enumerate(blocks):
        if block["type"] == "table":
            parse_table_block(block["rows"], current, current_topic, _new_item, start)
            continue

        text = block["text"]
        lower = text.lower()
        if any(re.search(p, lower) for p in _IGNORE_LINE_PATTERNS):
            continue

        if _GLOBAL_KEY_HEADER_RE.match(text):
            all_items = items + ([current] if (current is not None and not attached_existing) else [])
            next_text = find_next_line_text(block_idx)
            if len(all_items) >= 2 and next_text:
                q_next = _QUESTION_PREFIX_RE.match(next_text)
                if q_next:
                    target_code = f"Q{q_next.group(1)}".upper()
                    cur_code = ((current.get("code") or "") if current else "").upper()
                    known_codes = {(it.get("code") or "").upper() for it in all_items if it.get("code")}
                    if target_code in known_codes and target_code != cur_code:
                        flush_current()
                        in_key_section = True
                        key_default_mode = (
                            "rubric"
                            if ("thang điểm" in lower or "hướng dẫn chấm" in lower) and "đáp án" not in lower
                            else "answer"
                        )
                        continue

        if _is_topic_line(text) or _SECTION_RE.match(text) and len(text) < 60 and not _looks_like_question(text):
            if _SECTION_RE.match(text) and not _TOPIC_RE.match(text) and not text.isupper():
                flush_current()
                continue
            flush_current()
            current_topic = text
            continue

        q_match = _QUESTION_PREFIX_RE.match(text)
        if q_match:
            num = q_match.group(1)
            note = (q_match.group(2) or "").lower()
            body = q_match.group(3).strip()
            q_code = f"Q{num}"
            if in_key_section:
                existing = next(
                    (it for it in reversed(items) if (it.get("code") or "").upper() == q_code.upper()),
                    None,
                )
                if existing is not None:
                    attach_existing(existing, key_default_mode)
                    if body:
                        if key_default_mode == "rubric" and _extract_score(body) is not None:
                            _append_criterion_line(current, body)
                        else:
                            current["answer_lines"].append(body)
                    continue
            is_sub = "." in num or "phụ" in note or "hỏi tiếp" in note
            parent = f"Q{num.split('.')[0]}" if "." in num else (
                items[-1]["code"] if is_sub and items else None
            )
            start(_new_item(q_code, current_topic, body, parent, is_sub))
            continue

        r_match = _RUBRIC_HEADER_RE.match(text) if "?" not in text else None
        if r_match and current is not None:
            rest = r_match.group(1).strip()
            prefix_part = text[: len(text) - len(rest)] if rest else text
            rest_score = _extract_score(rest) if rest else None
            rest_stripped = _strip_score(rest) if rest else ""
            if not rest or (not rest_stripped and rest_score is not None):
                current["mode"] = "rubric"
                continue
            has_sep = bool(re.search(r"[:\.\-–\)]", prefix_part))
            if has_sep or rest_score is not None:
                current["mode"] = "rubric"
                if rest_score is not None:
                    _append_criterion_line(current, rest if has_sep else text)
                continue

        a_match = _ANSWER_HEADER_RE.match(text) if "?" not in text else None
        if a_match and current is not None:
            rest = a_match.group(1).strip()
            prefix_part = text[: len(text) - len(rest)] if rest else text
            if not rest or re.search(r"[:\.\-–\)]", prefix_part):
                current["mode"] = "answer"
                if rest:
                    current["answer_lines"].append(rest)
                continue

        is_bullet = bool(_BULLET_RE.match(text))
        is_word_list = bool(block.get("is_list"))
        is_word_bullet = is_word_list and (
            block.get("list_kind") == "bullet" or int(block.get("list_level") or 0) >= 1
        )
        is_word_ordered = is_word_list and (
            block.get("list_kind") == "ordered" and int(block.get("list_level") or 0) == 0
        )
        n_match = _NUMBERED_RE.match(text)

        if current is not None and current["mode"] in ("rubric", "answer"):
            has_score = _extract_score(text) is not None
            has_qmark = "?" in text
            rubric_has_scores = any(c.get("max_score") is not None for c in current["criteria"])
            continuing_rubric_num = (
                current["mode"] == "rubric"
                and n_match is not None
                and int(n_match.group(1)) > 1
                and len(current["criteria"]) >= 1
                and not has_qmark
            )
            looks_q_in_rubric = (
                current["mode"] == "rubric"
                and not continuing_rubric_num
                and _looks_like_question(text)
                and (
                    rubric_has_scores
                    or (len(current["criteria"]) >= 2 and not n_match and not is_word_list)
                    or (n_match and int(n_match.group(1)) == 1 and len(current["criteria"]) >= 1)
                )
            )
            looks_q_in_answer = (
                current["mode"] == "answer"
                and _looks_like_question(text)
                and len(current["answer_lines"]) >= 1
                and not is_word_list
            )
            new_question = (
                (not uses_prefix)
                and not is_bullet
                and not is_word_bullet
                and not has_score
                and (has_qmark or looks_q_in_rubric or looks_q_in_answer)
            )
            if not new_question:
                if current["mode"] == "rubric":
                    _append_criterion_line(
                        current,
                        text,
                        is_list=is_word_list,
                        list_kind=block.get("list_kind"),
                        list_level=int(block.get("list_level") or 0),
                    )
                else:
                    current["answer_lines"].append(
                        text if (not is_word_bullet or is_bullet) else f"- {text}"
                    )
                continue
            q_code = f"Q{n_match.group(1)}" if n_match else None
            q_body = _ENUM_PREFIX_RE.sub("", text, count=1).strip() if n_match else text
            start(_new_item(q_code, current_topic, q_body))
            continue

        if uses_prefix:
            if current is None:
                continue
            current["content_lines"].append(text)
            continue

        if (is_bullet or is_word_bullet) and current is not None:
            current["content_lines"].append(
                text if (not is_word_bullet or is_bullet) else f"- {text}"
            )
            continue
        if n_match and _extract_score(text) is None:
            start(_new_item(f"Q{n_match.group(1)}", current_topic, n_match.group(2).strip()))
            continue
        if current is None or _looks_like_question(text) or (is_word_ordered and len(text) > 15):
            if len(text) < 8 and current is not None:
                current["content_lines"].append(text)
                continue
            start(_new_item(None, current_topic, text))
            continue
        current["content_lines"].append(text)

    flush_current()

    cleaned: list[dict] = []
    used_codes: set[str] = set()
    last_code_by_raw: dict[str, str] = {}
    seq = 0
    for it in items:
        content = "\n".join(l for l in it["content_lines"] if l).strip()
        if len(content) < 5:
            continue
        seq += 1
        raw_code = it["code"]
        code = raw_code or f"Q{seq}"
        while code.upper() in used_codes:
            seq += 1
            code = f"Q{seq}"
        used_codes.add(code.upper())
        if it.get("parent_code"):
            parent_key = str(it["parent_code"]).strip().upper()
            if parent_key in last_code_by_raw:
                it["parent_code"] = last_code_by_raw[parent_key]
        if raw_code:
            last_code_by_raw[str(raw_code).strip().upper()] = code
        it["code"] = code
        it["content"] = content
        it["sample_answer"] = "\n".join(it["answer_lines"]).strip()
        it["criteria"] = _reconcile_parent_child_criteria(it["criteria"])
        cleaned.append(it)
    return cleaned


__all__ = [
    "_blocks_to_text",
    "_detect_word_list_info",
    "_read_document_blocks",
    "_structure_parse",
]
