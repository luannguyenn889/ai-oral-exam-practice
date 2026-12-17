"""Dịch vụ nhận dạng giọng nói (STT) và hiệu đính bản chép lời.

Nhiệm vụ:
- Hỗ trợ đa dạng provider STT:
    + Groq Cloud (whisper-large-v3 / whisper-large-v3-turbo): Tốc độ siêu nhanh, độ chính xác cao.
    + Faster-Whisper (SYSTRAN/faster-whisper - CTranslate2): Chạy cục bộ miễn phí bằng tài nguyên máy, nhanh hơn OpenAI Whisper ~4x.
    + Google Gemini Audio (gemini-2.5-flash): Nhận dạng trực tiếp qua API Gemini.
    + Whisper cục bộ (OpenAI Whisper) & VinAI PhoWhisper (HuggingFace transformers).
    + Mock provider: Phục vụ chạy thử nghiệm, test luồng không cần mic.
- Tự động chuẩn hóa file âm thanh sang định dạng chuẩn 16kHz mono WAV (qua ffmpeg hoặc pydub).
- correct_transcript_with_gemini:
    + Kế thừa prompt từ speed-to-text-demo để đối chiếu câu hỏi đề thi và rubric.
    + Hiệu đính từ bị nghe nhầm theo ngữ cảnh học phần và giữ nguyên nội dung câu trả lời.
- run_transcription_pipeline:
    + Điều phối toàn bộ luồng STT -> Hiệu đính chính tả -> Đo thời lượng & thời gian xử lý.
"""

import contextlib
import gc
import importlib
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import wave
from typing import Any, Callable, Optional

import requests
from google import genai

from app.config import get_default_stt_model_for_provider, settings
from app.services.gemini_client import has_gemini_api_key, run_with_gemini_client
from app.services.groq_client import run_with_groq_client

_device: Optional[str] = None
_model_cache: dict[str, Any] = {}
_faster_whisper_cache: dict[str, Any] = {}
_phowhisper_pipeline_cache: dict[str, Any] = {}
_model_lock = threading.Lock()


def get_device() -> str:
    global _device
    if _device is None:
        try:
            import torch

            _device = "cuda" if torch.cuda.is_available() else "cpu"
        except ImportError:
            try:
                import ctranslate2

                _device = "cuda" if ctranslate2.get_cuda_device_count() > 0 else "cpu"
            except Exception:
                _device = "cpu"
    return _device


def is_faster_whisper_installed() -> bool:
    return importlib.util.find_spec("faster_whisper") is not None


def resolve_faster_whisper_compute_type(
    device: Optional[str] = None, compute_type: Optional[str] = None
) -> str:
    dev = (device or get_device()).strip().lower()
    requested = (compute_type or settings.faster_whisper_compute_type or "auto").strip().lower()
    if requested and requested != "auto":
        return requested
    return "float16" if dev == "cuda" else "int8"


def get_stt_runtime_info() -> dict[str, Any]:
    dev = get_device()
    return {
        "device": dev,
        "faster_whisper_installed": is_faster_whisper_installed(),
        "whisper_installed": importlib.util.find_spec("whisper") is not None,
        "recommended_compute_type": resolve_faster_whisper_compute_type(dev),
    }


def get_audio_duration(file_path: str) -> float:
    """Lấy thời lượng âm thanh/video (tính bằng giây)."""
    if not file_path or not os.path.exists(file_path):
        return 0.0
    try:
        cmd = [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            file_path,
        ]
        result = subprocess.run(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True
        )
        return round(float(result.stdout.strip()), 2)
    except Exception:
        try:
            with contextlib.closing(wave.open(file_path, "r")) as f:
                frames = f.getnframes()
                rate = f.getframerate()
                return round(frames / float(rate), 2)
        except Exception:
            return 0.0


