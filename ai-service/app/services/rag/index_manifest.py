"""Published document generations for each course and embedding collection."""

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from app.config import settings
from app.services.rag.embeddings import normalize_course_id


def _manifest_path(course_id: str, collection_name: str) -> Path:
    return settings.resolved_chroma_db_dir / "manifests" / collection_name / f"{normalize_course_id(course_id)}.json"


def active_generations(course_id: str, collection_name: str) -> dict[str, str | None]:
    path = _manifest_path(course_id, collection_name)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def publish_generations(course_id: str, collection_name: str, generations: dict[str, str | None]) -> None:
    path = _manifest_path(course_id, collection_name)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        temporary_path = Path(handle.name)
        try:
            json.dump(generations, handle, ensure_ascii=False)
            handle.flush()
            os.fsync(handle.fileno())
        except BaseException:
            handle.close()
            temporary_path.unlink(missing_ok=True)
            raise
    try:
        os.replace(temporary_path, path)
    finally:
        temporary_path.unlink(missing_ok=True)


def active_where(course_id: str, collection_name: str, sources: set[str] | None = None) -> dict[str, Any]:
    generations = active_generations(course_id, collection_name)
    course_filter: dict[str, Any] = {"course_id": course_id}
    if generations:
        legacy = {"$and": [course_filter, {"source": {"$nin": list(generations)}}]}
        current = [value for value in generations.values() if value is not None]
        course_filter = {"$or": [legacy, {"course_id": {"$in": current}}]} if current else legacy
    if sources:
        return {"$and": [course_filter, {"source": {"$in": sorted(sources)}}]}
    return course_filter
