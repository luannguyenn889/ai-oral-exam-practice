"""Module đọc và bóc tách ngân hàng câu hỏi & Rubric từ file Excel (.xlsx).

Nhiệm vụ:
- Đọc tất cả các sheet hiển thị chứa dữ liệu câu hỏi bằng `openpyxl` (`_parse_excel`), tự nhận diện dòng tiêu đề (quét 15 dòng đầu) và ánh xạ linh hoạt các cột (Mã câu, Chương/Chủ đề, Tiêu đề, Nội dung phát vấn, Đáp án tham chiếu, Ý chính/Tiêu chí Rubric, Độ khó, Thời lượng, Mã câu hỏi cha).
- Xử lý an toàn file lỗi/hỏng (raise `ValueError` thay vì 500), tránh đọc vô hạn dòng trống rác và giới hạn số câu hỏi hợp lý.
- Tự động làm sạch thẻ HTML trong từng ô dữ liệu qua `_clean_html_to_text`.
- Hỗ trợ đọc thời lượng linh hoạt (`180`, `90 giây`, `3 phút`, `2:30`), nhận diện độ khó không chuẩn và gắn cảnh báo rõ ràng cùng cờ `ai_generated_answer`/`ai_generated_rubric` khi hệ thống phải tự bù đáp án hoặc Rubric.
"""

import io
import re
import zipfile
from typing import Any, List, Optional, Tuple

import openpyxl
from openpyxl.utils.exceptions import InvalidFileException

from app.schemas.question_import_schema import (
    ExtractedQuestionItem,
    RubricCriterionItem,
)
from app.services.extractor.common import (
    _build_answer_from_criteria,
    _clean_html_to_text,
    _extract_score,
    _generate_tailored_criteria,
    _generate_tailored_sample_answer,
    _make_criterion,
    _make_title,
    _normalize_criteria,
    _normalize_difficulty,
    _reconcile_parent_child_criteria,
)

MAX_HEADER_SCAN_ROWS = 15
MAX_CONSECUTIVE_EMPTY_ROWS = 50
MAX_EXCEL_QUESTIONS = 1000
MIN_TIME_LIMIT_SECONDS = 30
MAX_TIME_LIMIT_SECONDS = 3600

_DEFAULT_SHEET_NAME_RE = re.compile(r"^sheet\s*\d+$", re.IGNORECASE)
_HEADER_PAREN_RE = re.compile(r"\([^)]*\)")
_DIFFICULTY_KNOWN_KEYWORDS = (
    "dễ",
    "de",
    "easy",
    "cơ bản",
    "co ban",
    "1",
    "trung bình",
    "trung binh",
    "medium",
    "tb",
    "vừa",
    "vua",
    "2",
    "khó",
    "kho",
    "hard",
    "nâng cao",
    "nang cao",
    "3",
)