def unload_whisper_models(exclude: Optional[str] = None) -> None:
    """Giải phóng các mô hình Whisper / Faster-Whisper / PhoWhisper khỏi bộ nhớ RAM/VRAM."""
    with _model_lock:
        models_to_remove = [k for k in _model_cache.keys() if k != exclude]
        for k in models_to_remove:
            _model_cache[k] = None
            del _model_cache[k]

        fw_to_remove = [k for k in _faster_whisper_cache.keys() if k != exclude]
        for k in fw_to_remove:
            _faster_whisper_cache[k] = None
            del _faster_whisper_cache[k]

        phowhisper_to_remove = [k for k in _phowhisper_pipeline_cache.keys() if k != exclude]
        for k in phowhisper_to_remove:
            _phowhisper_pipeline_cache[k] = None
            del _phowhisper_pipeline_cache[k]

        if models_to_remove or fw_to_remove or phowhisper_to_remove:
            gc.collect()
            if "torch" in sys.modules:
                import torch

                if torch.cuda.is_available():
                    torch.cuda.empty_cache()


def load_faster_whisper_model(
    model_name: str = "small", compute_type: Optional[str] = None
) -> Any:
    dev = get_device()
    resolved_compute = resolve_faster_whisper_compute_type(dev, compute_type)
    cache_key = f"fw:{model_name}:{dev}:{resolved_compute}"
    unload_whisper_models(exclude=cache_key)
    with _model_lock:
        if cache_key not in _faster_whisper_cache:
            try:
                fw_mod = importlib.import_module("faster_whisper")
            except ImportError as exc:
                raise RuntimeError(
                    "Chưa cài đặt thư viện 'faster-whisper' để chạy STT cục bộ. "
                    "Hãy chạy: pip install faster-whisper (hoặc pip install -e .[local-stt]), "
                    "sau đó khởi động lại AI Service."
                ) from exc

            _faster_whisper_cache[cache_key] = fw_mod.WhisperModel(
                model_name,
                device=dev,
                compute_type=resolved_compute,
            )
        return _faster_whisper_cache[cache_key]


def transcribe_with_faster_whisper(
    audio_path: str, model_name: str = "small", compute_type: Optional[str] = None
) -> str:
    if not audio_path or not os.path.exists(audio_path):
        raise ValueError(f"Không tìm thấy file âm thanh: {audio_path}")
    model = load_faster_whisper_model(model_name=model_name, compute_type=compute_type)
    segments, _info = model.transcribe(
        audio_path,
        language="vi",
        beam_size=5,
        vad_filter=True,
    )
    transcript = " ".join((seg.text or "").strip() for seg in segments if (seg.text or "").strip()).strip()
    if not transcript:
        # Fallback khi đoạn ghi âm ngắn hoặc âm lượng nhỏ bị VAD lọc hết
        segments, _info = model.transcribe(
            audio_path,
            language="vi",
            beam_size=5,
            vad_filter=False,
        )
        transcript = " ".join((seg.text or "").strip() for seg in segments if (seg.text or "").strip()).strip()
    if not transcript:
        raise ValueError(
            "Không thể chuyển đổi âm thanh thành văn bản qua Faster-Whisper (Nội dung trống)."
        )
    return transcript


def load_whisper_model(model_name: str = "base") -> Any:
    unload_whisper_models(exclude=model_name)
    with _model_lock:
        if model_name not in _model_cache:
            try:
                whisper_mod = importlib.import_module("whisper")
            except ImportError as exc:
                raise RuntimeError(
                    "Chưa cài đặt gói optional 'openai-whisper' để chạy STT cục bộ. "
                    "Hãy chạy: pip install -e .[local-stt] hoặc dùng provider 'groq' / 'gemini'."
                ) from exc

            dev = get_device()
            _model_cache[model_name] = whisper_mod.load_model(model_name, device=dev)
        return _model_cache[model_name]


def transcribe_with_whisper(audio_path: str, model_name: str = "base") -> str:
    if not audio_path or not os.path.exists(audio_path):
        raise ValueError(f"Không tìm thấy file âm thanh: {audio_path}")
    model = load_whisper_model(model_name)
    result = model.transcribe(audio_path, language="vi")
    transcript = (result.get("text") or "").strip()
    if not transcript:
        raise ValueError("Không thể chuyển đổi âm thanh thành văn bản (Nội dung trống).")
    return transcript


