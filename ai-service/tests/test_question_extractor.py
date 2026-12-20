"""Bộ kiểm thử hồi quy (Regression Test Suite) cho dịch vụ bóc tách câu hỏi & Rubric Word/Excel."""

import io
import os
import sys
from pathlib import Path

import docx
import openpyxl
import pytest

AI_SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(AI_SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_SERVICE_ROOT))

from app.config import settings  # noqa: E402
from app.services.question_extractor_service import (  # noqa: E402
    _clean_html_to_text,
    _extract_score,
    _items_to_questions,
    _read_document_blocks,
    _strip_score,
    _structure_parse,
    extract_questions_from_file,
)


@pytest.fixture(autouse=True)
def _disable_gemini_for_offline_extractor_tests(monkeypatch: pytest.MonkeyPatch) -> None:
    """Đảm bảo suite này chạy tất định offline mà không làm ô nhiễm settings/env của test khác."""
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("GEMINI_API_KEYS", "")
    monkeypatch.setattr(settings, "gemini_api_key", "")
    monkeypatch.setattr(settings, "gemini_api_keys", "")


def test_phan3_freeform_with_rubric_and_table() -> None:
    """Kịch bản 1: Đề kiểu PHẦN 3 (1).docx - Câu hỏi không đánh chữ 'Câu', có câu kết bằng dấu chấm, kèm Rubric số & bảng."""
    doc = docx.Document()
    doc.add_paragraph("PHẦN 3. AGILE VÀ SCRUM")
    doc.add_paragraph("Agile là gì? Trình bày các đặc điểm cơ bản của phương pháp phát triển phần mềm Agile.")
    doc.add_paragraph("Tiêu chí chấm điểm (Rubric)")
    doc.add_paragraph("1. Nêu đúng khái niệm và Tuyên ngôn Agile (3đ)")
    doc.add_paragraph("2. Trình bày đầy đủ các đặc điểm cơ bản của Agile (4đ)")
    doc.add_paragraph("3. Phân tích ưu nhược điểm và lấy ví dụ thực tế (3đ)")

    doc.add_paragraph("Scrum là gì? Trình bày các vai trò, sự kiện và tạo phẩm trong Scrum.")
    doc.add_paragraph("Tiêu chí chấm điểm (Rubric)")
    doc.add_paragraph("1. Khái niệm Scrum và nguyên lý kiểm soát quy trình thực nghiệm (3đ)")
    doc.add_paragraph("2. Trình bày 3 vai trò: Product Owner, Scrum Master, Developers (4đ)")
    doc.add_paragraph("3. Trình bày các sự kiện và tạo phẩm chính trong Scrum (3đ)")

    doc.add_paragraph("Phân biệt sự khác nhau giữa mô hình Agile và mô hình Waterfall.")
    doc.add_paragraph("Đáp án tham chiếu:")
    doc.add_paragraph("- Waterfall phát triển tuần tự qua các pha cố định, khó thay đổi yêu cầu.")
    doc.add_paragraph("- Agile phát triển lặp và tăng trưởng, thích ứng nhanh với thay đổi.")
    doc.add_paragraph("Tiêu chí chấm điểm (Rubric)")
    tbl = doc.add_table(rows=4, cols=3)
    tbl.rows[0].cells[0].text = "Tiêu chí"
    tbl.rows[0].cells[1].text = "Mô tả"
    tbl.rows[0].cells[2].text = "Điểm"
    tbl.rows[1].cells[0].text = "Bản chất hai mô hình"
    tbl.rows[1].cells[1].text = "Nêu đúng nguyên lý tuần tự vs lặp tăng trưởng"
    tbl.rows[1].cells[2].text = "3.5"
    tbl.rows[2].cells[0].text = "Tiêu chí so sánh"
    tbl.rows[2].cells[1].text = "So sánh về yêu cầu, bàn giao, quản lý rủi ro"
    tbl.rows[2].cells[2].text = "4.5"
    tbl.rows[3].cells[0].text = "Ví dụ thực tế"
    tbl.rows[3].cells[1].text = "Nêu loại dự án phù hợp"
    tbl.rows[3].cells[2].text = "2.0"

    buf = io.BytesIO()
    doc.save(buf)
    res = extract_questions_from_file(buf.getvalue(), "PHẦN 3 (1).docx")
    assert res.total_detected == 3, f"Expected 3 questions, got {res.total_detected}"
    assert res.error_count == 0
    for q in res.questions:
        assert "Tiêu chí chấm điểm" not in q.content
        assert abs(q.total_score - 10.0) < 0.05


