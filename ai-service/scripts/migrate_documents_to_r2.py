"""Script chuyển đổi (migration) tài liệu giáo trình RAG từ ổ đĩa cục bộ lên Cloudflare R2.

Cách chạy (từ thư mục gốc dự án hoặc thư mục ai-service):
    python ai-service/scripts/migrate_documents_to_r2.py --dry-run
    python ai-service/scripts/migrate_documents_to_r2.py --verify
    python ai-service/scripts/migrate_documents_to_r2.py --verify --prune-local
"""

from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path
import sys

AI_SERVICE_ROOT = Path(__file__).resolve().parent.parent
if str(AI_SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_SERVICE_ROOT))

from app.config import settings
from app.services.rag.document_storage import (
    ALLOWED_DOCUMENT_EXTENSIONS,
    DOCUMENT_MEDIA_TYPES,
    R2DocumentStorage,
    sanitize_course_key,
)


def _sha256_file(path: Path) -> str:
    hasher = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _iter_local_course_documents(documents_root: Path, course_filter: str | None = None) -> list[tuple[str, str, Path]]:
    items: list[tuple[str, str, Path]] = []
    if not documents_root.exists():
        return items

    target_filter = sanitize_course_key(course_filter) if course_filter else None
    for course_dir in sorted(documents_root.iterdir()):
        if not course_dir.is_dir():
            continue
        course_key = sanitize_course_key(course_dir.name)
        if target_filter and course_key != target_filter:
            continue
        for file_path in sorted(course_dir.rglob("*")):
            if not file_path.is_file():
                continue
            if file_path.name.startswith("~$") or file_path.name.endswith(".r2meta.json"):
                continue
            if file_path.suffix.lower() not in ALLOWED_DOCUMENT_EXTENSIONS:
                continue
            rel = os.path.relpath(str(file_path), str(course_dir)).replace("\\", "/")
            items.append((course_key, rel, file_path))
    return items


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Di chuyển tài liệu giáo trình RAG từ data/documents lên Cloudflare R2."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Chỉ liệt kê danh sách tài liệu sẽ đẩy lên R2 mà không thực hiện ghi.",
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Đối chiếu lại dung lượng và SHA-256 trên R2 sau khi tải lên.",
    )
    parser.add_argument(
        "--prune-local",
        action="store_true",
        help="Xóa file cục bộ sau khi đã xác minh khớp 100%% trên Cloudflare R2 (tự động bật --verify).",
    )
    parser.add_argument(
        "--course",
        type=str,
        default=None,
        help="Chỉ migrate riêng 1 mã học phần (VD: CNPM).",
    )
    args = parser.parse_args()

    if args.prune_local and not args.dry_run:
        args.verify = True

    documents_root = settings.resolved_documents_dir
    entries = _iter_local_course_documents(documents_root, course_filter=args.course)

    print(f"[MIGRATE-R2] Thư mục nguồn: {documents_root}")
    print(f"[MIGRATE-R2] Tìm thấy {len(entries)} tài liệu hợp lệ.")
    if not entries:
        return 0

    if args.dry_run:
        prefix = (settings.r2_documents_prefix or "oral-exam-documents").strip("/")
        for course_key, rel, file_path in entries:
            size_mb = file_path.stat().st_size / (1024 * 1024)
            target_key = f"{prefix}/{course_key}/{rel}" if prefix else f"{course_key}/{rel}"
            print(f"  [DRY-RUN] {file_path} ({size_mb:.2f} MB) -> r2://{settings.r2_bucket or '<R2_BUCKET>'}/{target_key}")
        return 0

    if not settings.is_r2_configured:
        print(
            "[MIGRATE-R2] LỖI: Chưa cấu hình đủ R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_BUCKET.",
            file=sys.stderr,
        )
        return 1

    storage = R2DocumentStorage(
        account_id=settings.r2_account_id,
        access_key_id=settings.r2_access_key_id,
        secret_access_key=settings.r2_secret_access_key,
        bucket=settings.r2_bucket,
        documents_prefix=settings.r2_documents_prefix,
        presign_minutes=settings.r2_presign_minutes,
        cache_root=settings.resolved_documents_cache_dir,
    )

    uploaded = 0
    skipped = 0
    verified = 0
    pruned = 0
    failed = 0

    for course_key, rel, file_path in entries:
        try:
            local_size = file_path.stat().st_size
            local_sha256 = _sha256_file(file_path)
            existing = storage.stat_document(course_key, rel)

            if (
                existing is not None
                and existing.size_bytes == local_size
                and existing.sha256 == local_sha256
            ):
                print(f"  [SKIP] Đã khớp trên R2: {course_key}/{rel}")
                skipped += 1
            else:
                content = file_path.read_bytes()
                ext = file_path.suffix.lower()
                content_type = DOCUMENT_MEDIA_TYPES.get(ext, "application/octet-stream")
                stored = storage.put_document(
                    course_id=course_key,
                    relative_path=rel,
                    content=content,
                    content_type=content_type,
                )
                print(f"  [UPLOAD] {course_key}/{rel} ({local_size:,} bytes) -> {stored.object_key}")
                uploaded += 1

            is_verified = False
            if args.verify:
                remote = storage.stat_document(course_key, rel)
                if (
                    remote is not None
                    and remote.size_bytes == local_size
                    and remote.sha256 == local_sha256
                ):
                    verified += 1
                    is_verified = True
                else:
                    raise RuntimeError(
                        f"Xác minh R2 thất bại cho {course_key}/{rel}: "
                        f"local=({local_size}, {local_sha256}) vs remote=({getattr(remote, 'size_bytes', None)}, {getattr(remote, 'sha256', None)})"
                    )

            if args.prune_local and is_verified:
                file_path.unlink(missing_ok=True)
                pruned += 1
        except Exception as exc:
            print(f"  [ERROR] {course_key}/{rel}: {exc}", file=sys.stderr)
            failed += 1

    if args.prune_local:
        for dir_path in sorted(documents_root.rglob("*"), reverse=True):
            if dir_path.is_dir():
                try:
                    dir_path.rmdir()
                except OSError:
                    pass

    print(
        f"[MIGRATE-R2] Hoàn tất: uploaded={uploaded}, skipped={skipped}, "
        f"verified={verified}, pruned={pruned}, failed={failed}"
    )
    return 1 if failed > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
