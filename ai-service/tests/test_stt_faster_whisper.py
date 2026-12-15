"""Unit tests cho tích hợp Faster-Whisper và cấu hình gợi ý mô hình STT theo provider."""

from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.config import build_available_stt_providers, get_default_stt_model_for_provider
from app.main import app
from app.services import stt_service

client = TestClient(app)


def test_stt_model_recommendations_adapt_to_hardware():
    cpu_providers = {p["id"]: p for p in build_available_stt_providers(device="cpu")}
    cuda_providers = {p["id"]: p for p in build_available_stt_providers(device="cuda")}

    assert "faster-whisper" in cpu_providers
    assert cpu_providers["faster-whisper"]["mode"] == "local"
    assert cpu_providers["faster-whisper"]["recommended_model"] == "small"
    assert cuda_providers["faster-whisper"]["recommended_model"] == "large-v3-turbo"
    assert cpu_providers["groq"]["recommended_model"] == "whisper-large-v3"
    assert get_default_stt_model_for_provider("faster-whisper", device="cpu") == "small"
    assert get_default_stt_model_for_provider("faster-whisper", device="cuda") == "large-v3-turbo"


def test_ai_config_exposes_stt_providers_and_runtime():
    resp = client.get("/ai/config")
    assert resp.status_code == 200
    data = resp.json()
    assert "default_stt_provider" in data
    assert "default_stt_model" in data
    assert "available_stt_providers" in data
    assert "stt_runtime" in data
    provider_ids = [p["id"] for p in data["available_stt_providers"]]
    assert "faster-whisper" in provider_ids
    assert "groq" in provider_ids


def test_faster_whisper_pipeline_uses_segments(tmp_path):
    dummy_audio = tmp_path / "sample.wav"
    dummy_audio.write_bytes(b"RIFF0000WAVEfmt ")

    class _FakeModel:
        def transcribe(self, audio_path, language="vi", beam_size=5, vad_filter=True):
            assert language == "vi"
            return [SimpleNamespace(text=" Bốn tính chất "), SimpleNamespace(text="của OOP.")], None

    with (
        patch.object(stt_service, "load_faster_whisper_model", return_value=_FakeModel()),
        patch.object(stt_service, "get_device", return_value="cpu"),
    ):
        result = stt_service.run_transcription_pipeline(
            audio_path=str(dummy_audio),
            stt_provider="faster-whisper",
            stt_model_name="small",
            enable_spell_correction=False,
        )

    assert result["raw_transcript"] == "Bốn tính chất của OOP."
    assert result["corrected_transcript"] == "Bốn tính chất của OOP."
    assert result["stt_model"] == "faster-whisper-small (cpu/int8)"