# Định nghĩa alias theo từng trường logic: ưu tiên khớp chính xác trước, sau đó mới khớp chuỗi con.
# `exclude` ngăn các cột cụ thể (VD: "mã câu hỏi cha") bị khớp nhầm vào trường chung ("mã").
_COLUMN_SPECS: dict[str, dict[str, tuple[str, ...]]] = {
    "parent_code": {
        "exact": ("mã câu hỏi cha", "ma cau hoi cha", "mã cha", "ma cha", "câu hỏi cha", "cau hoi cha", "parent code", "parent"),
        "contains": ("câu hỏi cha", "cau hoi cha", "mã cha", "ma cha", "parent"),
        "exclude": (),
    },
    "code": {
        "exact": ("mã câu", "ma cau", "mã câu hỏi", "ma cau hoi", "mã", "ma", "code", "question code", "id"),
        "contains": ("mã câu", "ma cau", "code", "mã"),
        "exclude": ("cha", "parent", "học phần", "hoc phan", "môn", "mon", "course"),
    },
    "topic": {
        "exact": ("chương / chủ đề", "chuong / chu de", "chương", "chuong", "chủ đề", "chu de", "topic", "chapter"),
        "contains": ("chương", "chuong", "chủ đề", "chu de", "topic", "chapter"),
        "exclude": (),
    },
    "title": {
        "exact": ("tiêu đề", "tieu de", "title", "tên câu hỏi", "ten cau hoi"),
        "contains": ("tiêu đề", "tieu de", "title"),
        "exclude": (),
    },
    "content": {
        "exact": (
            "nội dung phát vấn",
            "noi dung phat van",
            "nội dung câu hỏi",
            "noi dung cau hoi",
            "nội dung",
            "noi dung",
            "câu hỏi",
            "cau hoi",
            "question",
            "prompt",
        ),
        "contains": ("nội dung", "noi dung", "câu hỏi", "cau hoi", "question", "prompt"),
        "exclude": ("cha", "parent", "mã", "ma ", "tiêu đề", "tieu de"),
    },
    "sample_answer": {
        "exact": (
            "đáp án tham chiếu",
            "dap an tham chieu",
            "đáp án mẫu",
            "dap an mau",
            "đáp án",
            "dap an",
            "sample answer",
            "reference answer",
            "answer",
            "gợi ý trả lời",
            "trả lời",
        ),
        "contains": ("đáp án", "dap an", "sample", "reference", "trả lời", "tra loi", "answer"),
        "exclude": (),
    },
    "key_points": {
        "exact": (
            "ý chính / tiêu chí rubric",
            "y chinh / tieu chi rubric",
            "tiêu chí rubric",
            "tieu chi rubric",
            "tiêu chí chấm điểm",
            "tieu chi cham diem",
            "ý chính",
            "y chinh",
            "rubric",
            "tiêu chí",
            "tieu chi",
            "criteria",
            "key points",
        ),
        "contains": ("ý chính", "y chinh", "rubric", "tiêu chí", "tieu chi", "criteria", "key point", "key_point"),
        "exclude": (),
    },
    "difficulty": {
        "exact": ("độ khó", "do kho", "difficulty", "mức độ", "muc do", "level"),
        "contains": ("độ khó", "do kho", "difficulty", "mức độ", "muc do"),
        "exclude": (),
    },
    "time_limit": {
        "exact": ("thời lượng", "thoi luong", "thời gian", "thoi gian", "time limit", "time", "duration"),
        "contains": ("thời lượng", "thoi luong", "thời gian", "thoi gian", "time", "duration", "giây", "giay"),
        "exclude": (),
    },
    "tags": {
        "exact": ("tags", "tag", "thẻ", "the", "nhãn", "nhan", "từ khóa", "tu khoa"),
        "contains": ("tags", "thẻ", "nhãn", "từ khóa"),
        "exclude": (),
    },
}


def _normalize_header_name(cell_val: Any) -> str:
    """Chuẩn hóa tên cột header: loại bỏ chú thích trong ngoặc như `(*)`, `(giây)` và gom khoảng trắng."""
    raw = str(cell_val or "").strip().lower()
    if not raw:
        return ""
    stripped = _HEADER_PAREN_RE.sub(" ", raw)
    stripped = stripped.replace("*", " ").replace(":", " ")
    return re.sub(r"\s+", " ", stripped).strip()


def _match_header_row(row: tuple) -> dict[str, int]:
    """Ánh xạ một dòng ứng viên sang dict `{field_name: col_idx}` theo thứ tự khớp chính xác -> chuỗi con."""
    normalized_cells: list[Tuple[int, str, str]] = []
    for c_idx, cell in enumerate(row):
        if cell is None:
            continue
        raw_lower = str(cell).strip().lower()
        norm = _normalize_header_name(cell)
        if norm or raw_lower:
            normalized_cells.append((c_idx, norm, raw_lower))

    if not normalized_cells:
        return {}

    mapped: dict[str, int] = {}
    used_cols: set[int] = set()

    # Pass 1: Khớp chính xác (exact match)
    for field, spec in _COLUMN_SPECS.items():
        for c_idx, norm, raw_lower in normalized_cells:
            if c_idx in used_cols:
                continue
            if any(ex in norm or ex in raw_lower for ex in spec["exclude"]):
                continue
            if norm in spec["exact"] or raw_lower in spec["exact"]:
                mapped[field] = c_idx
                used_cols.add(c_idx)
                break

    # Pass 2: Khớp chuỗi con (contains match) cho các trường chưa được gán
    for field, spec in _COLUMN_SPECS.items():
        if field in mapped:
            continue
        for c_idx, norm, raw_lower in normalized_cells:
            if c_idx in used_cols:
                continue
            if any(ex in norm or ex in raw_lower for ex in spec["exclude"]):
                continue
            if any(alias in norm or alias in raw_lower for alias in spec["contains"]):
                mapped[field] = c_idx
                used_cols.add(c_idx)
                break

    return mapped