def test_word_auto_numbered_hierarchical_rubric() -> None:
    """Kịch bản 2: Rubric phân cấp dùng List Number & List Bullet tự động của Word (không có số '1.' trong text)."""
    doc = docx.Document()
    doc.add_paragraph("Kiến trúc phần mềm là gì? Nêu vai trò của kiến trúc.")
    doc.add_paragraph("Tiêu chí chấm điểm (Rubric):")
    doc.add_paragraph("Kiến thức chuyên môn (6đ)", style="List Number")
    doc.add_paragraph("Nêu đúng định nghĩa (2đ)", style="List Bullet")
    doc.add_paragraph("Phân tích thuộc tính chất lượng (4đ)", style="List Bullet")
    doc.add_paragraph("Kỹ năng trình bày (4đ)", style="List Number")
    doc.add_paragraph("Trả lời lưu loát (2đ)", style="List Bullet")
    doc.add_paragraph("Ví dụ thực tế (2đ)", style="List Bullet")

    buf = io.BytesIO()
    doc.save(buf)
    res = extract_questions_from_file(buf.getvalue(), "auto_list_rubric.docx")
    assert res.total_detected == 1
    q = res.questions[0]
    assert len(q.criteria) == 4, f"Expected 4 flattened sub-criteria, got {len(q.criteria)}: {q.criteria}"
    assert abs(q.total_score - 10.0) < 0.05, f"Expected 10.0 score, got {q.total_score}"
    assert q.criteria[0].name.startswith("[Kiến thức chuyên môn]")
    assert q.criteria[2].name.startswith("[Kỹ năng trình bày]")


def test_score_sum_reconciliation_for_plain_lines() -> None:
    """Kịch bản 3: Rubric cha - con viết cùng một kiểu dòng thường nhưng tổng điểm con khớp điểm cha (6 = 2 + 4)."""
    doc = docx.Document()
    doc.add_paragraph("Giải thích nguyên lý SOLID trong thiết kế hướng đối tượng.")
    doc.add_paragraph("Tiêu chí chấm điểm:")
    doc.add_paragraph("Nắm vững 5 nguyên lý SOLID (7đ)")
    doc.add_paragraph("Trình bày đúng SRP, OCP, LSP (3.5đ)")
    doc.add_paragraph("Trình bày đúng ISP, DIP (3.5đ)")
    doc.add_paragraph("Vận dụng thực tế (3đ)")
    doc.add_paragraph("Nêu được ví dụ code vi phạm và cách refactor (2đ)")
    doc.add_paragraph("Trả lời mạch lạc, rõ ràng (1đ)")

    buf = io.BytesIO()
    doc.save(buf)
    res = extract_questions_from_file(buf.getvalue(), "plain_hierarchy.docx")
    assert res.total_detected == 1
    q = res.questions[0]
    assert len(q.criteria) == 4
    assert abs(q.total_score - 10.0) < 0.05
    assert q.criteria[0].name.startswith("[Nắm vững 5 nguyên lý SOLID]")
    assert q.criteria[2].name.startswith("[Vận dụng thực tế]")


def test_percentage_rubric_scores() -> None:
    """Kịch bản 4: Rubric ghi thang điểm theo phần trăm (30%, 40%, 30%) tự quy đổi về thang 10."""
    doc = docx.Document()
    doc.add_paragraph("Trình bày quy trình kiểm thử phần mềm.")
    doc.add_paragraph("Rubric:")
    doc.add_paragraph("1. Nêu các giai đoạn kiểm thử (30%)")
    doc.add_paragraph("2. Phân tích từng mức độ Unit, Integration, System, Acceptance (40%)")
    doc.add_paragraph("3. Ví dụ thực tế (30%)")

    buf = io.BytesIO()
    doc.save(buf)
    res = extract_questions_from_file(buf.getvalue(), "pct_rubric.docx")
    q = res.questions[0]
    assert [c.max_score for c in q.criteria] == [3.0, 4.0, 3.0]
    assert abs(q.total_score - 10.0) < 0.05