def load_phowhisper_pipeline(model_name: str = "vinai/PhoWhisper-small") -> Any:
    unload_whisper_models(exclude=model_name)
    with _model_lock:
        if model_name not in _phowhisper_pipeline_cache:
            import torch
            from transformers import pipeline

            device_id = 0 if torch.cuda.is_available() else -1
            _phowhisper_pipeline_cache[model_name] = pipeline(
                "automatic-speech-recognition",
                model=model_name,
                device=device_id,
            )
        return _phowhisper_pipeline_cache[model_name]


def transcribe_with_phowhisper(
    audio_path: str, model_name: str = "vinai/PhoWhisper-small"
) -> str:
    if not audio_path or not os.path.exists(audio_path):
        raise ValueError(f"Không tìm thấy file âm thanh: {audio_path}")
    pipe = load_phowhisper_pipeline(model_name)
    result = pipe(audio_path, chunk_length_s=30)
    transcript = (result.get("text") or "").strip()
    if not transcript:
        raise ValueError(
            "Không thể chuyển đổi âm thanh thành văn bản qua PhoWhisper (Nội dung trống)."
        )
    return transcript


def transcribe_with_groq(
    media_path: str, api_key: Optional[str] = None, model_name: Optional[str] = None
) -> str:
    if not media_path or not os.path.exists(media_path):
        raise ValueError(f"Không tìm thấy file âm thanh: {media_path}")

    ext = os.path.splitext(media_path)[1] or ".wav"
    safe_filename = f"audio_input{ext}"
    target_model = (model_name or "whisper-large-v3").strip()

    def _run(client) -> str:
        with open(media_path, "rb") as file:
            transcription = client.audio.transcriptions.create(
                file=(safe_filename, file.read()),
                model=target_model,
                language="vi",
                temperature=0,
                response_format="verbose_json",
            )
        transcript = (transcription.text or "").strip()
        if not transcript:
            raise ValueError("Groq API trả về nội dung nhận dạng giọng nói trống.")
        return transcript

    return run_with_groq_client(
        _run,
        explicit_key=api_key,
        missing_key_message="Chưa cấu hình GROQ_API_KEY / GROQ_API_KEYS trong file .env.",
    )


def transcribe_with_gemini_cloud(
    media_path: str,
    api_key: Optional[str] = None,
    gemini_model: Optional[str] = None,
) -> str:
    if not media_path or not os.path.exists(media_path):
        raise ValueError(f"Không tìm thấy file âm thanh: {media_path}")
    target_model = (gemini_model or settings.default_llm_model or "gemini-3.5-flash-lite").strip()

    def _run(client: genai.Client) -> str:
        ext = os.path.splitext(media_path)[1] or ".wav"
        with tempfile.NamedTemporaryFile(suffix=ext, prefix="gemini_stt_", delete=False) as tmp:
            safe_temp_path = tmp.name
        shutil.copy(media_path, safe_temp_path)

        try:
            audio_file = client.files.upload(file=safe_temp_path)
        finally:
            if os.path.exists(safe_temp_path):
                os.remove(safe_temp_path)

        start_time = time.time()
        while audio_file.state.name == "PROCESSING":
            time.sleep(1)
            audio_file = client.files.get(name=audio_file.name)
            if time.time() - start_time > 60:
                raise TimeoutError("Quá thời gian chờ Gemini xử lý file âm thanh.")

        if audio_file.state.name == "FAILED":
            raise RuntimeError("Gemini API xử lý file âm thanh thất bại.")

        prompt = (
            "Hãy nghe file âm thanh đính kèm và ký âm (transcribe) toàn bộ câu trả lời của sinh viên "
            "thành văn bản tiếng Việt chính xác nhất (speech-to-text). Chỉ trả về phần văn bản đã ký âm được, "
            "giữ nguyên các ngắt nghỉ tự nhiên, không thêm giải thích hay lời bàn luận nào khác."
        )
        response = client.models.generate_content(model=target_model, contents=[audio_file, prompt])
        transcript = (response.text or "").strip()

        try:
            client.files.delete(name=audio_file.name)
        except Exception:
            pass

        return transcript

    return run_with_gemini_client(
        _run,
        explicit_key=api_key,
        missing_key_message="Chưa cấu hình GEMINI_API_KEY / GEMINI_API_KEYS trong file .env.",
    )


