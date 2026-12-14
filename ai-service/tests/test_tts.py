"""Kiểm thử API tổng hợp giọng nói tiếng Việt Edge TTS (/ai/tts)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.services import tts_service

client = TestClient(app)


def test_list_tts_voices():
    resp = client.get("/ai/tts/voices")
    assert resp.status_code == 200
    data = resp.json()
    assert data["default_voice"] == "vi-VN-HoaiMyNeural"
    voice_ids = {v["id"] for v in data["voices"]}
    assert "vi-VN-HoaiMyNeural" in voice_ids
    assert "vi-VN-NamMinhNeural" in voice_ids


def test_synthesize_tts_and_disk_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "tts_cache_dir", str(tmp_path))
    calls: list[tuple[str, str, str]] = []

    class FakeCommunicate:
        def __init__(self, text: str, voice: str, rate: str = "+0%"):
            calls.append((text, voice, rate))

        async def stream(self):
            yield {"type": "audio", "data": b"ID3-FAKE-MP3-"}
            yield {"type": "WordBoundary", "offset": 0}
            yield {"type": "audio", "data": b"PAYLOAD"}

    monkeypatch.setattr(tts_service.edge_tts, "Communicate", FakeCommunicate)

    # Lần gọi đầu tiên: cache MISS, gọi Edge TTS
    resp1 = client.post(
        "/ai/tts",
        json={"text": "Xin chào   sinh viên   CNTT."},
    )
    assert resp1.status_code == 200
    assert resp1.headers["content-type"].startswith("audio/mpeg")
    assert resp1.headers["x-tts-voice"] == "vi-VN-HoaiMyNeural"
    assert resp1.headers["x-tts-cache"] == "MISS"
    assert resp1.content == b"ID3-FAKE-MP3-PAYLOAD"
    assert calls == [("Xin chào sinh viên CNTT.", "vi-VN-HoaiMyNeural", "+0%")]

    # Lần gọi thứ hai cùng nội dung (kể cả khác khoảng trắng): cache HIT
    resp2 = client.post(
        "/ai/tts",
        json={"text": "Xin chào sinh viên CNTT."},
    )
    assert resp2.status_code == 200
    assert resp2.headers["x-tts-cache"] == "HIT"
    assert resp2.content == b"ID3-FAKE-MP3-PAYLOAD"
    assert len(calls) == 1

    # Đổi sang giọng Nam Minh và tốc độ +10%: cache MISS
    resp3 = client.post(
        "/ai/tts",
        json={
            "text": "Xin chào sinh viên CNTT.",
            "voice": "vi-VN-NamMinhNeural",
            "rate": "+10%",
        },
    )
    assert resp3.status_code == 200
    assert resp3.headers["x-tts-voice"] == "vi-VN-NamMinhNeural"
    assert resp3.headers["x-tts-cache"] == "MISS"
    assert len(calls) == 2


def test_tts_validation_errors(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "tts_cache_dir", str(tmp_path))

    blank_resp = client.post("/ai/tts", json={"text": "   "})
    assert blank_resp.status_code == 400

    bad_voice_resp = client.post(
        "/ai/tts",
        json={"text": "Xin chào", "voice": "en-US-InvalidNeural"},
    )
    assert bad_voice_resp.status_code == 400

    bad_rate_resp = client.post(
        "/ai/tts",
        json={"text": "Xin chào", "rate": "fast"},
    )
    assert bad_rate_resp.status_code == 400