def _detect_header_row(rows: list[tuple]) -> Tuple[Optional[int], dict[str, int]]:
    """Quét tối đa `MAX_HEADER_SCAN_ROWS` dòng đầu và chọn dòng có nhiều cột chuẩn khớp nhất."""
    best_idx: Optional[int] = None
    best_map: dict[str, int] = {}

    for r_idx, row in enumerate(rows[:MAX_HEADER_SCAN_ROWS]):
        if not row:
            continue
        candidate_map = _match_header_row(row)
        if not candidate_map:
            continue

        # Ưu tiên dòng có cột `content` và nhiều cột khớp nhất
        candidate_score = len(candidate_map) + (3 if "content" in candidate_map else 0)
        best_score = len(best_map) + (3 if "content" in best_map else 0)
        if candidate_score > best_score:
            best_idx = r_idx
            best_map = candidate_map

    # Dòng header hợp lệ cần khớp ít nhất 2 cột chuẩn, hoặc khớp chính xác 1 cột content ngắn (bảng 1 cột)
    if best_idx is None:
        return None, {}
    if len(best_map) < 2:
        if "content" not in best_map:
            return None, {}
        header_cell = rows[best_idx][best_map["content"]]
        norm_cell = _normalize_header_name(header_cell)
        if norm_cell not in _COLUMN_SPECS["content"]["exact"]:
            return None, {}
    return best_idx, best_map


def _parse_time_limit(raw_time: str) -> Tuple[int, Optional[str]]:
    """Phân tích thời lượng trả lời (hỗ trợ `180`, `90 giây`, `3 phút`, `2:30`, `1.5 phút`)."""
    text = raw_time.strip().lower()
    if not text:
        return 180, None

    # Định dạng mm:ss (ví dụ: 2:30, 03:00)
    m_clock = re.fullmatch(r"(\d{1,2})\s*:\s*(\d{1,2})", text)
    if m_clock:
        minutes = int(m_clock.group(1))
        seconds = int(m_clock.group(2))
        total = minutes * 60 + seconds
        if MIN_TIME_LIMIT_SECONDS <= total <= MAX_TIME_LIMIT_SECONDS:
            return total, None
        clamped = max(MIN_TIME_LIMIT_SECONDS, min(MAX_TIME_LIMIT_SECONDS, total))
        return clamped, f"Thời lượng '{raw_time}' vượt ngưỡng cho phép, đã điều chỉnh về {clamped} giây."

    m_num = re.search(r"(\d+(?:[.,]\d+)?)", text)
    if not m_num:
        return 180, f"Không nhận diện được thời lượng '{raw_time}', đã tạm đặt 180 giây."

    value = float(m_num.group(1).replace(",", "."))
    is_minute = bool(re.search(r"(?:phút|phut|min|mins|minute|minutes|\bp\b|\bm\b)", text))
    is_second = bool(re.search(r"(?:giây|giay|sec|secs|second|seconds|\bs\b)", text))

    if is_minute and not is_second:
        seconds_val = int(round(value * 60))
    elif is_second:
        seconds_val = int(round(value))
    elif value < 10:
        # Quy ước tương thích ngược: số nhỏ hơn 10 không ghi đơn vị được hiểu là phút
        seconds_val = int(round(value * 60))
    else:
        seconds_val = int(round(value))

    if seconds_val < MIN_TIME_LIMIT_SECONDS or seconds_val > MAX_TIME_LIMIT_SECONDS:
        clamped = max(MIN_TIME_LIMIT_SECONDS, min(MAX_TIME_LIMIT_SECONDS, seconds_val))
        return clamped, f"Thời lượng '{raw_time}' vượt ngưỡng ({MIN_TIME_LIMIT_SECONDS}–{MAX_TIME_LIMIT_SECONDS}s), đã điều chỉnh về {clamped} giây."
    return seconds_val, None


