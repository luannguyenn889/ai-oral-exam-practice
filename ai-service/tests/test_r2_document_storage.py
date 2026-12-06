"""Kiểm thử toàn diện cho lớp lưu trữ tài liệu giáo trình Cloudflare R2 + Local Read-Through Cache."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import io
from pathlib import Path
import shutil
from typing import Any
import urllib.parse

from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.services.rag import document_storage as ds
from app.services.rag.document_storage import (
    LocalDocumentStorage,
    R2DocumentStorage,
    reset_document_storage,
)


class _FakeS3Error(Exception):
    def __init__(self, code: str = "404", status: int = 404) -> None:
        super().__init__(code)
        self.response = {
            "Error": {"Code": code},
            "ResponseMetadata": {"HTTPStatusCode": status},
        }


class FakeR2S3Client:
    """Giả lập S3 API của Cloudflare R2 trong bộ nhớ để kiểm thử độc lập không cần mạng."""

    def __init__(self, page_size: int = 2) -> None:
        self.objects: dict[tuple[str, str], dict[str, Any]] = {}
        self.page_size = page_size
        self.get_object_calls = 0
        self.head_object_calls = 0
        self.put_object_calls = 0

    def put_object(
        self,
        Bucket: str,
        Key: str,
        Body: bytes,
        ContentType: str = "application/octet-stream",
        Metadata: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        self.put_object_calls += 1
        etag = hashlib.md5(Body).hexdigest()
        self.objects[(Bucket, Key)] = {
            "Body": bytes(Body),
            "ContentType": ContentType,
            "Metadata": dict(Metadata or {}),
            "ETag": f'"{etag}"',
            "Size": len(Body),
            "LastModified": datetime.now(timezone.utc),
        }
        return {"ETag": f'"{etag}"'}

    def head_object(self, Bucket: str, Key: str) -> dict[str, Any]:
        self.head_object_calls += 1
        item = self.objects.get((Bucket, Key))
        if item is None:
            raise _FakeS3Error("404", 404)
        return {
            "ContentLength": item["Size"],
            "ContentType": item["ContentType"],
            "Metadata": dict(item["Metadata"]),
            "ETag": item["ETag"],
            "LastModified": item["LastModified"],
        }

    def get_object(self, Bucket: str, Key: str) -> dict[str, Any]:
        self.get_object_calls += 1
        item = self.objects.get((Bucket, Key))
        if item is None:
            raise _FakeS3Error("NoSuchKey", 404)
        return {
            "Body": io.BytesIO(item["Body"]),
            "ContentLength": item["Size"],
            "ContentType": item["ContentType"],
            "Metadata": dict(item["Metadata"]),
            "ETag": item["ETag"],
            "LastModified": item["LastModified"],
        }

    def list_objects_v2(
        self,
        Bucket: str,
        Prefix: str = "",
        ContinuationToken: str | None = None,
    ) -> dict[str, Any]:
        matching = sorted(
            (key, val)
            for (bucket, key), val in self.objects.items()
            if bucket == Bucket and key.startswith(Prefix)
        )
        start = int(ContinuationToken) if ContinuationToken else 0
        chunk = matching[start : start + self.page_size]
        next_idx = start + len(chunk)
        is_truncated = next_idx < len(matching)
        resp: dict[str, Any] = {
            "Contents": [
                {
                    "Key": key,
                    "Size": val["Size"],
                    "ETag": val["ETag"],
                    "LastModified": val["LastModified"],
                }
                for key, val in chunk
            ],
            "IsTruncated": is_truncated,
        }
        if is_truncated:
            resp["NextContinuationToken"] = str(next_idx)
        return resp

    def delete_object(self, Bucket: str, Key: str) -> dict[str, Any]:
        self.objects.pop((Bucket, Key), None)
        return {}

    def delete_objects(self, Bucket: str, Delete: dict[str, Any]) -> dict[str, Any]:
        for entry in Delete.get("Objects", []):
            self.objects.pop((Bucket, entry["Key"]), None)
        return {}

    def copy_object(self, Bucket: str, Key: str, CopySource: str) -> dict[str, Any]:
        decoded = urllib.parse.unquote(CopySource)
        src_bucket, src_key = decoded.split("/", 1)
        src = self.objects.get((src_bucket, src_key))
        if src is None:
            raise _FakeS3Error("NoSuchKey", 404)
        self.objects[(Bucket, Key)] = {
            **src,
            "Metadata": dict(src["Metadata"]),
            "LastModified": datetime.now(timezone.utc),
        }
        return {"CopyObjectResult": {"ETag": src["ETag"]}}

    def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: dict[str, Any],
        ExpiresIn: int = 3600,
    ) -> str:
        bucket = Params["Bucket"]
        key = urllib.parse.quote(Params["Key"], safe="/")
        disp = urllib.parse.quote(Params.get("ResponseContentDisposition", ""))
        return f"https://fake-account.r2.cloudflarestorage.com/{bucket}/{key}?X-Amz-Expires={ExpiresIn}&disp={disp}"


@pytest.fixture()
def r2_storage(tmp_path: Path):
    fake_client = FakeR2S3Client(page_size=2)
    storage = R2DocumentStorage(
        account_id="fake-account",
        access_key_id="fake-key",
        secret_access_key="fake-secret",
        bucket="oral-exam-bucket",
        documents_prefix="oral-exam-documents",
        presign_minutes=30,
        cache_root=tmp_path / "r2_cache",
        s3_client=fake_client,
    )
    reset_document_storage(storage)
    try:
        yield storage, fake_client
    finally:
        reset_document_storage(None)


def test_r2_put_list_cache_hit_miss_and_stale(r2_storage):
    storage, fake_client = r2_storage

    # 1. Put document (write-through cache)
    doc = storage.put_document("cnpm", "Chương 1.txt", "Nội dung chương 1".encode("utf-8"))
    assert doc.storage_backend == "r2"
    assert doc.object_key == "oral-exam-documents/CNPM/Chương 1.txt"
    assert doc.sha256 == hashlib.sha256("Nội dung chương 1".encode("utf-8")).hexdigest()

    # Cache hit: không gọi get_object
    local_path = storage.ensure_local_file("CNPM", "Chương 1.txt", doc=doc)
    assert local_path.read_text(encoding="utf-8") == "Nội dung chương 1"
    assert fake_client.get_object_calls == 0

    # 2. Wipe local cache -> cache miss -> tự kéo từ R2
    shutil.rmtree(storage.cache_root)
    local_path_2 = storage.ensure_local_file("CNPM", "Chương 1.txt")
    assert local_path_2.read_text(encoding="utf-8") == "Nội dung chương 1"
    assert fake_client.get_object_calls == 1

    # Lần gọi tiếp theo lại là cache hit
    storage.ensure_local_file("CNPM", "Chương 1.txt")
    assert fake_client.get_object_calls == 1

    # 3. Thay đổi trực tiếp trên R2 (etag mới) -> cache stale -> tải lại bản mới
    fake_client.put_object(
        Bucket="oral-exam-bucket",
        Key="oral-exam-documents/CNPM/Chương 1.txt",
        Body="Nội dung bản mới v2".encode("utf-8"),
        Metadata={"sha256": hashlib.sha256("Nội dung bản mới v2".encode("utf-8")).hexdigest()},
    )
    local_path_3 = storage.ensure_local_file("CNPM", "Chương 1.txt")
    assert local_path_3.read_text(encoding="utf-8") == "Nội dung bản mới v2"
    assert fake_client.get_object_calls == 2

    # 4. List documents với phân trang và bỏ qua file tạm ~$ / đuôi không hỗ trợ
    storage.put_document("CNPM", "slide.pptx", b"fake-pptx")
    storage.put_document("CNPM", "book.pdf", b"%PDF-1.4")
    fake_client.put_object(
        Bucket="oral-exam-bucket",
        Key="oral-exam-documents/CNPM/~$temp.docx",
        Body=b"temp",
    )
    fake_client.put_object(
        Bucket="oral-exam-bucket",
        Key="oral-exam-documents/CNPM/image.png",
        Body=b"png",
    )
    listed = storage.list_documents("cnpm")
    assert [d.relative_path for d in listed] == ["Chương 1.txt", "book.pdf", "slide.pptx"]


def test_r2_move_delete_and_presigned_url(r2_storage):
    storage, fake_client = r2_storage

    storage.put_document("OLD_CODE", "Giáo trình Việt.txt", "Xin chào".encode("utf-8"))
    storage.put_document("OLD_CODE", "bai2.txt", "Bài 2".encode("utf-8"))

    moved = storage.move_course_documents("OLD_CODE", "NEW_CODE")
    assert moved == 2
    assert storage.list_documents("OLD_CODE") == []
    assert [d.relative_path for d in storage.list_documents("NEW_CODE")] == [
        "Giáo trình Việt.txt",
        "bai2.txt",
    ]

    presigned = storage.create_presigned_get_url("NEW_CODE", "Giáo trình Việt.txt", inline=True)
    assert presigned is not None
    assert "oral-exam-bucket/oral-exam-documents/NEW_CODE/" in presigned

    assert storage.delete_document("NEW_CODE", "bai2.txt") is True
    assert [d.relative_path for d in storage.list_documents("NEW_CODE")] == ["Giáo trình Việt.txt"]

    deleted_count = storage.delete_course_documents("NEW_CODE")
    assert deleted_count == 1
    assert storage.list_documents("NEW_CODE") == []


def test_rag_documents_router_with_r2_primary(r2_storage, monkeypatch):
    storage, fake_client = r2_storage
    client = TestClient(app)

    # 1. Upload file-only lên R2
    res = client.post(
        "/ai/rag/upload/file",
        data={"course_id": "IT9999"},
        files={"file": ("tailieu.txt", "Kỹ nghệ phần mềm là ngành kỹ thuật.".encode("utf-8"), "text/plain")},
    )
    assert res.status_code == 200
    payload = res.json()
    assert payload["storage_backend"] == "r2"
    assert payload["object_key"] == "oral-exam-documents/IT9999/tailieu.txt"

    # 2. Xóa sạch local cache -> preview & download vẫn tự kéo từ R2
    shutil.rmtree(storage.cache_root)
    preview_res = client.get("/ai/rag/documents/IT9999/tailieu.txt/preview")
    assert preview_res.status_code == 200
    assert "Kỹ nghệ phần mềm" in preview_res.json()["content"]
    assert fake_client.get_object_calls == 1

    # 3. Download mặc định trả từ cache (status 200, không lỗi CORS)
    dl_res = client.get("/ai/rag/documents/IT9999/tailieu.txt")
    assert dl_res.status_code == 200
    assert "Kỹ nghệ phần mềm" in dl_res.text

    # 4. Download với redirect=true trả 307 sang R2 Presigned URL
    redir_res = client.get("/ai/rag/documents/IT9999/tailieu.txt?redirect=true", follow_redirects=False)
    assert redir_res.status_code == 307
    assert "r2.cloudflarestorage.com" in redir_res.headers["location"]

    # 5. Endpoint /presigned-url trả URL ký sẵn
    presign_res = client.get("/ai/rag/documents/IT9999/tailieu.txt/presigned-url")
    assert presign_res.status_code == 200
    presign_body = presign_res.json()
    assert presign_body["is_presigned"] is True
    assert presign_body["storage_backend"] == "r2"
    assert "r2.cloudflarestorage.com" in presign_body["url"]

    # 6. Delete xóa trên R2
    monkeypatch.setattr(
        "app.services.rag_service.index_documents",
        lambda course_id, force_reindex=False: {
            "course_id": course_id,
            "status": "empty",
            "total_files": 0,
            "added_or_updated_chunks": 0,
            "removed_chunks": 0,
            "total_chunks": 0,
            "embedding_model": "mock",
            "chunking_strategy": "recursive",
            "warnings": [],
        },
    )
    del_res = client.delete("/ai/rag/documents/IT9999/tailieu.txt")
    assert del_res.status_code == 200
    assert storage.stat_document("IT9999", "tailieu.txt") is None


def test_local_fallback_when_r2_not_configured(monkeypatch):
    reset_document_storage(None)
    monkeypatch.setattr(ds.settings, "document_storage_mode", "auto")
    monkeypatch.setattr(ds.settings, "r2_account_id", "")
    monkeypatch.setattr(ds.settings, "r2_bucket", "")

    storage = ds.get_document_storage()
    assert isinstance(storage, LocalDocumentStorage)
    assert storage.backend_name == "local"
    reset_document_storage(None)