def call_ollama_api(
    model: str, prompt: str, is_json: bool = False, timeout: int = 180
) -> str:
    url = f"{settings.ollama_base_url.rstrip('/')}/api/generate"
    payload: dict[str, Any] = {
        "model": model,
        "prompt": prompt,
        "stream": False,
    }
    if is_json:
        payload["format"] = "json"
    response = requests.post(url, json=payload, timeout=timeout)
    response.raise_for_status()
    result = response.json()
    return (result.get("response") or "").strip()


def correct_transcript_with_gemini(
    transcript: str,
    question: str = "",
    rubric_summary: str = "",
    api_key: Optional[str] = None,
    gemini_model: Optional[str] = None,
) -> str:
    """Sửa lỗi chính tả và thuật ngữ dựa trên câu hỏi và rubric."""
    if not transcript or not transcript.strip():
        return ""

    target_model = (gemini_model or settings.default_llm_model or "gemini-3.5-flash-lite").strip()
    is_local = "ollama" in target_model.lower() or target_model.startswith("gemma3")
    if not is_local and not (api_key and api_key.strip()) and not has_gemini_api_key():
        return transcript

    prompt = f"""
Bạn là trợ lý hiệu đính bản chép lời tiếng Việt cho các môn học và lĩnh vực khác nhau.
Nhiệm vụ của bạn là sửa lỗi chính tả, lỗi dấu câu, viết hoa đúng tên riêng, và đặc biệt là sửa các lỗi nghe nhầm (các từ phát âm tương tự nhưng viết sai hoặc sai nghĩa ngữ cảnh) từ văn bản nhận diện giọng nói (Speech-to-Text).

Ngữ cảnh của đề thi vấn đáp:
- Câu hỏi đề thi: "{question}"
- Tiêu chí chấm điểm (Rubric): "{rubric_summary}"

Văn bản ký âm thô thu được từ STT cần sửa lỗi:
"{transcript}"

Yêu cầu sửa đổi chi tiết:
1. Dùng câu hỏi và rubric để nhận biết lĩnh vực và hiệu đính các thuật ngữ có dấu hiệu bị STT nghe nhầm. Chỉ thay từ khi ngữ cảnh hỗ trợ rõ ràng. Nếu thiếu ngữ cảnh hoặc chưa chắc, giữ nguyên từ trong bản chép lời. Dùng rubric để hiểu thuật ngữ, không thêm các ý sinh viên chưa nói.
2. Sửa lỗi chính tả tiếng Việt thông thường một cách chuẩn xác.
3. Đảm bảo câu văn trôi chảy, giữ nguyên 100% ý chính và câu từ gốc của sinh viên (không viết lại câu trả lời theo cách tốt hơn, không tự ý thêm ý mới, không tóm tắt lại). Chỉ sửa đúng lỗi nghe sai/chính tả/dấu câu.
4. BẮT BUỘC CHỈ TRẢ VỀ đoạn văn bản đã được sửa lỗi chính tả hoàn thiện. Không bao gồm lời chào, lời dẫn dắt, hay bất kỳ văn bản giải thích nào khác.
"""

    try:
        if is_local:
            ollama_model = target_model.split()[0] if " " in target_model else target_model
            return call_ollama_api(ollama_model, prompt, is_json=False)
        response = run_with_gemini_client(
            lambda client: client.models.generate_content(model=target_model, contents=prompt),
            explicit_key=api_key,
        )
        corrected = (response.text or "").strip()
        return corrected if corrected else transcript
    except Exception:
        return transcript


