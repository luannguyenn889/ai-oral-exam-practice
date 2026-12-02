"""Đọc các block văn bản, TextBox, danh sách Word (`w:numPr`) và bảng biểu từ file `.docx` / `.txt`."""

from __future__ import annotations

import io
import re
from typing import Any, Optional

from app.services.extractor.common import _clean_html_to_text


def _detect_word_list_info(child: Any, para: Any, doc: Any) -> tuple[bool, Optional[str], int]:
    """Trích xuất thông tin danh sách tự động của Word: (is_list, list_kind, list_level)."""
    ppr = child.pPr
    style_name = (para.style.name or "").lower() if para.style is not None else ""
    is_list = False
    list_kind: Optional[str] = None
    list_level = 0

    if "list" in style_name:
        is_list = True
        if "bullet" in style_name:
            list_kind = "bullet"
        elif "number" in style_name:
            list_kind = "ordered"
        m_lvl = re.search(r"(\d+)$", style_name.strip())
        if m_lvl:
            list_level = max(0, int(m_lvl.group(1)) - 1)

    if ppr is not None and ppr.numPr is not None:
        is_list = True
        ilvl_el = getattr(ppr.numPr, "ilvl", None)
        if ilvl_el is not None and getattr(ilvl_el, "val", None) is not None:
            try:
                list_level = int(ilvl_el.val)
            except (TypeError, ValueError):
                pass
        num_id_el = getattr(ppr.numPr, "numId", None)
        num_id = getattr(num_id_el, "val", None) if num_id_el is not None else None
        if num_id is not None and list_kind is None:
            try:
                numbering = doc.part.numbering_part.element
                abs_id = None
                for num in numbering.findall(".//{*}num"):
                    if num.get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}numId") == str(num_id):
                        abs_el = num.find("{*}abstractNumId")
                        if abs_el is not None:
                            abs_id = abs_el.get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val")
                        break
                if abs_id is not None:
                    for abs_num in numbering.findall(".//{*}abstractNum"):
                        if abs_num.get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}abstractNumId") == str(abs_id):
                            for lvl in abs_num.findall("{*}lvl"):
                                if lvl.get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}ilvl") == str(list_level):
                                    fmt_el = lvl.find("{*}numFmt")
                                    fmt_val = fmt_el.get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val") if fmt_el is not None else ""
                                    if fmt_val == "bullet":
                                        list_kind = "bullet"
                                    elif fmt_val in ("lowerLetter", "upperLetter", "lowerRoman"):
                                        list_kind = "bullet"
                                        list_level = max(1, list_level)
                                    else:
                                        list_kind = "ordered"
                                    break
                            break
            except Exception:
                pass
        if list_kind is None:
            list_kind = "bullet" if list_level >= 1 else "ordered"

    return is_list, list_kind, list_level


def _iter_body_elements(container: Any):
    """Duyệt tuần tự các phần tử `p` và `tbl`, kể cả khi được bọc trong Content Control (`w:sdt`)."""
    for child in container.iterchildren():
        tag = child.tag.rsplit("}", 1)[-1]
        if tag in ("p", "tbl"):
            yield tag, child
        elif tag == "sdt":
            sdt_content = child.find("{*}sdtContent")
            if sdt_content is not None:
                yield from _iter_body_elements(sdt_content)


def _extract_textbox_texts(para_el: Any) -> list[str]:
    """Lấy text trong TextBox (`w:txbxContent`), tránh nhân đôi từ `mc:Fallback`."""
    texts: list[str] = []
    seen: set[str] = set()
    for txbx in para_el.findall(".//{*}txbxContent"):
        parent = txbx.getparent()
        in_fallback = False
        while parent is not None and parent is not para_el:
            if parent.tag.rsplit("}", 1)[-1] == "Fallback":
                in_fallback = True
                break
            parent = parent.getparent()
        if in_fallback:
            continue
        for p_el in txbx.findall(".//{*}p"):
            txt = "".join(p_el.itertext()).strip()
            if txt and txt not in seen:
                seen.add(txt)
                texts.append(txt)
    return texts


def _read_document_blocks(file_bytes: bytes, filename: str) -> list[dict]:
    """Đọc tài liệu theo đúng thứ tự: [{'type':'line','text','is_list','list_kind','list_level'} | {'type':'table','rows'}]."""
    blocks: list[dict] = []
    if filename.lower().endswith(".docx"):
        import docx
        from docx.table import Table
        from docx.text.paragraph import Paragraph

        try:
            doc = docx.Document(io.BytesIO(file_bytes))
        except Exception as exc:
            raise ValueError(
                "Không thể đọc file Word (.docx). File có thể bị hỏng hoặc không đúng định dạng .docx."
            ) from exc

        for tag, child in _iter_body_elements(doc.element.body):
            if tag == "p":
                para = Paragraph(child, doc)
                is_list, list_kind, list_level = _detect_word_list_info(child, para, doc)
                raw_para_text = para.text or ""
                txbx_texts = _extract_textbox_texts(child)
                if txbx_texts:
                    existing = raw_para_text.strip()
                    extra_txbx = [t for t in txbx_texts if t not in existing]
                    if extra_txbx:
                        raw_para_text = (
                            f"{raw_para_text}\n" + "\n".join(extra_txbx)
                            if existing
                            else "\n".join(extra_txbx)
                        )
                raw_para_text = _clean_html_to_text(raw_para_text)
                for part in raw_para_text.split("\n"):
                    text = re.sub(r"[ \t]+", " ", part).strip()
                    if text:
                        blocks.append({
                            "type": "line",
                            "text": text,
                            "is_list": is_list,
                            "list_kind": list_kind,
                            "list_level": list_level,
                        })
            elif tag == "tbl":
                table = Table(child, doc)
                rows: list[list[str]] = []
                seen_vmerge_tcs: set[Any] = set()
                for row in table.rows:
                    cells: list[str] = []
                    prev_tc = None
                    row_tcs: list[Any] = []
                    for cell in row.cells:
                        if cell._tc is prev_tc:
                            continue
                        prev_tc = cell._tc
                        if cell._tc in seen_vmerge_tcs:
                            cells.append("")
                            continue
                        row_tcs.append(cell._tc)
                        cells.append(_clean_html_to_text(cell.text or ""))
                    seen_vmerge_tcs.update(row_tcs)
                    if any(cells):
                        rows.append(cells)
                if rows:
                    blocks.append({"type": "table", "rows": rows})
    else:
        try:
            raw_text = file_bytes.decode("utf-8")
        except UnicodeDecodeError:
            raw_text = file_bytes.decode("latin-1", errors="ignore")
        raw_text = _clean_html_to_text(raw_text)
        for line in raw_text.splitlines():
            text = re.sub(r"[ \t]+", " ", line).strip()
            if text:
                blocks.append({"type": "line", "text": text, "is_list": False})
    return blocks


def _blocks_to_text(blocks: list[dict]) -> str:
    out: list[str] = []
    ordered_idx = 0
    for b in blocks:
        if b["type"] == "line":
            if b.get("is_list"):
                if b.get("list_kind") == "ordered" and int(b.get("list_level") or 0) == 0:
                    ordered_idx += 1
                    out.append(f"{ordered_idx}. {b['text']}")
                else:
                    out.append(f"• {b['text']}")
            else:
                ordered_idx = 0
                out.append(b["text"])
        else:
            ordered_idx = 0
            for row in b["rows"]:
                out.append(" | ".join(c for c in row if c))
    return "\n".join(out)