def _is_known_difficulty(raw_diff: str) -> bool:
    s = raw_diff.strip().lower()
    if not s:
        return True
    return any(k in s for k in _DIFFICULTY_KNOWN_KEYWORDS)


def _parse_excel(file_bytes: bytes) -> List[ExtractedQuestionItem]:
    """Phân tích dữ liệu từ file Excel (.xlsx), hỗ trợ nhiều sheet và gắn cảnh báo chi tiết."""
    try:
        wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True, read_only=True)
    except (zipfile.BadZipFile, InvalidFileException, KeyError, OSError, ValueError) as exc:
        raise ValueError(
            "Không thể đọc file Excel (.xlsx). Vui lòng kiểm tra file không bị hỏng và được lưu đúng định dạng .xlsx."
        ) from exc
    except Exception as exc:
        raise ValueError(f"Lỗi khi mở file Excel (.xlsx): {exc}") from exc

    try:
        visible_sheets = [ws for ws in wb.worksheets if ws.sheet_state == "visible"]
        if not visible_sheets:
            return []

        multi_sheet_mode = len(visible_sheets) > 1
        questions: List[ExtractedQuestionItem] = []
        found_any_content_col = False
        found_any_nonempty_sheet = False
        global_idx = 0

        for sheet in visible_sheets:
            rows: list[tuple] = []
            consecutive_empty = 0
            for row in sheet.iter_rows(values_only=True):
                if not row or all(c is None or str(c).strip() == "" for c in row):
                    consecutive_empty += 1
                    if rows and consecutive_empty >= MAX_CONSECUTIVE_EMPTY_ROWS:
                        break
                    rows.append(tuple())
                else:
                    consecutive_empty = 0
                    rows.append(row)

            if not any(rows):
                continue
            found_any_nonempty_sheet = True

            header_idx, col_map = _detect_header_row(rows)
            if header_idx is None or "content" not in col_map:
                # Bỏ qua các sheet phụ như Hướng dẫn / Ghi chú không có cột nội dung câu hỏi
                continue

            found_any_content_col = True
            sheet_title = (sheet.title or "").strip()
            default_topic = (
                sheet_title
                if sheet_title and not _DEFAULT_SHEET_NAME_RE.match(sheet_title)
                else "Chủ đề chung"
            )

            def get_val(row_data: tuple, field: str) -> str:
                col_i = col_map.get(field)
                if col_i is None or col_i >= len(row_data):
                    return ""
                val = row_data[col_i]
                if val is None:
                    return ""
                return _clean_html_to_text(val)

            for r_idx in range(header_idx + 1, len(rows)):
                row_data = rows[r_idx]
                if not row_data or all(c is None or str(c).strip() == "" for c in row_data):
                    continue

                if len(questions) >= MAX_EXCEL_QUESTIONS:
                    raise ValueError(
                        f"File Excel vượt quá giới hạn tối đa {MAX_EXCEL_QUESTIONS} câu hỏi mỗi lần nhập. "
                        "Vui lòng tách thành nhiều file nhỏ hơn."
                    )

                excel_row_no = r_idx + 1
                row_location = f"sheet '{sheet_title}', dòng {excel_row_no}" if multi_sheet_mode else f"dòng {excel_row_no}"

                global_idx += 1
                row_warnings: List[str] = []

                code = get_val(row_data, "code") or f"Q{global_idx}"
                topic = get_val(row_data, "topic") or default_topic
                title = get_val(row_data, "title")
                content = get_val(row_data, "content")
                sample_answer = get_val(row_data, "sample_answer")

                raw_diff = get_val(row_data, "difficulty")
                difficulty = _normalize_difficulty(raw_diff)
                if raw_diff and not _is_known_difficulty(raw_diff):
                    row_warnings.append(
                        f"Độ khó '{raw_diff}' ({row_location}) không nằm trong nhóm chuẩn (easy/medium/hard), đã tạm đặt 'medium'."
                    )

                raw_time = get_val(row_data, "time_limit")
                time_limit, time_warning = _parse_time_limit(raw_time)
                if time_warning:
                    row_warnings.append(f"{time_warning} ({row_location})")

                parent_code = get_val(row_data, "parent_code") or None
                is_followup = bool(parent_code)

                key_points = get_val(row_data, "key_points")
                criteria: List[RubricCriterionItem] = []
                ai_generated_rubric = False
                if key_points:
                    raw_parts = [
                        p.strip()
                        for p in re.split(r"(?:\r?\n|;|•)+|(?:^|\s+)(?:[-*+]\s+)", key_points)
                        if p and p.strip()
                    ]
                    raw_crits = []
                    for pt in raw_parts:
                        c_dict = _make_criterion(pt, _extract_score(pt))
                        if c_dict:
                            raw_crits.append(c_dict)
                    if raw_crits:
                        criteria = _normalize_criteria(_reconcile_parent_child_criteria(raw_crits))
                if not criteria:
                    criteria = _generate_tailored_criteria(content)
                    ai_generated_rubric = True
                    row_warnings.append(
                        f"Thiếu tiêu chí Rubric trong file Excel ({row_location}) — hệ thống đã tự gợi ý, vui lòng rà soát."
                    )

                ai_generated_answer = False
                if not sample_answer and content:
                    if not ai_generated_rubric and criteria:
                        sample_answer = _build_answer_from_criteria(criteria)
                    else:
                        sample_answer = _generate_tailored_sample_answer(content)
                    ai_generated_answer = True
                    row_warnings.append(
                        f"Thiếu đáp án tham chiếu trong file Excel ({row_location}) — hệ thống đã tự gợi ý, vui lòng rà soát."
                    )

                total_score = round(sum(c.max_score for c in criteria), 1)
                if not title and content:
                    title = _make_title(content)

                raw_tags = get_val(row_data, "tags")
                tags: List[str] = []
                if raw_tags:
                    for t in re.split(r"[,;]+", raw_tags):
                        t_clean = t.strip()
                        if t_clean and t_clean not in tags:
                            tags.append(t_clean)
                if topic and topic not in tags:
                    tags.insert(0, topic)
                if not tags:
                    tags.append("Chung")
                if ai_generated_answer and "Đáp án do AI soạn" not in tags:
                    tags.append("Đáp án do AI soạn")
                if ai_generated_rubric and "Rubric do AI đề xuất" not in tags:
                    tags.append("Rubric do AI đề xuất")

                questions.append(
                    ExtractedQuestionItem(
                        temp_id=f"row-{excel_row_no}" if not multi_sheet_mode else f"{sheet_title}-row-{excel_row_no}",
                        code=code,
                        topic=topic,
                        title=title or f"Câu hỏi {global_idx}",
                        content=content,
                        sample_answer=sample_answer,
                        difficulty=difficulty,
                        time_limit_seconds=time_limit,
                        parent_code=parent_code,
                        is_followup=is_followup,
                        tags=tags,
                        criteria=criteria,
                        total_score=total_score,
                        status="warning" if row_warnings else "valid",
                        errors=[],
                        warnings=row_warnings,
                        ai_generated_answer=ai_generated_answer,
                        ai_generated_rubric=ai_generated_rubric,
                    )
                )

        if found_any_nonempty_sheet and not found_any_content_col:
            raise ValueError(
                "Không tìm thấy cột nội dung câu hỏi trong file Excel "
                "(ví dụ: 'Nội dung phát vấn', 'Nội dung câu hỏi', 'Câu hỏi'). "
                "Vui lòng tải file mẫu chuẩn hoặc đặt đúng tên cột tiêu đề."
            )

        return questions
    finally:
        wb.close()
