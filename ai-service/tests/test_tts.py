"""Kiểm thử API tổng hợp giọng nói tiếng Việt Edge TTS (/ai/tts)."""

from __future__ import annotations

from fastapi.testclient import TestClient
import requests

from app.config import settings
from app.main import app
from app.routers import rag_access
from app.services import tts_service

client = TestClient(app)
_REAL_REQUIRE_BEARER_HEADER = rag_access.require_bearer_header
_REAL_REQUIRE_AI_ACCESS = rag_access.require_ai_access


class _FakeAuthResponse:
    def __init__(self, status_code: int, payload: dict | None = None):
        self.status_code = status_code
        self._payload = payload or {}

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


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


def test_tts_auth_and_rate_limiting(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "tts_cache_dir", str(tmp_path))
    monkeypatch.setattr(rag_access, "require_bearer_header", _REAL_REQUIRE_BEARER_HEADER)
    monkeypatch.setattr(rag_access, "require_ai_access", _REAL_REQUIRE_AI_ACCESS)
    calls: list[str] = []

    class FakeCommunicate:
        def __init__(self, text: str, voice: str, rate: str = "+0%"):
            calls.append(text)

        async def stream(self):
            yield {"type": "audio", "data": b"FAKE-MP3"}

    monkeypatch.setattr(tts_service.edge_tts, "Communicate", FakeCommunicate)

    # /voices vẫn công khai
    assert client.get("/ai/tts/voices").status_code == 200

    # Không có JWT -> 401 và không gọi Edge TTS
    no_auth = client.post("/ai/tts", json={"text": "Xin chào"})
    assert no_auth.status_code == 401
    assert calls == []

    # Backend xác thực ngừng hoạt động -> 503 và không gọi Edge TTS
    def _backend_down(*args, **kwargs):
        raise requests.ConnectionError("Backend unavailable")

    monkeypatch.setattr(rag_access.requests, "get", _backend_down)
    down_resp = client.post(
        "/ai/tts",
        json={"text": "Xin chào"},
        headers={"Authorization": "Bearer valid-token"},
    )
    assert down_resp.status_code == 503
    assert calls == []

    # Giảng viên hợp lệ -> 200 và kiểm tra operation=speech
    captured_params = {}

    def _allow_instructor(*args, **kwargs):
        captured_params.update(kwargs.get("params") or {})
        return _FakeAuthResponse(200, {"role": "instructor", "userId": "instructor-1"})

    monkeypatch.setattr(rag_access.requests, "get", _allow_instructor)
    monkeypatch.setattr(settings, "rate_limit_tts_per_minute", 1)
    ok_resp = client.post(
        "/ai/tts",
        json={"text": "Xin chào giảng viên"},
        headers={"Authorization": "Bearer instructor-token"},
    )
    assert ok_resp.status_code == 200
    assert captured_params.get("operation") == "speech"
    assert len(calls) == 1

    # Vượt hạn mức -> 429 và không gọi thêm Edge TTS
    limited_resp = client.post(
        "/ai/tts",
        json={"text": "Câu thứ hai vượt hạn mức"},
        headers={"Authorization": "Bearer instructor-token"},
    )
    assert limited_resp.status_code == 429
    assert len(calls) == 1
