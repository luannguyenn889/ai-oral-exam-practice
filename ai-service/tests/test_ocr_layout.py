import hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import chromadb
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.routers import rag_access, rag_documents
from app.services.rag import indexer, ocr_layout_cache as cache, pdf_extractor as pdf, store

_authorize = rag_access.require_ai_access
_require_bearer = rag_access.require_bearer_header
url = "/ai/rag/documents/CNPM/scan.pdf/ocr-layout?page=1"
digest = "a" * 64
layout = dict(page=1, image_width=100, image_height=100, words=[])
header = "level\tblock_num\tpar_num\tline_num\tleft\ttop\twidth\theight\tconf\ttext\n"


@pytest.fixture
def folder(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "documents_dir", str(tmp_path / "docs"))
    return settings.course_documents_dir("CNPM")


def test_tsv():
    text, words = pdf._parse_tesseract_tsv(header +
        "5\t1\t1\t1\t-2\t10\t12\t20\t98\tPhần\n"
        "5\t1\t1\t1\t20\t10\t12\t20\t98\tmềm\n"
        "5\t1\t1\t2\t30\t30\t12\t20\t92\tmới\n"
        "5\t2\t1\t1\t85\t90\t25\t20\t93\tđây\n"
        "5\t2\t1\t1\t0\t10\t0\t20\t20\trác\nbad\n", 100, 100)
    assert text == "Phần mềm\nmới\n\nđây"
    assert words[0]["x"] == 0 and words[0]["w"] == .1
    assert words[-1]["h"] == .1 and words[-1]["w"] == .15


def test_cache(monkeypatch):
    calls = []
    def get(_):
        return cache.get_or_compute_ocr_page_layout("CNPM", digest, 1, lambda: calls.append(1) or layout)

    with ThreadPoolExecutor(4) as pool:
        assert sum(x["cached"] for x in pool.map(get, range(4))) == 3
    assert calls == [1]
    root = settings.resolved_ocr_layout_cache_dir / "CNPM" / digest
    assert (root / "page_0001.json.gz").is_file() and not list(root.glob("*.tmp"))
    assert not cache.load_ocr_page_layout("CNPM", "b"*64, 1)
    with monkeypatch.context() as m:
        m.setattr(cache, "OCR_LAYOUT_VERSION", 2)
        assert not cache.load_ocr_page_layout("CNPM", digest, 1)
    cache.rename_course_ocr_cache("CNPM", "NEW")
    assert cache.load_ocr_page_layout("NEW", digest, 1)
    assert cache.prune_unused_course_ocr_caches("NEW", {digest}) == 0
    assert cache.prune_unused_course_ocr_caches("NEW", set()) == 1
    cache.delete_course_ocr_cache("NEW")
    assert not (root.parent.parent / "NEW").exists()


def test_permissions(monkeypatch):
    monkeypatch.setattr(rag_access, "require_bearer_header", _require_bearer)
    monkeypatch.setattr(rag_access, "require_ai_access", _authorize)
    rag_access.clear_ai_access_cache()
    def deny(url, **kwargs):
        assert kwargs["params"] == {"operation": "read", "course": "CNPM"}
        return SimpleNamespace(status_code=403, raise_for_status=lambda: None)
    monkeypatch.setattr(rag_access.requests, "get", deny)
    client = TestClient(app)
    assert client.get(url).status_code == 401
    assert client.get(url, headers={"Authorization": "Bearer test"}).status_code == 403


def test_lazy(folder, monkeypatch):
    (folder / "scan.pdf").write_bytes(b"scan")
    (folder / "scan.txt").write_text("hello")
    calls = []
    def recognize(path, page):
        calls.append(page)
        if page == 2:
            raise IndexError
        if page == 3:
            raise RuntimeError
        return layout
    monkeypatch.setattr(rag_documents, "ocr_single_pdf_page_layout", recognize)
    client = TestClient(app)
    assert client.get(url).json()["cached"] is False
    assert client.get(url).json()["cached"] is True
    assert calls == [1]
    assert client.get(url.replace(".pdf", ".txt")).status_code == 400
    for page, status in [(0, 422), (2, 422), (3, 503)]:
        assert client.get(url[:-1] + str(page)).status_code == status


def test_index_scan(folder, monkeypatch):
    fitz = pytest.importorskip("fitz")
    path = folder / "scan.pdf"
    with fitz.open() as doc:
        doc.new_page().set_rotation(90)
        doc.save(path)
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    collection = chromadb.EphemeralClient().get_or_create_collection("ocr_test")
    monkeypatch.setattr(store, "get_chroma_collection", lambda provider: collection)
    monkeypatch.setattr(store, "embed_texts", lambda texts, **kwargs: [[1., 0.] for _ in texts])
    monkeypatch.setattr(pdf, "_resolve_tesseract_runtime", lambda: ("ocr", [], "vie"))
    calls = []
    def run(args, **kwargs):
        calls.append(args[-1])
        return SimpleNamespace(stdout=header + "".join(
            f"5\t1\t1\t1\t20\t10\t12\t20\t98\t{word}\n"
            for word in "Kiểm thử phần mềm xác minh yêu cầu của hệ thống từ đặc tả kỹ thuật.".split()))
    monkeypatch.setattr(pdf, "subprocess", SimpleNamespace(run=run, SubprocessError=Exception))
    assert indexer.index_documents("CNPM", embedding_provider="local")["status"] == "ready"
    assert calls == ["tsv"]
    assert cache.load_ocr_page_layout("CNPM", sha, 1)["rotation"] == 90
    path.unlink()
    indexer.index_documents("CNPM", embedding_provider="local")
    assert not cache.load_ocr_page_layout("CNPM", sha, 1)


def test_real_lazy_scan(folder, monkeypatch):
    data = Path(__file__).resolve().parents[1] / "data" / "tessdata"
    font = Path("C:/Windows/Fonts/arial.ttf")
    vietnamese = font.exists() and (data / "vie.traineddata").exists()
    if vietnamese:
        monkeypatch.setenv("TESSDATA_PREFIX", str(data))
    fitz = pytest.importorskip("fitz")
    try:
        pdf._resolve_tesseract_runtime()
    except RuntimeError:
        pytest.skip("Tesseract unavailable")
    with fitz.open() as doc:
        page = doc.new_page()
        if vietnamese:
            page.insert_font(fontname="arial", fontfile=str(font))
        for i in range(4):
            page.insert_text((40, 70 + 40*i),
                             "Kiểm thử phần mềm và lập trình" if vietnamese else "Software engineering and testing",
                             fontname="arial" if vietnamese else "helv", fontsize=22)
        image = page.get_pixmap().tobytes()
    with fitz.open() as doc:
        page = doc.new_page()
        page.insert_image(page.rect, stream=image)
        doc.save(folder / "scan.pdf")
    client = TestClient(app)
    data = client.get(url).json()
    assert len(data["words"]) >= 4
    if vietnamese:
        assert "vie" in data["language"]
        assert "phần mềm" in " ".join(word["text"] for word in data["words"])
    assert client.get(url).json()["cached"]
    assert client.get(url[:-1] + "2").status_code == 422
