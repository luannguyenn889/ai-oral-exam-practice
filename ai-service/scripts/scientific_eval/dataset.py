"""Đọc/chuẩn hóa bộ 52 câu hỏi thực nghiệm (CSV/Excel) và xuất bảng chấm điểm mẫu cho Giảng viên."""

from __future__ import annotations

import csv
import json
import random
import re
from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

from scripts.scientific_eval.metrics import extract_expected_terms


BLOOM_LEVELS: tuple[str, ...] = (
    "1. Nhớ (Remember)",
    "2. Hiểu (Understand)",
    "3. Vận dụng (Apply)",
    "4. Phân tích (Analyze)",
    "5. Đánh giá (Evaluate)",
)


def classify_bloom_level(question: str) -> str:
    """Phân loại câu hỏi theo 5 bậc Thang đo nhận thức Bloom dựa trên động từ nhận thức chuẩn."""
    ql = (question or "").strip().lower()
    if any(k in ql for k in ("ưu điểm", "hạn chế", "nhược điểm", "khi nào nên", "đánh giá")):
        return BLOOM_LEVELS[4]
    if any(
        k in ql
        for k in (
            "so sánh",
            "phân biệt",
            "khác nhau",
            "quan hệ thế nào",
            "vì sao",
            "ảnh hưởng gì",
            "vấn đề thường gặp",
        )
    ):
        return BLOOM_LEVELS[3]
    if any(
        k in ql
        for k in (
            "ví dụ",
            "được thực hiện như thế nào",
            "trao đổi thế nào",
            "hỗ trợ tái sử dụng như thế nào",
        )
    ):
        return BLOOM_LEVELS[2]
    if any(
        k in ql
        for k in (
            "trình bày",
            "ý tưởng chính",
            "mục đích",
            "vai trò",
            "nhiệm vụ",
            "đặc điểm",
            "thuộc tính",
            "góc nhìn",
            "mô tả điều gì",
        )
    ):
        return BLOOM_LEVELS[1]
    return BLOOM_LEVELS[0]


def _clean_cell(val: Any) -> str:
    if val is None:
        return ""
    return re.sub(r"[ \t]+", " ", str(val)).strip()


def _is_chapter_row(col0: str, col1: str, col2: str) -> bool:
    merged = f"{col0} {col1} {col2}".upper()
    return ("CHƯƠNG" in merged or "CHAPTER" in merged) and not col0.isdigit()


def _is_header_row(col0: str, col1: str, col2: str) -> bool:
    c0, c1, c2 = col0.lower(), col1.lower(), col2.lower()
    return c0 in ("stt", "id", "mã", "ma") and ("câu hỏi" in c1 or "question" in c1)


def _iter_raw_rows(file_path: Path) -> list[tuple[str, str, str]]:
    suffix = file_path.suffix.lower()
    rows: list[tuple[str, str, str]] = []
    if suffix == ".csv":
        with file_path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f)
            for row in reader:
                padded = list(row) + ["", "", ""]
                rows.append((_clean_cell(padded[0]), _clean_cell(padded[1]), _clean_cell(padded[2])))
    elif suffix in (".xlsx", ".xlsm"):
        wb = openpyxl.load_workbook(file_path, data_only=True)
        sheet = wb.active
        if sheet is not None:
            for row in sheet.iter_rows(values_only=True):
                padded = list(row) + ["", "", ""]
                rows.append((_clean_cell(padded[0]), _clean_cell(padded[1]), _clean_cell(padded[2])))
    else:
        raise ValueError(f"Định dạng chưa hỗ trợ: {file_path.suffix}. Hãy dùng .csv hoặc .xlsx")
    return rows


def load_questions_file(file_path: Path) -> list[dict[str, Any]]:
    """Đọc file CSV/Excel câu hỏi + đáp án tham chiếu, tự động nhận diện Chương và trích từ khóa kỳ vọng."""
    raw_rows = _iter_raw_rows(file_path)
    current_chapter = "CHƯƠNG 1"
    items: list[dict[str, Any]] = []

    for col0, col1, col2 in raw_rows:
        if not col0 and not col1 and not col2:
            continue
        if _is_header_row(col0, col1, col2):
            continue
        if _is_chapter_row(col0, col1, col2):
            current_chapter = (col1 or col0 or col2).strip()
            continue

        # Bỏ qua các dòng tiêu đề tổng hoặc dòng trống chưa có câu hỏi (ví dụ STT 53..62 trống)
        if not col1 or not col2:
            continue

        q_id = int(col0) if col0.isdigit() else len(items) + 1
        expected_terms = extract_expected_terms(col1, col2, max_terms=12)
        items.append(
            {
                "id": q_id,
                "chapter": current_chapter,
                "bloom_level": classify_bloom_level(col1),
                "question": col1,
                "reference_answer": col2,
                "expected_terms": expected_terms,
            }
        )

    return items


def save_benchmark_json(items: list[dict[str, Any]], output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "total_questions": len(items),
        "chapters": sorted({item["chapter"] for item in items}),
        "items": items,
    }
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return output_path


def stratified_sample(items: list[dict[str, Any]], sample_size: int = 30, seed: int = 42) -> list[dict[str, Any]]:
    """Chọn mẫu phân tầng theo Chương để giữ đúng tỷ lệ phân bố kiến thức (dùng cho Grid Search 25-30 câu)."""
    if sample_size >= len(items):
        return list(items)

    rng = random.Random(seed)
    by_chapter: dict[str, list[dict[str, Any]]] = {}
    for item in items:
        by_chapter.setdefault(item["chapter"], []).append(item)

    selected: list[dict[str, Any]] = []
    remaining_pool: list[dict[str, Any]] = []
    total = len(items)

    for chapter, ch_items in by_chapter.items():
        ch_copy = list(ch_items)
        rng.shuffle(ch_copy)
        quota = max(1, round(sample_size * len(ch_items) / total))
        quota = min(quota, len(ch_copy))
        selected.extend(ch_copy[:quota])
        remaining_pool.extend(ch_copy[quota:])

    if len(selected) > sample_size:
        rng.shuffle(selected)
        selected = selected[:sample_size]
    elif len(selected) < sample_size and remaining_pool:
        rng.shuffle(remaining_pool)
        selected.extend(remaining_pool[: sample_size - len(selected)])

    selected.sort(key=lambda x: int(x["id"]))
    return selected