def test_excel_preserves_hyphenated_terms() -> None:
    """Kịch bản 5: File Excel chứa từ ghép có dấu gạch ngang (Client-Server, UTF-8) không bị cắt đôi."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Mã câu", "Chủ đề", "Nội dung câu hỏi", "Đáp án mẫu", "Tiêu chí"])
    ws.append([
        "Q1",
        "Kiến trúc phần mềm",
        "So sánh mô hình Client-Server và Peer-to-Peer.",
        "Client-Server tập trung tại máy chủ; Peer-to-Peer phân tán ngang hàng.",
        "Nêu nguyên lý Client-Server (4đ); Nêu nguyên lý Peer-to-Peer (4đ); Ví dụ thực tế (2đ)",
    ])
    buf = io.BytesIO()
    wb.save(buf)

    res = extract_questions_from_file(buf.getvalue(), "template.xlsx")
    assert res.total_detected == 1
    q = res.questions[0]
    assert len(q.criteria) == 3, f"Expected 3 criteria, got {q.criteria}"
    assert "Client-Server" in q.criteria[0].name
    assert "Peer-to-Peer" in q.criteria[1].name
    assert abs(q.total_score - 10.0) < 0.05


def test_real_cnpm_docx() -> None:
    """Kịch bản 6: Tài liệu thực tế Bộ câu hỏi ôn tập CNPM.docx phải bóc đúng 27 câu."""
    cnpm_path = AI_SERVICE_ROOT / "data" / "documents" / "IT2030" / "Bộ câu hỏi ôn tập CNPM.docx"
    if not cnpm_path.exists():
        return
    blocks = _read_document_blocks(cnpm_path.read_bytes(), cnpm_path.name)
    items = _structure_parse(blocks)
    questions = _items_to_questions(items)
    assert len(questions) == 27, f"Expected 27 questions, got {len(questions)}"


def test_html_tags_stripped_to_plain_bullets() -> None:
    """Kịch bản 7: Thẻ HTML (<ul><li>, <p>, <br>) trong file Excel/output AI phải được chuyển sang gạch đầu dòng thuần."""
    raw_html = (
        "Các nguyên lý cơ bản của Agile (từ Tuyên ngôn Agile) bao gồm:"
        "<ul><li>Ưu tiên cao nhất là thỏa mãn khách hàng.</li>"
        "<li>Chào đón các yêu cầu thay đổi.&nbsp;</li></ul>"
    )
    cleaned = _clean_html_to_text(raw_html)
    assert "<ul>" not in cleaned and "<li>" not in cleaned and "&nbsp;" not in cleaned
    assert cleaned == (
        "Các nguyên lý cơ bản của Agile (từ Tuyên ngôn Agile) bao gồm:\n"
        "- Ưu tiên cao nhất là thỏa mãn khách hàng.\n"
        "- Chào đón các yêu cầu thay đổi."
    )
    # Bảo toàn biểu thức toán học có dấu < hoặc >
    assert _clean_html_to_text("Độ phức tạp O(n) với n < 10 và x > 0.") == "Độ phức tạp O(n) với n < 10 và x > 0."

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Mã câu", "Chủ đề", "Nội dung câu hỏi", "Đáp án mẫu", "Tiêu chí"])
    ws.append([
        "Q1",
        "Agile",
        "<p>Trình bày các nguyên lý Agile?</p>",
        raw_html,
        "<ul><li>Nêu khái niệm (5đ)</li><li>Nêu 12 nguyên lý (5đ)</li></ul>",
    ])
    buf = io.BytesIO()
    wb.save(buf)

    res = extract_questions_from_file(buf.getvalue(), "html_content.xlsx")
    assert res.total_detected == 1
    q = res.questions[0]
    assert "<" not in q.content
    assert "<ul>" not in q.sample_answer and "<li>" not in q.sample_answer
    assert "- Ưu tiên cao nhất là thỏa mãn khách hàng." in q.sample_answer
    assert len(q.criteria) == 2
    assert all("<li>" not in c.name for c in q.criteria)


def test_lowercase_subitems_not_swallowed_by_section_re() -> None:
    """Ý con a), b), c), d) không bị _SECTION_RE nuốt mất hoặc cắt ngang câu hỏi."""
    doc = docx.Document()
    doc.add_paragraph("Câu 1: Trình bày kiến thức về OOP:")
    doc.add_paragraph("a) Khái niệm đóng gói")
    doc.add_paragraph("b) Ví dụ minh họa")
    doc.add_paragraph("Đáp án:")
    doc.add_paragraph("- Đóng gói là che giấu dữ liệu nội bộ.")
    doc.add_paragraph("Tiêu chí chấm điểm:")
    doc.add_paragraph("1. Nêu đúng khái niệm (5đ)")
    doc.add_paragraph("2. Lấy ví dụ phù hợp (5đ)")

    buf = io.BytesIO()
    doc.save(buf)
    res = extract_questions_from_file(buf.getvalue(), "lowercase_subitems.docx")
    assert res.total_detected == 1
    q = res.questions[0]
    assert "a) Khái niệm đóng gói" in q.content
    assert "b) Ví dụ minh họa" in q.content
    assert len(q.criteria) == 2
    assert abs(q.total_score - 10.0) < 0.05


def test_word_bullet_list_in_question_content_not_split() -> None:
    """Danh sách gạch đầu dòng tự động của Word trong câu hỏi không bị tách thành nhiều câu."""
    doc = docx.Document()
    doc.add_paragraph("Phân tích hệ thống quản lý thư viện với các yêu cầu sau?")
    doc.add_paragraph("Quản lý mượn trả sách theo thời gian thực", style="List Bullet")
    doc.add_paragraph("Thống kê sách quá hạn tự động", style="List Bullet")
    doc.add_paragraph("Đáp án:")
    doc.add_paragraph("Cần thiết kế CSDL chuẩn hóa 3NF.", style="List Bullet")

    buf = io.BytesIO()
    doc.save(buf)
    res = extract_questions_from_file(buf.getvalue(), "word_bullet_content.docx")
    assert res.total_detected == 1
    q = res.questions[0]
    assert "Quản lý mượn trả sách" in q.content
    assert "Thống kê sách quá hạn" in q.content
    assert "CSDL chuẩn hóa 3NF" in q.sample_answer


def test_question_table_with_noidung_tieuchi_and_vmerge() -> None:
    """Bảng câu hỏi có cột 'Nội dung' + 'Tiêu chí' không bị nhầm thành bảng Rubric và không lặp ô vMerge."""
    doc = docx.Document()
    doc.add_paragraph("Câu 0: Câu hỏi mở đầu?")
    tbl = doc.add_table(rows=4, cols=4)
    tbl.rows[0].cells[0].text = "STT"
    tbl.rows[0].cells[1].text = "Nội dung"
    tbl.rows[0].cells[2].text = "Đáp án"
    tbl.rows[0].cells[3].text = "Tiêu chí"

    tbl.rows[1].cells[0].text = "1"
    tbl.rows[1].cells[1].text = "HTTP và HTTPS khác nhau thế nào?"
    tbl.rows[1].cells[2].text = "HTTPS mã hóa TLS."
    tbl.rows[1].cells[3].text = "Nêu khái niệm (4 điểm), Phân tích TLS (6 điểm)"

    # Gộp dọc ô câu hỏi từ hàng 1 xuống hàng 2 -> hàng 2 không được tạo câu hỏi trùng
    tbl.rows[1].cells[1].merge(tbl.rows[2].cells[1])
    tbl.rows[2].cells[2].text = "Ghi chú thêm"

    tbl.rows[3].cells[0].text = "2"
    tbl.rows[3].cells[1].text = "RESTful API là gì?"
    tbl.rows[3].cells[2].text = "Kiến trúc phi trạng thái dùng HTTP."
    tbl.rows[3].cells[3].text = "Định nghĩa (5đ); Nguyên tắc REST (5đ)"

    buf = io.BytesIO()
    doc.save(buf)
    res = extract_questions_from_file(buf.getvalue(), "table_questions.docx")
    assert res.total_detected == 3
    q_http = res.questions[1]
    assert "HTTP và HTTPS" in q_http.content
    assert len(q_http.criteria) == 2
    assert abs(q_http.total_score - 10.0) < 0.05


def test_rubric_header_total_score_and_numbered_criteria() -> None:
    """Dòng 'Thang điểm: 10 điểm' không tạo thành tiêu chí 10đ và tiêu chí số 2 không bị tách thành câu mới."""
    doc = docx.Document()
    doc.add_paragraph("Trình bày kiến trúc Microservices?")
    doc.add_paragraph("Thang điểm: 10 điểm")
    doc.add_paragraph("1. Trình bày định nghĩa Microservices (3đ)")
    doc.add_paragraph("2. Phân tích ưu nhược điểm so với Monolith")
    doc.add_paragraph("2.1. Nêu được ưu điểm về scale độc lập (3.5đ)")
    doc.add_paragraph("2.2. Nêu được nhược điểm về distributed tracing (3.5đ)")

    buf = io.BytesIO()
    doc.save(buf)
    res = extract_questions_from_file(buf.getvalue(), "rubric_header_10.docx")
    assert res.total_detected == 1
    q = res.questions[0]
    assert abs(q.total_score - 10.0) < 0.05
    assert all("Thang điểm" not in c.name for c in q.criteria)
    assert len(q.criteria) == 3


def test_parent_criterion_with_unscored_children_keeps_score() -> None:
    """Tiêu chí cha có điểm (4đ) nhưng ý con không ghi điểm không bị mất điểm khi làm phẳng."""
    doc = docx.Document()
    doc.add_paragraph("Câu 1: Trình bày về Docker?")
    doc.add_paragraph("Tiêu chí chấm điểm:")
    doc.add_paragraph("1. Kiến thức nền tảng (4đ)")
    doc.add_paragraph("1.1. Định nghĩa container")
    doc.add_paragraph("1.2. So sánh với VM")
    doc.add_paragraph("2. Thực hành Dockerfile (6đ)")

    buf = io.BytesIO()
    doc.save(buf)
    res = extract_questions_from_file(buf.getvalue(), "unscored_children.docx")
    assert res.total_detected == 1
    q = res.questions[0]
    assert abs(q.total_score - 10.0) < 0.05
    assert "Định nghĩa container" in q.criteria[0].description


def test_duplicate_question_codes_across_parts_remap_parent_code() -> None:
    """Khi nhiều phần đều đánh số Câu 1, parent_code của Câu 1.1 ở Phần 2 phải trỏ đúng câu cha ở Phần 2."""
    doc = docx.Document()
    doc.add_paragraph("PHẦN 1. MẠNG MÁY TÍNH")
    doc.add_paragraph("Câu 1: Mô hình OSI có mấy tầng?")
    doc.add_paragraph("Câu 1.1: Tầng Transport làm gì?")
    doc.add_paragraph("PHẦN 2. HỆ ĐIỀU HÀNH")
    doc.add_paragraph("Câu 1: Tiến trình và luồng khác nhau thế nào?")
    doc.add_paragraph("Câu 1.1: Deadlock là gì?")

    buf = io.BytesIO()
    doc.save(buf)
    res = extract_questions_from_file(buf.getvalue(), "multi_part_dup_codes.docx")
    assert res.total_detected == 4
    q_p1, q_p1_sub, q_p2, q_p2_sub = res.questions
    assert q_p1_sub.parent_code == q_p1.code
    assert q_p2.code != q_p1.code
    assert q_p2_sub.parent_code == q_p2.code


def test_generics_and_trailing_numbers_preserved() -> None:
    """Kiểu dữ liệu Generic (<String>, <int>), biểu thức x<y && y>z và số cổng (: 80) không bị phá hỏng."""
    text = _clean_html_to_text("So sánh List<String> và Vector<int> khi x<y && y>z.")
    assert text == "So sánh List<String> và Vector<int> khi x<y && y>z."
    assert _extract_score("Giao thức HTTP: 80") is None
    assert _strip_score("Giao thức HTTP: 80") == "Giao thức HTTP: 80"
    assert _extract_score("Trình bày đúng khái niệm: 3.5") == 3.5
    assert _strip_score("Trình bày đúng khái niệm: 3.5") == "Trình bày đúng khái niệm"


def test_rubric_table_ignores_stt_column_and_invalid_docx_raises() -> None:
    """Bảng Rubric có cột STT không lấy nhầm số STT làm điểm, và file .docx hỏng báo ValueError."""
    doc = docx.Document()
    doc.add_paragraph("Câu 1: Trình bày giao thức TCP?")
    doc.add_paragraph("Tiêu chí chấm điểm:")
    tbl = doc.add_table(rows=3, cols=3)
    tbl.rows[0].cells[0].text = "STT"
    tbl.rows[0].cells[1].text = "Tiêu chí"
    tbl.rows[0].cells[2].text = "Điểm"
    tbl.rows[1].cells[0].text = "1"
    tbl.rows[1].cells[1].text = "Three-way handshake"
    tbl.rows[1].cells[2].text = ""
    tbl.rows[2].cells[0].text = "2"
    tbl.rows[2].cells[1].text = "Kiểm soát luồng"
    tbl.rows[2].cells[2].text = "5"

    buf = io.BytesIO()
    doc.save(buf)
    res = extract_questions_from_file(buf.getvalue(), "rubric_stt.docx")
    assert res.total_detected == 1
    assert res.questions[0].criteria[0].max_score == 0.0
    assert res.questions[0].criteria[1].max_score == 5.0

    with pytest.raises(ValueError):
        extract_questions_from_file(b"not-a-valid-docx-zip", "broken.docx")


def test_multi_subject_no_it_hardcoding() -> None:
    """Đáp án và Rubric mặc định phải trung lập đa ngành, không gắn cứng từ khóa CNTT/phần mềm."""
    doc = docx.Document()
    doc.add_paragraph("Câu 1: Trình bày quy trình lập pháp theo Hiến pháp hiện hành?")
    doc.add_paragraph("Câu 2: Phân tích tình huống thực tế và lấy ví dụ về lạm phát cầu kéo?")

    buf = io.BytesIO()
    doc.save(buf)
    res = extract_questions_from_file(buf.getvalue(), "law_econ.docx")
    assert res.total_detected == 2
    for q in res.questions:
        combined = " ".join([q.sample_answer] + [c.name + " " + c.description for c in q.criteria]).lower()
        assert "phần mềm" not in combined
        assert "mã nguồn" not in combined
        assert "cntt" not in combined


def test_english_freeform_academic_questions() -> None:
    """Đề tiếng Anh không đánh số và không kết thúc bằng dấu '?' vẫn tách đúng câu hỏi."""
    doc = docx.Document()
    doc.add_paragraph("Explain the principle of supply and demand in microeconomics.")
    doc.add_paragraph("Answer:")
    doc.add_paragraph("- Price increases when demand exceeds supply.")
    doc.add_paragraph("Compare monetary policy and fiscal policy.")
    doc.add_paragraph("Grading criteria:")
    doc.add_paragraph("1. Definitions of both policies (5 pts)")
    doc.add_paragraph("2. Key differences and examples (5 pts)")

    buf = io.BytesIO()
    doc.save(buf)
    res = extract_questions_from_file(buf.getvalue(), "economics_en.docx")
    assert res.total_detected == 2
    assert "supply and demand" in res.questions[0].content
    assert "Price increases" in res.questions[0].sample_answer
    assert "Compare monetary policy" in res.questions[1].content
    assert res.questions[1].difficulty == "hard"
    assert abs(res.questions[1].total_score - 10.0) < 0.05


def test_two_part_exam_with_answer_key_at_end() -> None:
    """Đề tách 2 phần (Danh sách câu hỏi ở trên, Đáp án & Thang điểm ở cuối) ghép đúng về từng câu."""
    doc = docx.Document()
    doc.add_paragraph("PHẦN I. CÂU HỎI VẤN ĐÁP")
    doc.add_paragraph("Câu 1: Phân tích vai trò của ngân hàng trung ương?")
    doc.add_paragraph("Câu 2: So sánh hợp đồng dân sự và hợp đồng thương mại?")
    doc.add_paragraph("--- HẾT ---")
    doc.add_paragraph("ĐÁP ÁN VÀ THANG ĐIỂM")
    doc.add_paragraph("Câu 1: Điều tiết cung tiền và ổn định tỷ giá.")
    doc.add_paragraph("Tiêu chí:")
    doc.add_paragraph("1. Nêu chức năng phát hành tiền (5đ)")
    doc.add_paragraph("2. Nêu vai trò điều hành chính sách tiền tệ (5đ)")
    doc.add_paragraph("Câu 2: Khác nhau về chủ thể và mục đích lợi nhuận.")
    doc.add_paragraph("Tiêu chí:")
    doc.add_paragraph("1. Tiêu chí chủ thể (5đ)")
    doc.add_paragraph("2. Tiêu chí mục đích (5đ)")

    buf = io.BytesIO()
    doc.save(buf)
    res = extract_questions_from_file(buf.getvalue(), "two_part_exam.docx")
    assert res.total_detected == 2
    q1, q2 = res.questions
    assert q1.code == "Q1"
    assert "ngân hàng trung ương" in q1.content
    assert "Điều tiết cung tiền" in q1.sample_answer
    assert abs(q1.total_score - 10.0) < 0.05
    assert q2.code == "Q2"
    assert "hợp đồng dân sự" in q2.content
    assert "mục đích lợi nhuận" in q2.sample_answer
    assert abs(q2.total_score - 10.0) < 0.05


def test_excel_multi_sheet_and_skip_guide_sheet() -> None:
    """Đọc đầy đủ nhiều sheet câu hỏi, bỏ qua sheet Hướng dẫn và lấy tên sheet làm chủ đề mặc định."""
    wb = openpyxl.Workbook()
    ws_guide = wb.active
    ws_guide.title = "Hướng dẫn"
    ws_guide.append(["HƯỚNG DẪN NHẬP NGÂN HÀNG CÂU HỎI"])
    ws_guide.append(["Vui lòng điền theo mẫu ở các sheet bên cạnh."])

    ws_ch1 = wb.create_sheet(title="Chương 1 - Tổng quan")
    ws_ch1.append(["Mã câu (*)", "Nội dung phát vấn (*)", "Đáp án tham chiếu (*)", "Ý chính / Tiêu chí Rubric"])
    ws_ch1.append(["Q1", "Công nghệ phần mềm là gì?", "Ngành kỹ thuật phát triển phần mềm có hệ thống.", "Định nghĩa (5đ); Mục tiêu (5đ)"])

    ws_ch2 = wb.create_sheet(title="Chương 2 - Thiết kế")
    ws_ch2.append(["Mã câu (*)", "Chương / Chủ đề", "Nội dung phát vấn (*)", "Đáp án tham chiếu (*)", "Ý chính / Tiêu chí Rubric"])
    ws_ch2.append(["Q2", "SOLID", "Trình bày nguyên lý SRP?", "Mỗi lớp chỉ có một lý do để thay đổi.", "Khái niệm (5đ); Ví dụ (5đ)"])

    buf = io.BytesIO()
    wb.save(buf)
    res = extract_questions_from_file(buf.getvalue(), "multi_sheet.xlsx")
    assert res.total_detected == 2
    assert res.error_count == 0
    assert res.questions[0].code == "Q1"
    assert res.questions[0].topic == "Chương 1 - Tổng quan"
    assert res.questions[1].code == "Q2"
    assert res.questions[1].topic == "SOLID"


def test_excel_deep_header_and_column_disambiguation() -> None:
    """Dòng tiêu đề nằm sâu (dòng 7) và cột 'Mã câu hỏi cha' đứng trước 'Mã câu' không bị ánh xạ nhầm."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["TRƯỜNG ĐẠI HỌC BÁCH KHOA"])
    ws.append(["NGÂN HÀNG CÂU HỎI THI VẤN ĐÁP — MÃ HỌC PHẦN IT2030"])
    ws.append(["Ghi chú: Không xóa cột mã câu hỏi và đáp án"])
    ws.append([])
    ws.append([])
    ws.append([])
    ws.append([
        "Mã câu hỏi cha (nếu có)",
        "Mã câu (*)",
        "Nội dung phát vấn (*)",
        "Đáp án tham chiếu (*)",
        "Ý chính / Tiêu chí Rubric",
    ])
    ws.append(["", "Q1", "REST là gì?", "Kiến trúc phi trạng thái.", "Khái niệm (5đ); Đặc điểm (5đ)"])
    ws.append(["Q1", "Q1.1", "Idempotent trong REST nghĩa là gì?", "Gọi nhiều lần cho kết quả như một lần.", "Định nghĩa (5đ); Ví dụ PUT/DELETE (5đ)"])

    buf = io.BytesIO()
    wb.save(buf)
    res = extract_questions_from_file(buf.getvalue(), "deep_header.xlsx")
    assert res.total_detected == 2
    assert res.error_count == 0
    assert res.questions[0].code == "Q1"
    assert res.questions[0].parent_code is None
    assert res.questions[1].code == "Q1.1"
    assert res.questions[1].parent_code == "Q1"
    assert res.questions[1].is_followup is True