def run_transcription_pipeline(
    audio_path: str,
    question_text: str = "",
    rubric_summary: str = "",
    stt_provider: Optional[str] = None,
    stt_model_name: Optional[str] = None,
    enable_spell_correction: bool = True,
    correction_model: Optional[str] = None,
    on_progress: Optional[Callable[[str, dict[str, Any]], None]] = None,
) -> dict[str, Any]:
    """Chạy nhận dạng giọng nói và hiệu đính bản chép lời theo ngữ cảnh học phần."""
    start_ts = time.perf_counter()
    provider = (
        (stt_provider or settings.default_stt_provider or "groq")
        .strip()
        .lower()
        .replace("_", "-")
    )
    configured_provider = (settings.default_stt_provider or "groq").strip().lower().replace("_", "-")
    effective_stt_model = (stt_model_name or "").strip()
    if not effective_stt_model and provider == configured_provider and (settings.default_stt_model or "").strip():
        effective_stt_model = settings.default_stt_model.strip()

    duration_sec = get_audio_duration(audio_path)

    if on_progress is not None:
        on_progress("stage", {"stage": "transcribing", "provider": provider})

    if provider == "mock":
        raw_transcript = (
            "dạ thưa thầy bốn tính chất của úp là đóng gói kế thừa đa hình và chư tượng ạ"
            if not question_text
            else f"Dạ thưa thầy em xin trả lời câu hỏi {question_text[:60]} là gồm các ý chính theo đặc tả và nhu cầu người dùng ạ."
        )
        stt_model_used = "mock-stt"
    elif provider == "groq":
        unload_whisper_models()
        groq_model = effective_stt_model or "whisper-large-v3"
        raw_transcript = transcribe_with_groq(audio_path, model_name=groq_model)
        stt_model_used = f"{groq_model} (groq)"
    elif provider == "faster-whisper":
        dev = get_device()
        fw_model = effective_stt_model or get_default_stt_model_for_provider("faster-whisper", device=dev)
        compute = resolve_faster_whisper_compute_type(dev)
        raw_transcript = transcribe_with_faster_whisper(
            audio_path, model_name=fw_model, compute_type=compute
        )
        stt_model_used = f"faster-whisper-{fw_model} ({dev}/{compute})"
    elif provider == "gemini":
        unload_whisper_models()
        model_to_use = effective_stt_model or "gemini-2.5-flash"
        raw_transcript = transcribe_with_gemini_cloud(audio_path, gemini_model=model_to_use)
        stt_model_used = f"{model_to_use} (gemini)"
    elif provider == "whisper":
        w_model = effective_stt_model or get_default_stt_model_for_provider("whisper", device=get_device())
        raw_transcript = transcribe_with_whisper(audio_path, model_name=w_model)
        stt_model_used = f"openai-whisper-{w_model}"
    elif provider == "phowhisper":
        p_model = effective_stt_model or get_default_stt_model_for_provider("phowhisper", device=get_device())
        raw_transcript = transcribe_with_phowhisper(audio_path, model_name=p_model)
        stt_model_used = p_model
    else:
        raise ValueError(f"Không hỗ trợ stt_provider: {provider}")

    if enable_spell_correction:
        if on_progress is not None:
            on_progress("stage", {"stage": "correcting"})
        if provider == "mock" and not has_gemini_api_key():
            corrected_transcript = (
                raw_transcript.replace("úp", "OOP").replace("chư tượng", "trừu tượng")
            )
            correction_used = "mock-corrector"
        else:
            effective_correction_model = (
                correction_model or settings.default_llm_model or "gemini-3.5-flash-lite"
            ).strip()
            corrected_transcript = correct_transcript_with_gemini(
                transcript=raw_transcript,
                question=question_text,
                rubric_summary=rubric_summary,
                gemini_model=effective_correction_model,
            )
            correction_used = effective_correction_model
    else:
        corrected_transcript = raw_transcript
        correction_used = "disabled"

    elapsed_ms = int((time.perf_counter() - start_ts) * 1000)
    return {
        "raw_transcript": raw_transcript,
        "corrected_transcript": corrected_transcript,
        "duration_seconds": duration_sec,
        "stt_model": stt_model_used,
        "correction_model": correction_used,
        "processing_time_ms": elapsed_ms,
    }

