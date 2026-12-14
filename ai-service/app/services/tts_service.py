"""Dịch vụ tổng hợp giọng nói tiếng Việt (Text-to-Speech) bằng Microsoft Edge TTS.

Nhiệm vụ:
- Cung cấp danh sách giọng đọc Neural tiếng Việt miễn phí (HoaiMyNeural, NamMinhNeural).
- Chuẩn hóa văn bản đầu vào, kiểm tra tham số giọng đọc và tốc độ đọc (`rate`).
- Cache tệp MP3 theo SHA-256 trên đĩa (`data/tts_cache`) để phản hồi tức thì khi đọc lại cùng nội dung.
"""

from __future__ import annotations

import asyncio
import hashlib
import os
from pathlib import Path
import re
import tempfile
from typing import Optional

import edge_tts

from app.config import settings

AVAILABLE_TTS_VOICES: list[dict[str, str]] = [
    {
        "id": "vi-VN-HoaiMyNeural",
        "label": "Hoài My (Nữ · Tiếng Việt)",
        "gender": "Female",
        "locale": "vi-VN",
    },
    {
        "id": "vi-VN-NamMinhNeural",
        "label": "Nam Minh (Nam · Tiếng Việt)",
        "gender": "Male",
        "locale": "vi-VN",
    },
]

_ALLOWED_VOICE_IDS: frozenset[str] = frozenset(v["id"] for v in AVAILABLE_TTS_VOICES)
_RATE_PATTERN = re.compile(r"^([+-])(\d{1,3})%$")


def resolve_tts_voice(voice: Optional[str] = None) -> str:
    """Chuẩn hóa và xác thực mã giọng đọc Edge TTS."""
    candidate = (voice or settings.default_tts_voice or "vi-VN-HoaiMyNeural").strip()
    if candidate not in _ALLOWED_VOICE_IDS:
        supported = ", ".join(sorted(_ALLOWED_VOICE_IDS))
        raise ValueError(f"Giọng đọc '{candidate}' không được hỗ trợ. Hỗ trợ: {supported}.")
    return candidate


def normalize_tts_rate(rate: Optional[str] = None) -> str:
    """Kiểm tra và chuẩn hóa tham số tốc độ đọc (từ -50% đến +100%)."""
    candidate = (rate or settings.tts_rate or "+0%").strip()
    match = _RATE_PATTERN.match(candidate)
    if not match:
        raise ValueError("Tham số tốc độ đọc `rate` phải có dạng '+0%', '+15%' hoặc '-10%'.")
    sign, raw_num = match.groups()
    value = int(raw_num)
    signed_value = value if sign == "+" else -value
    if signed_value < -50 or signed_value > 100:
        raise ValueError("Tốc độ đọc `rate` chỉ hỗ trợ trong khoảng từ -50% đến +100%.")
    return f"{'+' if signed_value >= 0 else ''}{signed_value}%"


def normalize_tts_text(text: str) -> str:
    """Làm sạch khoảng trắng và kiểm tra độ dài văn bản đầu vào."""
    cleaned = re.sub(r"\s+", " ", (text or "")).strip()
    if not cleaned:
        raise ValueError("Nội dung cần đọc không được để trống.")
    max_len = max(100, int(getattr(settings, "tts_max_text_length", 3000) or 3000))
    if len(cleaned) > max_len:
        raise ValueError(f"Nội dung cần đọc vượt quá giới hạn tối đa {max_len} ký tự.")
    return cleaned


def _prune_tts_cache(cache_dir: Path, max_files: int) -> None:
    """Giới hạn số lượng tệp MP3 trong thư mục cache bằng cách xóa tệp cũ nhất."""
    if max_files <= 0 or not cache_dir.is_dir():
        return
    mp3_files = [p for p in cache_dir.iterdir() if p.is_file() and p.suffix == ".mp3"]
    if len(mp3_files) <= max_files:
        return
    mp3_files.sort(key=lambda p: p.stat().st_mtime)
    excess = len(mp3_files) - max_files
    for old_file in mp3_files[:excess]:
        try:
            old_file.unlink(missing_ok=True)
        except OSError:
            pass


def _write_cache_file_atomic(target: Path, audio_bytes: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Optional[Path] = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=str(target.parent), prefix=".tts_", suffix=".tmp", delete=False
        ) as tmp:
            tmp.write(audio_bytes)
            tmp_path = Path(tmp.name)
        os.replace(tmp_path, target)
    except OSError:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)


async def synthesize_speech(
    text: str,
    voice: Optional[str] = None,
    rate: Optional[str] = None,
) -> tuple[bytes, str, bool]:
    """Tổng hợp giọng nói MP3 bằng Edge TTS, ưu tiên đọc từ disk cache nếu đã tạo trước đó."""
    cleaned_text = normalize_tts_text(text)
    resolved_voice = resolve_tts_voice(voice)
    resolved_rate = normalize_tts_rate(rate)

    cache_key = hashlib.sha256(
        f"{resolved_voice}|{resolved_rate}|{cleaned_text}".encode("utf-8")
    ).hexdigest()[:32]
    cache_dir = settings.resolved_tts_cache_dir
    cache_path = cache_dir / f"{cache_key}.mp3"

    if cache_path.is_file():
        cached_bytes = cache_path.read_bytes()
        if cached_bytes:
            try:
                os.utime(cache_path, None)
            except OSError:
                pass
            return cached_bytes, resolved_voice, True

    audio_bytes = b""
    last_exc: Optional[Exception] = None
    for attempt in range(2):
        try:
            communicator = edge_tts.Communicate(
                text=cleaned_text,
                voice=resolved_voice,
                rate=resolved_rate,
            )
            chunks: list[bytes] = []
            async for chunk in communicator.stream():
                if chunk.get("type") == "audio" and chunk.get("data"):
                    chunks.append(chunk["data"])
            audio_bytes = b"".join(chunks)
            if audio_bytes:
                break
            last_exc = RuntimeError("Edge TTS không trả về dữ liệu âm thanh hợp lệ.")
        except Exception as exc:
            last_exc = exc
        if attempt == 0:
            await asyncio.sleep(0.25)

    if not audio_bytes:
        raise RuntimeError(str(last_exc or "Edge TTS không trả về dữ liệu âm thanh hợp lệ."))

    _write_cache_file_atomic(cache_path, audio_bytes)
    _prune_tts_cache(cache_dir, int(getattr(settings, "tts_cache_max_files", 200) or 200))
    return audio_bytes, resolved_voice, False