def test_excel_missing_content_column_and_invalid_files() -> None:
    """File thiếu cột nội dung, file .xls cũ và file .xlsx hỏng phải báo ValueError rõ ràng."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Mã câu", "Chủ đề", "Độ khó"])
    ws.append(["Q1", "OOP", "easy"])
    buf = io.BytesIO()
    wb.save(buf)

    with pytest.raises(ValueError, match="Không tìm thấy cột nội dung câu hỏi"):
        extract_questions_from_file(buf.getvalue(), "missing_content.xlsx")

    with pytest.raises(ValueError, match=r"\.xls"):
        extract_questions_from_file(b"dummy-xls-bytes", "legacy.xls")

    with pytest.raises(ValueError, match="Không thể đọc file Excel"):
        extract_questions_from_file(b"not-a-valid-xlsx", "broken.xlsx")


def test_excel_auto_generated_warnings_and_time_units() -> None:
    """Tự bù đáp án/Rubric phải gắn cờ AI + cảnh báo rõ dòng, và parse chuẩn các đơn vị thời lượng."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Mã câu", "Nội dung câu hỏi", "Đáp án mẫu", "Tiêu chí", "Độ khó", "Thời lượng"])
    ws.append(["Q1", "Trình bày quy trình Scrum?", "", "", "tùy chỉnh", "15 phút"])
    ws.append(["Q2", "HTTP là gì?", "Giao thức truyền siêu văn bản.", "Khái niệm (5đ); Phương thức (5đ)", "easy", "2:30"])
    ws.append(["Q3", "DNS là gì?", "Hệ thống phân giải tên miền.", "Khái niệm (5đ); Cơ chế (5đ)", "medium", "90 giây"])

    buf = io.BytesIO()
    wb.save(buf)
    res = extract_questions_from_file(buf.getvalue(), "warnings_time.xlsx")
    assert res.total_detected == 3
    q1, q2, q3 = res.questions
    assert q1.ai_generated_answer is True
    assert q1.ai_generated_rubric is True
    assert q1.status == "warning"
    assert any("Thiếu tiêu chí Rubric" in w and "dòng 2" in w for w in q1.warnings)
    assert any("Thiếu đáp án tham chiếu" in w and "dòng 2" in w for w in q1.warnings)
    assert any("Độ khó" in w for w in q1.warnings)
    assert q1.time_limit_seconds == 900
    assert q2.time_limit_seconds == 150
    assert q3.time_limit_seconds == 90


