"""Implementation lưu trữ tài liệu giáo trình trên ổ đĩa cục bộ (`data/documents/{course_id}/`)."""

from __future__ import annotations

import glob
import os
from pathlib import Path
import shutil
from typing import Literal, Optional

from app.config import settings
from app.services.rag.storage.base import (
    DocumentStorage,
    StoredDocument,
    compute_sha256_bytes,
    is_supported_document,
    normalize_relative_path,
    sanitize_course_key,
)


class LocalDocumentStorage(DocumentStorage):
    """Lưu trữ tài liệu trên ổ đĩa cục bộ `data/documents/{course_id}/` (fallback khi không bật R2)."""

    backend_name: Literal["r2", "local"] = "local"

    def _course_dir(self, course_id: str, create: bool = False) -> Path:
        if create:
            return settings.course_documents_dir(course_id).resolve()
        return settings.resolve_course_documents_dir(course_id).resolve()

    def _resolve_target_path(
        self, course_id: str, relative_path: str, create_dir: bool = False
    ) -> tuple[Path, str]:
        norm_rel = normalize_relative_path(relative_path)
        course_dir = self._course_dir(course_id, create=create_dir)
        target_path = (course_dir / Path(*norm_rel.split("/"))).resolve()
        try:
            target_path.relative_to(course_dir)
        except ValueError as exc:
            raise ValueError("Đường dẫn tài liệu vượt ra ngoài phạm vi học phần.") from exc
        return target_path, norm_rel

    def put_document(
        self,
        course_id: str,
        relative_path: str,
        content: bytes,
        content_type: Optional[str] = None,
    ) -> StoredDocument:
        target_path, norm_rel = self._resolve_target_path(course_id, relative_path, create_dir=True)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        with open(target_path, "wb") as out_file:
            out_file.write(content)
        stat = target_path.stat()
        return StoredDocument(
            course_id=sanitize_course_key(course_id, uppercase_non_default=False),
            relative_path=norm_rel,
            size_bytes=stat.st_size,
            etag=f"{stat.st_size}-{stat.st_mtime_ns}",
            sha256=compute_sha256_bytes(content),
            last_modified=stat.st_mtime,
            storage_backend="local",
            object_key=str(target_path),
        )

    def list_documents(self, course_id: str) -> list[StoredDocument]:
        course_dir = self._course_dir(course_id, create=True)
        docs: list[StoredDocument] = []
        seen: set[str] = set()
        for pattern in ("**/*.docx", "**/*.txt", "**/*.pdf", "**/*.pptx"):
            for raw_path in glob.glob(os.path.join(str(course_dir), pattern), recursive=True):
                path = Path(raw_path)
                if not path.is_file():
                    continue
                rel = os.path.relpath(str(path), str(course_dir)).replace("\\", "/")
                if not is_supported_document(rel) or rel in seen:
                    continue
                seen.add(rel)
                stat = path.stat()
                docs.append(
                    StoredDocument(
                        course_id=sanitize_course_key(course_id, uppercase_non_default=False),
                        relative_path=rel,
                        size_bytes=stat.st_size,
                        etag=f"{stat.st_size}-{stat.st_mtime_ns}",
                        sha256=None,
                        last_modified=stat.st_mtime,
                        storage_backend="local",
                        object_key=str(path),
                    )
                )
        return sorted(docs, key=lambda item: item.relative_path)

    def stat_document(self, course_id: str, relative_path: str) -> Optional[StoredDocument]:
        target_path, norm_rel = self._resolve_target_path(course_id, relative_path, create_dir=False)
        if not target_path.is_file():
            return None
        stat = target_path.stat()
        return StoredDocument(
            course_id=sanitize_course_key(course_id, uppercase_non_default=False),
            relative_path=norm_rel,
            size_bytes=stat.st_size,
            etag=f"{stat.st_size}-{stat.st_mtime_ns}",
            sha256=None,
            last_modified=stat.st_mtime,
            storage_backend="local",
            object_key=str(target_path),
        )

    def ensure_local_file(
        self,
        course_id: str,
        relative_path: str,
        doc: Optional[StoredDocument] = None,
    ) -> Path:
        target_path, _ = self._resolve_target_path(course_id, relative_path, create_dir=False)
        if not target_path.is_file():
            raise FileNotFoundError(f"Không tìm thấy tài liệu: {relative_path}")
        return target_path

    def delete_document(self, course_id: str, relative_path: str) -> bool:
        target_path, _ = self._resolve_target_path(course_id, relative_path, create_dir=False)
        if not target_path.is_file():
            return False
        target_path.unlink(missing_ok=True)
        return True

    def _migrate_dir(self, source_dir: Path, target_dir: Path) -> int:
        if not source_dir.exists() or not source_dir.is_dir():
            return 0
        if target_dir.exists():
            try:
                if os.path.samefile(source_dir, target_dir):
                    return 0
            except OSError:
                pass
        target_dir.mkdir(parents=True, exist_ok=True)
        moved_files = 0
        for item in list(source_dir.iterdir()):
            dest = target_dir / item.name
            if item.is_file():
                if dest.exists():
                    item.unlink(missing_ok=True)
                else:
                    shutil.move(str(item), str(dest))
                    moved_files += 1
            elif item.is_dir():
                moved_files += self._migrate_dir(item, dest)
        shutil.rmtree(source_dir, ignore_errors=True)
        return moved_files

    def move_course_documents(self, old_course_id: str, new_course_id: str) -> int:
        old_dir = self._course_dir(old_course_id, create=False)
        new_dir = self._course_dir(new_course_id, create=True)
        return self._migrate_dir(old_dir, new_dir)

    def delete_course_documents(self, course_id: str) -> int:
        folder = self._course_dir(course_id, create=False)
        if not folder.exists() or not folder.is_dir():
            return 0
        file_count = sum(1 for p in folder.rglob("*") if p.is_file())
        shutil.rmtree(folder, ignore_errors=True)
        return file_count

    def create_presigned_get_url(
        self,
        course_id: str,
        relative_path: str,
        inline: bool = True,
        expires_minutes: Optional[int] = None,
    ) -> Optional[str]:
        return None
