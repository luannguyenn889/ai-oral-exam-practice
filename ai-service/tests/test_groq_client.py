from types import SimpleNamespace

import pytest

from app.services import groq_client, stt_service


def test_groq_client_round_robin_and_failover(monkeypatch):
    groq_client.reset_groq_key_state()
    monkeypatch.setattr(groq_client.settings, "groq_api_keys", "gsk_key_1,gsk_key_2")
    monkeypatch.setattr(groq_client.settings, "groq_api_key", "gsk_key_1")
    monkeypatch.delenv("GROQ_API_KEYS", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)

    assert groq_client.get_groq_api_keys() == ["gsk_key_1", "gsk_key_2"]
    assert groq_client.has_groq_api_key() is True

    called_keys: list[str] = []

    class FakeGroq:
        def __init__(self, api_key: str):
            self.api_key = api_key

    monkeypatch.setattr(groq_client, "Groq", FakeGroq)

    def _run(client: FakeGroq) -> str:
        called_keys.append(client.api_key)
        if client.api_key == "gsk_key_1":
            raise RuntimeError("Error code: 429 - rate_limit_exceeded")
        return f"ok:{client.api_key}"

    result = groq_client.run_with_groq_client(_run)
    assert result == "ok:gsk_key_2"
    assert called_keys == ["gsk_key_1", "gsk_key_2"]

    # Lần gọi tiếp theo ưu tiên key không bị cooldown
    called_keys.clear()
    result2 = groq_client.run_with_groq_client(_run)
    assert result2 == "ok:gsk_key_2"
    assert called_keys == ["gsk_key_2"]


def test_transcribe_with_groq_uses_key_rotation(tmp_path, monkeypatch):
    groq_client.reset_groq_key_state()
    audio_file = tmp_path / "sample.wav"
    audio_file.write_bytes(b"RIFF\x00\x00\x00\x00WAVE")

    monkeypatch.setattr(groq_client.settings, "groq_api_keys", "gsk_a,gsk_b")
    monkeypatch.setattr(groq_client.settings, "groq_api_key", "")
    monkeypatch.delenv("GROQ_API_KEYS", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)

    class FakeTranscriptions:
        def __init__(self, api_key: str):
            self.api_key = api_key

        def create(self, **_kwargs):
            if self.api_key == "gsk_a":
                raise RuntimeError("429 Too Many Requests")
            return SimpleNamespace(text="Xin chào Whisper")

    class FakeGroq:
        def __init__(self, api_key: str):
            self.audio = SimpleNamespace(transcriptions=FakeTranscriptions(api_key))

    monkeypatch.setattr(groq_client, "Groq", FakeGroq)

    transcript = stt_service.transcribe_with_groq(str(audio_file))
    assert transcript == "Xin chào Whisper"