def test_excel_duplicate_codes_and_parent_cycle() -> None:
    """Phát hiện mã câu hỏi trùng lặp (warning) và vòng lặp cha - con (error)."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Mã câu", "Nội dung câu hỏi", "Đáp án mẫu", "Tiêu chí", "Mã câu hỏi cha"])
    ws.append(["Q1", "Câu hỏi 1 là gì?", "Đáp án 1.", "Ý 1 (10đ)", ""])
    ws.append(["Q1", "Câu hỏi 2 là gì?", "Đáp án 2.", "Ý 2 (10đ)", ""])
    ws.append(["A", "Câu hỏi A là gì?", "Đáp án A.", "Ý A (10đ)", "B"])
    ws.append(["B", "Câu hỏi B là gì?", "Đáp án B.", "Ý B (10đ)", "A"])

    buf = io.BytesIO()
    wb.save(buf)
    res = extract_questions_from_file(buf.getvalue(), "dup_and_cycle.xlsx")
    assert res.total_detected == 4
    assert any("bị trùng lặp" in w for w in res.questions[1].warnings)
    assert any("vòng lặp" in e for e in res.questions[2].errors)
    assert any("vòng lặp" in e for e in res.questions[3].errors)
    assert res.error_count == 2


if __name__ == "__main__":
    os.environ["GEMINI_API_KEY"] = ""
    os.environ["GEMINI_API_KEYS"] = ""
    settings.gemini_api_key = ""
    settings.gemini_api_keys = ""
    test_phan3_freeform_with_rubric_and_table()
    test_word_auto_numbered_hierarchical_rubric()
    test_score_sum_reconciliation_for_plain_lines()
    test_percentage_rubric_scores()
    test_excel_preserves_hyphenated_terms()
    test_real_cnpm_docx()
    test_html_tags_stripped_to_plain_bullets()
    test_lowercase_subitems_not_swallowed_by_section_re()
    test_word_bullet_list_in_question_content_not_split()
    test_question_table_with_noidung_tieuchi_and_vmerge()
    test_rubric_header_total_score_and_numbered_criteria()
    test_parent_criterion_with_unscored_children_keeps_score()
    test_duplicate_question_codes_across_parts_remap_parent_code()
    test_generics_and_trailing_numbers_preserved()
    test_rubric_table_ignores_stt_column_and_invalid_docx_raises()
    test_multi_subject_no_it_hardcoding()
    test_english_freeform_academic_questions()
    test_two_part_exam_with_answer_key_at_end()
    test_excel_multi_sheet_and_skip_guide_sheet()
    test_excel_deep_header_and_column_disambiguation()
    test_excel_missing_content_column_and_invalid_files()
    test_excel_auto_generated_warnings_and_time_units()
    test_excel_duplicate_codes_and_parent_cycle()
    print(">>> ALL REGRESSION TEST SUITES PASSED! <<<")