def _split_answer_units(text: str) -> list[str]:
    units = [u.strip() for u in re.split(r"(?<=[.!?])\s+|\n+", text.strip()) if u.strip()]
    return units or [text.strip()]


def _synthesize_student_answer(reference_answer: str, tier: str) -> tuple[str, float]:
    """Tạo bản nháp câu trả lời sinh viên theo 4 mức chất lượng để Giảng viên chấm chuẩn (Ground Truth)."""
    units = _split_answer_units(reference_answer)
    if tier == "excellent":
        ans = f"Theo em hiểu, {reference_answer}"
        return ans, 9.0
    if tier == "good":
        take = max(1, int(round(len(units) * 0.72)))
        body = " ".join(units[:take])
        return f"Dạ thưa thầy/cô, theo em thì {body}", 7.5
    if tier == "average":
        take = max(1, int(round(len(units) * 0.45)))
        body = " ".join(units[:take])
        return f"Em nhớ ý chính là {body} Còn các ý chi tiết hơn em chưa nhớ rõ lắm ạ.", 5.5
    # weak
    first = units[0]
    short_words = first.split()[:10]
    return (
        f"Em nghĩ khái niệm này liên quan đến {' '.join(short_words)}... "
        "nhưng em bị nhầm lẫn giữa các bước và chưa trình bày được đầy đủ ví dụ ạ.",
        2.5,
    )


def export_grading_sheet(
    items: list[dict[str, Any]],
    output_xlsx: Path,
    sample_size: int = 30,
    seed: int = 42,
) -> Path:
    """Xuất file Excel để Giảng viên điền cột `lecturer_score` (0-10) phục vụ Mục 5.1.B (MAE, RMSE, Pearson, QWK)."""
    sampled = stratified_sample(items, sample_size=sample_size, seed=seed)
    tiers = ["excellent", "good", "average", "weak"]

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Grading_AI_vs_Lecturer"

    headers = [
        "id",
        "chapter",
        "question",
        "reference_answer",
        "answer_tier",
        "student_answer",
        "lecturer_score",
        "notes",
    ]
    ws.append(headers)

    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    score_fill = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")

    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for idx, item in enumerate(sampled):
        tier = tiers[idx % len(tiers)]
        student_ans, _anchor = _synthesize_student_answer(item["reference_answer"], tier)
        row_num = idx + 2
        ws.append(
            [
                item["id"],
                item["chapter"],
                item["question"],
                item["reference_answer"],
                tier,
                student_ans,
                None,  # Giảng viên điền điểm chuẩn (0.0 - 10.0)
                f"Mức gợi ý sinh mẫu: {tier}",
            ]
        )
        ws.cell(row=row_num, column=7).fill = score_fill
        for c in range(1, 9):
            ws.cell(row=row_num, column=c).alignment = Alignment(vertical="top", wrap_text=True)

    col_widths = {1: 6, 2: 24, 3: 36, 4: 46, 5: 14, 6: 46, 7: 16, 8: 24}
    for col_idx, width in col_widths.items():
        col_letter = openpyxl.utils.get_column_letter(col_idx)
        ws.column_dimensions[col_letter].width = width

    output_xlsx.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_xlsx)
    return output_xlsx


def load_graded_sheet(file_path: Path) -> list[dict[str, Any]]:
    """Đọc file Excel/CSV đã được Giảng viên điền cột `lecturer_score`."""
    suffix = file_path.suffix.lower()
    records: list[dict[str, Any]] = []

    if suffix in (".xlsx", ".xlsm"):
        wb = openpyxl.load_workbook(file_path, data_only=True)
        ws = wb.active
        if ws is None:
            return []
        rows = list(ws.iter_rows(values_only=True))
    elif suffix == ".csv":
        with file_path.open("r", encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
    else:
        raise ValueError(f"Định dạng không hỗ trợ: {file_path.suffix}")

    if len(rows) < 2:
        return []

    headers = [str(h or "").strip().lower() for h in rows[0]]
    col_map = {name: idx for idx, name in enumerate(headers)}

    def _get(row: tuple[Any, ...], *names: str) -> Any:
        for n in names:
            if n in col_map and col_map[n] < len(row):
                return row[col_map[n]]
        return None

    for row in rows[1:]:
        q = _clean_cell(_get(row, "question", "câu hỏi"))
        ans = _clean_cell(_get(row, "student_answer", "câu trả lời sinh viên", "bài làm"))
        raw_score = _get(row, "lecturer_score", "điểm giảng viên", "score")
        if not q or not ans or raw_score is None or str(raw_score).strip() == "":
            continue
        try:
            score_val = float(str(raw_score).replace(",", "."))
        except ValueError:
            continue

        records.append(
            {
                "id": _get(row, "id", "stt") or len(records) + 1,
                "chapter": _clean_cell(_get(row, "chapter", "chương")),
                "question": q,
                "reference_answer": _clean_cell(_get(row, "reference_answer", "đáp án tham chiếu", "câu trả lời")),
                "student_answer": ans,
                "lecturer_score": max(0.0, min(10.0, score_val)),
                "answer_tier": _clean_cell(_get(row, "answer_tier")),
            }
        )

    return records
