"""Implementation lưu trữ tài liệu giáo trình chính trên Cloudflare R2 (S3-compatible) kèm bộ đệm đĩa cục bộ."""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import threading
import urllib.parse
from typing import Any, Literal, Optional

from app.config import settings
from app.services.rag.storage.base import (
    DOCUMENT_MEDIA_TYPES,
    DocumentStorage,
    StoredDocument,
    compute_sha256_bytes,
    is_supported_document,
    normalize_relative_path,
    sanitize_course_key,
    trim_slashes,
)


class R2DocumentStorage(DocumentStorage):
    """Lưu trữ tài liệu giáo trình chính trên Cloudflare R2 kèm local read-through/write-through cache."""

    backend_name: Literal["r2", "local"] = "r2"

    def __init__(
        self,
        account_id: str,
        access_key_id: str,
        secret_access_key: str,
        bucket: str,
        documents_prefix: str = "oral-exam-documents",
        presign_minutes: int = 60,
        cache_root: Optional[Path] = None,
        s3_client: Optional[Any] = None,
    ) -> None:
        self.account_id = (account_id or "").strip()
        self.bucket = (bucket or "").strip()
        self.prefix = trim_slashes(documents_prefix or "oral-exam-documents")
        self.presign_seconds = max(60, int(presign_minutes or 60) * 60)
        self.cache_root = (cache_root or settings.resolved_documents_cache_dir).resolve()
        self.cache_root.mkdir(parents=True, exist_ok=True)
        self._file_locks_guard = threading.Lock()
        self._file_locks: dict[str, threading.Lock] = {}

        if s3_client is not None:
            self.s3_client = s3_client
        else:
            self.s3_client = self._build_s3_client(
                account_id=self.account_id,
                access_key_id=(access_key_id or "").strip(),
                secret_access_key=(secret_access_key or "").strip(),
            )

    @staticmethod
    def _build_s3_client(account_id: str, access_key_id: str, secret_access_key: str) -> Any:
        try:
            import boto3
            from botocore.config import Config
        except ImportError as exc:
            raise RuntimeError(
                "Thiếu thư viện `boto3` để kết nối Cloudflare R2. Hãy cài đặt bằng `pip install boto3`."
            ) from exc

        endpoint_url = f"https://{account_id}.r2.cloudflarestorage.com"
        return boto3.client(
            "s3",
            endpoint_url=endpoint_url,
            aws_access_key_id=access_key_id,
            aws_secret_access_key=secret_access_key,
            region_name="auto",
            config=Config(
                signature_version="s3v4",
                s3={"addressing_style": "path"},
                retries={"max_attempts": 3, "mode": "standard"},
            ),
        )

    def _get_file_lock(self, key: str) -> threading.Lock:
        with self._file_locks_guard:
            lock = self._file_locks.get(key)
            if lock is None:
                lock = threading.Lock()
                self._file_locks[key] = lock
            return lock

    def _course_prefix(self, course_id: str) -> str:
        course_key = sanitize_course_key(course_id, uppercase_non_default=True)
        return f"{self.prefix}/{course_key}/" if self.prefix else f"{course_key}/"

    def _object_key(self, course_id: str, relative_path: str) -> tuple[str, str, str]:
        course_key = sanitize_course_key(course_id, uppercase_non_default=True)
        norm_rel = normalize_relative_path(relative_path)
        return course_key, norm_rel, f"{self._course_prefix(course_key)}{norm_rel}"

    def _cache_paths(self, course_id: str, relative_path: str) -> tuple[Path, Path]:
        course_key = sanitize_course_key(course_id, uppercase_non_default=True)
        norm_rel = normalize_relative_path(relative_path)
        course_cache_dir = (self.cache_root / course_key).resolve()
        file_path = (course_cache_dir / Path(*norm_rel.split("/"))).resolve()
        try:
            file_path.relative_to(course_cache_dir)
        except ValueError as exc:
            raise ValueError("Đường dẫn bộ đệm vượt ra ngoài phạm vi học phần.") from exc
        meta_path = file_path.with_name(f"{file_path.name}.r2meta.json")
        return file_path, meta_path

    def _write_cache_atomic(
        self,
        file_path: Path,
        meta_path: Path,
        content_bytes: Optional[bytes],
        body_stream: Optional[Any],
        meta: dict[str, Any],
    ) -> None:
        file_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_file = file_path.with_name(f".tmp_{os.getpid()}_{threading.get_ident()}_{file_path.name}")
        tmp_meta = meta_path.with_name(f".tmp_{os.getpid()}_{threading.get_ident()}_{meta_path.name}")
        try:
            with open(tmp_file, "wb") as handle:
                if content_bytes is not None:
                    handle.write(content_bytes)
                elif body_stream is not None:
                    while True:
                        chunk = body_stream.read(1024 * 1024)
                        if not chunk:
                            break
                        handle.write(chunk)
            os.replace(tmp_file, file_path)
            with open(tmp_meta, "w", encoding="utf-8") as meta_handle:
                json.dump(meta, meta_handle, ensure_ascii=False)
            os.replace(tmp_meta, meta_path)
        except Exception:
            tmp_file.unlink(missing_ok=True)
            tmp_meta.unlink(missing_ok=True)
            raise

    @staticmethod
    def _read_cache_meta(meta_path: Path) -> Optional[dict[str, Any]]:
        if not meta_path.is_file():
            return None
        try:
            return json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception:
            return None

    @staticmethod
    def _clean_etag(raw_etag: Any) -> str:
        return str(raw_etag or "").strip().strip('"')

    @staticmethod
    def _is_not_found_error(exc: Exception) -> bool:
        response = getattr(exc, "response", None)
        if isinstance(response, dict):
            code = str(response.get("Error", {}).get("Code", ""))
            status = response.get("ResponseMetadata", {}).get("HTTPStatusCode")
            if code in {"404", "NoSuchKey", "NotFound"} or status == 404:
                return True
        return isinstance(exc, FileNotFoundError)

    def _list_all_objects(self, prefix: str) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        continuation_token: Optional[str] = None
        while True:
            kwargs: dict[str, Any] = {"Bucket": self.bucket, "Prefix": prefix}
            if continuation_token:
                kwargs["ContinuationToken"] = continuation_token
            resp = self.s3_client.list_objects_v2(**kwargs)
            results.extend(resp.get("Contents") or [])
            if not resp.get("IsTruncated"):
                break
            continuation_token = resp.get("NextContinuationToken")
            if not continuation_token:
                break
        return results

    def put_document(
        self,
        course_id: str,
        relative_path: str,
        content: bytes,
        content_type: Optional[str] = None,
    ) -> StoredDocument:
        course_key, norm_rel, key = self._object_key(course_id, relative_path)
        ext = Path(norm_rel).suffix.lower()
        resolved_content_type = (
            content_type
            or DOCUMENT_MEDIA_TYPES.get(ext)
            or "application/octet-stream"
        )
        digest = compute_sha256_bytes(content)

        resp = self.s3_client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=content,
            ContentType=resolved_content_type,
            Metadata={"sha256": digest, "course_id": course_key},
        )
        etag = self._clean_etag(resp.get("ETag")) or digest

        file_path, meta_path = self._cache_paths(course_key, norm_rel)
        with self._get_file_lock(key):
            self._write_cache_atomic(
                file_path=file_path,
                meta_path=meta_path,
                content_bytes=content,
                body_stream=None,
                meta={
                    "object_key": key,
                    "etag": etag,
                    "sha256": digest,
                    "size_bytes": len(content),
                },
            )

        return StoredDocument(
            course_id=course_key,
            relative_path=norm_rel,
            size_bytes=len(content),
            etag=etag,
            sha256=digest,
            last_modified=file_path.stat().st_mtime if file_path.is_file() else None,
            storage_backend="r2",
            object_key=key,
        )

    def list_documents(self, course_id: str) -> list[StoredDocument]:
        course_key = sanitize_course_key(course_id, uppercase_non_default=True)
        prefix = self._course_prefix(course_key)
        docs: list[StoredDocument] = []
        for obj in self._list_all_objects(prefix):
            key = str(obj.get("Key") or "")
            if not key.startswith(prefix):
                continue
            rel = key[len(prefix) :]
            if not rel or rel.endswith("/") or not is_supported_document(rel):
                continue
            last_mod = obj.get("LastModified")
            last_mod_ts = last_mod.timestamp() if hasattr(last_mod, "timestamp") else None
            docs.append(
                StoredDocument(
                    course_id=course_key,
                    relative_path=rel,
                    size_bytes=int(obj.get("Size") or 0),
                    etag=self._clean_etag(obj.get("ETag")),
                    sha256=None,
                    last_modified=last_mod_ts,
                    storage_backend="r2",
                    object_key=key,
                )
            )
        return sorted(docs, key=lambda item: item.relative_path)

    def stat_document(self, course_id: str, relative_path: str) -> Optional[StoredDocument]:
        course_key, norm_rel, key = self._object_key(course_id, relative_path)
        try:
            resp = self.s3_client.head_object(Bucket=self.bucket, Key=key)
        except Exception as exc:
            if self._is_not_found_error(exc):
                return None
            raise

        metadata = resp.get("Metadata") or {}
        sha256_val = metadata.get("sha256") or metadata.get("SHA256")
        last_mod = resp.get("LastModified")
        last_mod_ts = last_mod.timestamp() if hasattr(last_mod, "timestamp") else None
        return StoredDocument(
            course_id=course_key,
            relative_path=norm_rel,
            size_bytes=int(resp.get("ContentLength") or 0),
            etag=self._clean_etag(resp.get("ETag")),
            sha256=str(sha256_val).strip() if sha256_val else None,
            last_modified=last_mod_ts,
            storage_backend="r2",
            object_key=key,
        )

    def ensure_local_file(
        self,
        course_id: str,
        relative_path: str,
        doc: Optional[StoredDocument] = None,
    ) -> Path:
        course_key, norm_rel, key = self._object_key(course_id, relative_path)
        remote_doc = doc if doc is not None else self.stat_document(course_key, norm_rel)
        if remote_doc is None:
            raise FileNotFoundError(f"Không tìm thấy tài liệu trên Cloudflare R2: {norm_rel}")

        file_path, meta_path = self._cache_paths(course_key, norm_rel)

        def _cache_matches() -> bool:
            if not file_path.is_file():
                return False
            cached_meta = self._read_cache_meta(meta_path)
            if not cached_meta:
                return False
            if remote_doc.etag and cached_meta.get("etag") != remote_doc.etag:
                return False
            if remote_doc.sha256 and cached_meta.get("sha256") and cached_meta.get("sha256") != remote_doc.sha256:
                return False
            if remote_doc.size_bytes and file_path.stat().st_size != remote_doc.size_bytes:
                return False
            return True

        if _cache_matches():
            return file_path

        with self._get_file_lock(key):
            if _cache_matches():
                return file_path

            try:
                resp = self.s3_client.get_object(Bucket=self.bucket, Key=key)
            except Exception as exc:
                if self._is_not_found_error(exc):
                    raise FileNotFoundError(f"Không tìm thấy tài liệu trên Cloudflare R2: {norm_rel}") from exc
                raise

            body = resp["Body"]
            try:
                etag = self._clean_etag(resp.get("ETag")) or remote_doc.etag
                metadata = resp.get("Metadata") or {}
                sha256_val = metadata.get("sha256") or remote_doc.sha256
                self._write_cache_atomic(
                    file_path=file_path,
                    meta_path=meta_path,
                    content_bytes=None,
                    body_stream=body,
                    meta={
                        "object_key": key,
                        "etag": etag,
                        "sha256": sha256_val,
                        "size_bytes": int(resp.get("ContentLength") or remote_doc.size_bytes or 0),
                    },
                )
            finally:
                if hasattr(body, "close"):
                    body.close()

        return file_path

    def delete_document(self, course_id: str, relative_path: str) -> bool:
        course_key, norm_rel, key = self._object_key(course_id, relative_path)
        existed = self.stat_document(course_key, norm_rel) is not None
        if existed:
            self.s3_client.delete_object(Bucket=self.bucket, Key=key)
        file_path, meta_path = self._cache_paths(course_key, norm_rel)
        with self._get_file_lock(key):
            file_path.unlink(missing_ok=True)
            meta_path.unlink(missing_ok=True)
        return existed

    def _batch_delete_keys(self, keys: list[str]) -> int:
        deleted = 0
        for start in range(0, len(keys), 1000):
            batch = keys[start : start + 1000]
            if not batch:
                continue
            self.s3_client.delete_objects(
                Bucket=self.bucket,
                Delete={"Objects": [{"Key": k} for k in batch], "Quiet": True},
            )
            deleted += len(batch)
        return deleted

    def move_course_documents(self, old_course_id: str, new_course_id: str) -> int:
        old_key = sanitize_course_key(old_course_id, uppercase_non_default=True)
        new_key = sanitize_course_key(new_course_id, uppercase_non_default=True)
        if old_key == new_key:
            return 0

        old_prefix = self._course_prefix(old_key)
        new_prefix = self._course_prefix(new_key)
        old_objects = self._list_all_objects(old_prefix)
        if not old_objects:
            shutil.rmtree(self.cache_root / old_key, ignore_errors=True)
            return 0

        existing_new_keys = {str(obj.get("Key") or "") for obj in self._list_all_objects(new_prefix)}
        moved_files = 0
        keys_to_delete: list[str] = []

        for obj in old_objects:
            src_key = str(obj.get("Key") or "")
            if not src_key.startswith(old_prefix):
                continue
            rel = src_key[len(old_prefix) :]
            if not rel or rel.endswith("/"):
                keys_to_delete.append(src_key)
                continue
            dst_key = f"{new_prefix}{rel}"
            if dst_key not in existing_new_keys:
                encoded_source = f"{self.bucket}/{urllib.parse.quote(src_key, safe='/')}"
                self.s3_client.copy_object(
                    Bucket=self.bucket,
                    Key=dst_key,
                    CopySource=encoded_source,
                )
                moved_files += 1
            keys_to_delete.append(src_key)

        if keys_to_delete:
            self._batch_delete_keys(keys_to_delete)

        shutil.rmtree(self.cache_root / old_key, ignore_errors=True)
        return moved_files

    def delete_course_documents(self, course_id: str) -> int:
        course_key = sanitize_course_key(course_id, uppercase_non_default=True)
        prefix = self._course_prefix(course_key)
        objects = self._list_all_objects(prefix)
        keys = [str(obj.get("Key") or "") for obj in objects if obj.get("Key")]
        deleted = self._batch_delete_keys(keys) if keys else 0
        shutil.rmtree(self.cache_root / course_key, ignore_errors=True)
        return deleted

    def create_presigned_get_url(
        self,
        course_id: str,
        relative_path: str,
        inline: bool = True,
        expires_minutes: Optional[int] = None,
    ) -> Optional[str]:
        _, norm_rel, key = self._object_key(course_id, relative_path)
        ext = Path(norm_rel).suffix.lower()
        media_type = DOCUMENT_MEDIA_TYPES.get(ext, "application/octet-stream")
        disposition_type = "inline" if inline else "attachment"
        encoded_name = urllib.parse.quote(Path(norm_rel).name)
        expires = (
            max(60, int(expires_minutes) * 60)
            if expires_minutes is not None
            else self.presign_seconds
        )
        return str(
            self.s3_client.generate_presigned_url(
                ClientMethod="get_object",
                Params={
                    "Bucket": self.bucket,
                    "Key": key,
                    "ResponseContentType": media_type,
                    "ResponseContentDisposition": f"{disposition_type}; filename*=UTF-8''{encoded_name}",
                },
                ExpiresIn=expires,
            )
        )
