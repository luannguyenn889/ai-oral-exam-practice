"""Định nghĩa kiểu dữ liệu, hằng số, hàm tiện ích và giao diện chung cho kho lưu trữ tài liệu RAG."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
import hashlib
from pathlib import Path
from typing import Literal, Optional

ALLOWED_DOCUMENT_EXTENSIONS = frozenset({".docx", ".pdf", ".txt", ".pptx"})

DOCUMENT_MEDIA_TYPES: dict[str, str] = {
    ".pdf": "application/pdf",
    ".txt": "text/plain; charset=utf-8",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
}


@dataclass(frozen=True)
class StoredDocument:
    """Siêu dữ liệu chuẩn hóa của một tài liệu giáo trình trong kho lưu trữ."""

    course_id: str
    relative_path: str
    size_bytes: int
    etag: str
    sha256: Optional[str] = None
    last_modified: Optional[float] = None
    storage_backend: Literal["r2", "local"] = "local"
    object_key: Optional[str] = None


def normalize_relative_path(filename: str) -> str:
    """Chuẩn hóa đường dẫn tương đối của tài liệu (dùng dấu `/`, chống path traversal)."""
    raw_rel = (filename or "").replace("\\", "/").lstrip("/")
    rel_parts = [p for p in Path(raw_rel).parts if p not in ("", ".")]
    if not rel_parts or any(p == ".." for p in rel_parts):
        raise ValueError("Đường dẫn tài liệu không hợp lệ.")
    return "/".join(rel_parts)


def sanitize_course_key(course_id: str, uppercase_non_default: bool = True) -> str:
    """Chuẩn hóa khóa thư mục/prefix học phần nhất quán giữa R2 và hệ thống tệp."""
    safe_course = (
        "".join(c for c in (course_id or "default").strip() if c.isalnum() or c in ("-", "_"))
        or "default"
    )
    if safe_course.lower() == "default":
        return "default"
    return safe_course.upper() if uppercase_non_default else safe_course


def trim_slashes(value: str) -> str:
    return (value or "").strip().strip("/")


def is_supported_document(relative_path: str) -> bool:
    name = Path(relative_path).name
    if not name or name.startswith("~$") or name.endswith(".r2meta.json"):
        return False
    return Path(name).suffix.lower() in ALLOWED_DOCUMENT_EXTENSIONS


def compute_sha256_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def compute_sha256_file(path: Path) -> str:
    hasher = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


class DocumentStorage(ABC):
    """Giao diện lưu trữ tài liệu giáo trình dùng chung cho Cloudflare R2 và Local."""

    backend_name: Literal["r2", "local"]

    @abstractmethod
    def put_document(
        self,
        course_id: str,
        relative_path: str,
        content: bytes,
        content_type: Optional[str] = None,
    ) -> StoredDocument:
        """Lưu tài liệu mới hoặc ghi đè tài liệu hiện có."""

    @abstractmethod
    def list_documents(self, course_id: str) -> list[StoredDocument]:
        """Liệt kê toàn bộ tài liệu hợp lệ của một học phần."""

    @abstractmethod
    def stat_document(self, course_id: str, relative_path: str) -> Optional[StoredDocument]:
        """Lấy siêu dữ liệu của 1 tài liệu (trả về None nếu không tồn tại)."""

    @abstractmethod
    def ensure_local_file(
        self,
        course_id: str,
        relative_path: str,
        doc: Optional[StoredDocument] = None,
    ) -> Path:
        """Đảm bảo tệp tồn tại trên đĩa cục bộ (tải từ R2 về cache nếu cần) và trả về Path."""

    @abstractmethod
    def delete_document(self, course_id: str, relative_path: str) -> bool:
        """Xóa 1 tài liệu khỏi kho lưu trữ chính và dọn bộ đệm cục bộ."""

    @abstractmethod
    def move_course_documents(self, old_course_id: str, new_course_id: str) -> int:
        """Di chuyển toàn bộ tài liệu từ mã học phần cũ sang mã học phần mới."""

    @abstractmethod
    def delete_course_documents(self, course_id: str) -> int:
        """Xóa toàn bộ tài liệu thuộc một học phần."""

    @abstractmethod
    def create_presigned_get_url(
        self,
        course_id: str,
        relative_path: str,
        inline: bool = True,
        expires_minutes: Optional[int] = None,
    ) -> Optional[str]:
        """Tạo Presigned GET URL (chỉ áp dụng cho R2; Local trả về None)."""

    def get_content_sha256(
        self,
        course_id: str,
        relative_path: str,
        doc: Optional[StoredDocument] = None,
    ) -> str:
        """Trả về SHA-256 nội dung tài liệu (ưu tiên dùng metadata R2, không cần tải file nếu đã có)."""
        meta = doc if (doc is not None and doc.sha256) else self.stat_document(course_id, relative_path)
        if meta is not None and meta.sha256:
            return meta.sha256
        local_path = self.ensure_local_file(course_id, relative_path, doc=meta)
        return compute_sha256_file(local_path)
