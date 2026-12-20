"""Quản lý cấu hình tập trung của AI Service.

Nhiệm vụ:
- Tải các biến môi trường từ file .env (khóa API Gemini, Groq, cấu hình model STT/LLM/Embedding).
- Định nghĩa lớp Settings (Pydantic Settings) với các giá trị mặc định an toàn cho hệ thống.
- Cung cấp các đường dẫn thư mục chuẩn hóa:
    + resolved_documents_dir: Thư mục chứa tài liệu/giáo trình môn học theo từng course_id.
    + resolved_chroma_db_dir: Thư mục cơ sở dữ liệu vector ChromaDB.
    + get_course_documents_dir(course_id): Hàm tiện ích lấy thư mục tài liệu riêng của từng môn.
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE_PATH = BASE_DIR / ".env"
ROOT_ENV_FILE_PATH = BASE_DIR.parent / ".env"

load_dotenv(dotenv_path=ENV_FILE_PATH, override=False)
if ROOT_ENV_FILE_PATH.exists():
    load_dotenv(dotenv_path=ROOT_ENV_FILE_PATH, override=False)


class Settings(BaseSettings):
    gemini_api_key: str = ""
    gemini_api_keys: str = ""
    groq_api_key: str = ""
    groq_api_keys: str = ""

    default_stt_provider: str = "groq"
    default_stt_model: str = ""
    faster_whisper_compute_type: str = "auto"  # "auto" (float16 trên CUDA / int8 trên CPU), "int8", "float16", "float32"
    default_llm_model: str = "gemini-3.5-flash-lite"
    grading_validation_max_retries: int = 2
    grading_validation_timeout_seconds: float = 60.0
    grading_retry_on_invalid_citations: bool = True
    default_tts_voice: str = "vi-VN-HoaiMyNeural"
    tts_rate: str = "+0%"
    tts_max_text_length: int = 3000
    tts_cache_dir: str = "data/tts_cache"
    tts_cache_max_files: int = 200
    embedding_provider: str = "e5-small"
    embedding_backend: str = "auto"  # "auto" (onnx tren CPU / cuda FP16 tren GPU), "onnx", hoac "torch"
    embedding_batch_size: int = 64
    embedding_model_name: str = "paraphrase-multilingual-MiniLM-L12-v2"
    e5_embedding_model_name: str = "intfloat/multilingual-e5-small"
    gemini_embedding_model_name: str = "gemini-embedding-001"
    gemini_embedding_dimensions: int = 768
    gemini_embedding_batch_size: int = 50
    gemini_embedding_max_workers: int = 2
    reranker_provider: str = "bge-m3"
    reranker_model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    bge_reranker_model_name: str = "BAAI/bge-reranker-v2-m3"
    warmup_reranker: bool = True
    ocr_layout_cache_dir: str = "data/ocr_layout_cache"
    ocr_max_concurrency: int = 2
    office_preview_cache_dir: str = "data/preview_cache"
    office_preview_max_concurrency: int = 1
    office_preview_queue_timeout_seconds: float = 20.0
    office_preview_cache_max_mb: int = 512
    text_preview_cache_dir: str = "data/text_preview_cache"
    rag_auth_read_cache_ttl_seconds: int = 30

    @property
    def resolved_ocr_layout_cache_dir(self) -> Path:
        return (BASE_DIR / self.ocr_layout_cache_dir).resolve()

    @property
    def resolved_office_preview_cache_dir(self) -> Path:
        p = Path(self.office_preview_cache_dir)
        return p if p.is_absolute() else (BASE_DIR / p).resolve()

    @property
    def resolved_text_preview_cache_dir(self) -> Path:
        p = Path(self.text_preview_cache_dir)
        return p if p.is_absolute() else (BASE_DIR / p).resolve()

    max_upload_size_mb: int = 50
    max_audio_upload_mb: int = 25
    max_audio_duration_seconds: float = 300.0
    max_stt_concurrency_per_user: int = 2
    max_spell_correction_chars: int = 10000
    rate_limit_stt_per_minute: int = 10
    rate_limit_stt_per_day: int = 150
    rate_limit_correct_per_minute: int = 15
    rate_limit_correct_per_day: int = 200
    rate_limit_tts_per_minute: int = 30
    rate_limit_tts_per_day: int = 500
    audio_dir: str = "data/audio"
    rag_authorization_url: str = "http://localhost:8080/api/ai-access"
    rag_min_relevance_enabled: bool = True
    rag_bilingual_expansion_enabled: bool = True
    rag_llm_query_expansion_enabled: bool = True
    rag_min_rerank_score: float = 0.03
    rag_min_minilm_rerank_score: float = -4.5
    rag_min_dense_sim_local: float = 0.35
    rag_min_dense_sim_e5: float = 0.76
    rag_min_dense_sim_gemini: float = 0.52
    ollama_base_url: str = "http://localhost:11434"

    data_dir: str = "data"
    documents_dir: str = "data/documents"
    documents_cache_dir: str = "data/documents_cache"
    chroma_db_dir: str = "data/chroma_db"
    collection_prefix: str = "qnu_viva_documents"
    rag_noise_drop_threshold: float = 0.70
    rag_noise_penalty_threshold: float = 0.40

    # Cloudflare R2 primary storage for RAG documents
    document_storage_mode: str = "auto"  # "auto" | "r2" | "local"
    r2_account_id: str = ""
    r2_access_key_id: str = ""
    r2_secret_access_key: str = ""
    r2_bucket: str = ""
    r2_documents_prefix: str = "oral-exam-documents"
    r2_presign_minutes: int = 60

    model_config = SettingsConfigDict(
        env_file=(str(ROOT_ENV_FILE_PATH), str(ENV_FILE_PATH)),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def resolved_documents_dir(self) -> Path:
        p = Path(self.documents_dir)
        return p if p.is_absolute() else (BASE_DIR / p).resolve()

    @property
    def resolved_documents_cache_dir(self) -> Path:
        p = Path(self.documents_cache_dir)
        return p if p.is_absolute() else (BASE_DIR / p).resolve()

    @property
    def is_r2_configured(self) -> bool:
        return all(
            bool((v or "").strip())
            for v in (
                self.r2_account_id,
                self.r2_access_key_id,
                self.r2_secret_access_key,
                self.r2_bucket,
            )
        )

    @property
    def active_document_storage_backend(self) -> str:
        mode = (self.document_storage_mode or "auto").strip().lower()
        if mode == "local":
            return "local"
        if mode == "r2":
            return "r2"
        return "r2" if self.is_r2_configured else "local"

    @property
    def resolved_chroma_db_dir(self) -> Path:
        p = Path(self.chroma_db_dir)
        return p if p.is_absolute() else (BASE_DIR / p).resolve()

    @property
    def resolved_tts_cache_dir(self) -> Path:
        p = Path(self.tts_cache_dir)
        return p if p.is_absolute() else (BASE_DIR / p).resolve()

    @property
    def resolved_audio_dir(self) -> Path:
        p = Path(self.audio_dir)
        return p if p.is_absolute() else (BASE_DIR / p).resolve()

    def resolve_course_documents_dir(self, course_id: str) -> Path:
        safe_course = "".join(c for c in (course_id or "default").strip() if c.isalnum() or c in ("-", "_")) or "default"
        return self.resolved_documents_dir / safe_course

    def course_documents_dir(self, course_id: str) -> Path:
        path = self.resolve_course_documents_dir(course_id)
        path.mkdir(parents=True, exist_ok=True)
        return path


settings = Settings()

AVAILABLE_LLM_MODELS: list[dict[str, str]] = [
    {
        "id": "gemini-3.8-flash",
        "label": "Gemini 3.8 Flash (Thế hệ mới · Nhanh, chất lượng cao)",
    },
    {
        "id": "gemini-3.6-flash",
        "label": "Gemini 3.6 Flash (Thế hệ mới · Cân bằng tốc độ & chất lượng)",
    },
    {
        "id": "gemini-3.5-flash-lite",
        "label": "Gemini 3.5 Flash-Lite (Khuyên dùng · Quota cao, nhanh)",
    },
    {
        "id": "gemini-3.5-flash",
        "label": "Gemini 3.5 Flash (Cân bằng chất lượng & tốc độ)",
    },
    {
        "id": "gemini-2.5-flash",
        "label": "Gemini 2.5 Flash (Free Tier 20 req/ngày)",
    },
    {
        "id": "gemini-2.5-pro",
        "label": "Gemini 2.5 Pro (Suy luận chuyên sâu)",
    },
    {
        "id": "gemini-flash-lite-latest",
        "label": "Gemini Flash-Lite Latest (Tự động bản mới nhất)",
    },
    {
        "id": "gemma3:4b",
        "label": "Ollama Local (gemma3:4b)",
    },
    {
        "id": "mock",
        "label": "Mock (Chế độ giả lập không gọi LLM)",
    },
]


SUPPORTED_STT_PROVIDERS = (
    "groq",
    "faster-whisper",
    "gemini",
    "phowhisper",
    "whisper",
    "mock",
)


def build_available_stt_providers(device: str = "cpu") -> list[dict[str, object]]:
    """Trả về danh sách provider STT kèm danh sách mô hình và gợi ý phù hợp phần cứng."""
    has_gpu = (device or "").lower() == "cuda"
    fw_recommended = "large-v3-turbo" if has_gpu else "small"
    fw_reason = (
        "Máy có GPU CUDA: khuyên dùng large-v3-turbo (float16) để đạt tốc độ rất nhanh và độ chính xác tiếng Việt/CNTT cao."
        if has_gpu
        else "Máy đang chạy CPU: khuyên dùng small (int8) để cân bằng tốt giữa tốc độ xử lý cục bộ và độ chính xác tiếng Việt."
    )
    whisper_recommended = "medium" if has_gpu else "small"
    whisper_reason = (
        "Máy có GPU CUDA: medium cho độ chính xác cao; tuy nhiên nên ưu tiên Faster-Whisper để nhanh hơn ~4 lần."
        if has_gpu
        else "Máy đang chạy CPU: small là mức cân bằng tốt nhất (nên ưu tiên Faster-Whisper để giảm RAM và tăng tốc)."
    )
    pho_recommended = "vinai/PhoWhisper-medium" if has_gpu else "vinai/PhoWhisper-small"
    pho_reason = (
        "Máy có GPU CUDA: PhoWhisper-medium cho độ chính xác tiếng Việt rất cao."
        if has_gpu
        else "Máy đang chạy CPU: PhoWhisper-small nhẹ và ổn định cho tiếng Việt phổ thông."
    )

    return [
        {
            "id": "groq",
            "label": "Groq Cloud API (Siêu nhanh · Cloud)",
            "mode": "cloud",
            "description": "Chạy trên hạ tầng Cloud Groq (LPU), tốc độ gần như tức thì, cần GROQ_API_KEY.",
            "recommended_model": "whisper-large-v3",
            "recommendation_reason": "whisper-large-v3 đạt độ chính xác cao nhất cho tiếng Việt & thuật ngữ CNTT trên Groq Cloud.",
            "models": [
                {
                    "id": "whisper-large-v3",
                    "label": "whisper-large-v3 (Khuyên dùng · Chính xác cao nhất cho tiếng Việt & CNTT)",
                    "recommended": True,
                    "resource_note": "Cloud API · Không tốn RAM/GPU máy",
                },
                {
                    "id": "whisper-large-v3-turbo",
                    "label": "whisper-large-v3-turbo (Nhanh hơn · Tiết kiệm quota)",
                    "recommended": False,
                    "resource_note": "Cloud API · Tốc độ cao",
                },
            ],
        },
        {
            "id": "faster-whisper",
            "label": "Faster-Whisper (Chạy cục bộ · Miễn phí · Dùng tài nguyên máy)",
            "mode": "local",
            "description": "Thư viện mã nguồn mở SYSTRAN/faster-whisper (CTranslate2): chạy hoàn toàn cục bộ, miễn phí, không giới hạn quota, nhanh hơn OpenAI Whisper ~4 lần và ít tốn RAM/VRAM hơn.",
            "recommended_model": fw_recommended,
            "recommendation_reason": fw_reason,
            "models": [
                {
                    "id": "tiny",
                    "label": "tiny (~75MB · Rất nhanh trên CPU, phù hợp máy yếu / test nhanh)",
                    "recommended": False,
                    "resource_note": "RAM ~1GB · CPU yếu vẫn chạy mượt",
                },
                {
                    "id": "base",
                    "label": "base (~145MB · Nhanh trên CPU, độ chính xác khá)",
                    "recommended": False,
                    "resource_note": "RAM ~1.2GB · CPU phổ thông",
                },
                {
                    "id": "small",
                    "label": "small (~480MB · Khuyên dùng cho CPU · Cân bằng tốc độ & tiếng Việt)",
                    "recommended": not has_gpu,
                    "resource_note": "RAM ~2GB · Tối ưu nhất trên CPU (int8)",
                },
                {
                    "id": "medium",
                    "label": "medium (~1.5GB · Chính xác cao tiếng Việt · Nên có GPU ≥ 4GB VRAM)",
                    "recommended": False,
                    "resource_note": "RAM/VRAM ~4-5GB · GPU tầm trung hoặc CPU mạnh",
                },
                {
                    "id": "large-v3-turbo",
                    "label": "large-v3-turbo (~1.6GB · Khuyên dùng cho GPU · Rất nhanh & chuẩn xác)",
                    "recommended": has_gpu,
                    "resource_note": "VRAM ~4-6GB · Tối ưu nhất trên GPU CUDA (float16)",
                },
                {
                    "id": "large-v3",
                    "label": "large-v3 (~3.1GB · Độ chính xác tối đa · Cần GPU ≥ 6GB VRAM)",
                    "recommended": False,
                    "resource_note": "VRAM ~6-8GB · Chậm trên CPU",
                },
                {
                    "id": "distil-large-v3",
                    "label": "distil-large-v3 (~1.5GB · Nhanh, tối ưu tiếng Anh & thuật ngữ CNTT)",
                    "recommended": False,
                    "resource_note": "VRAM ~4GB · Ưu thế câu trả lời nhiều tiếng Anh",
                },
            ],
        },
        {
            "id": "gemini",
            "label": "Google Gemini Audio (Cloud · Hiểu ngữ cảnh tốt)",
            "mode": "cloud",
            "description": "Gửi trực tiếp file âm thanh tới Gemini API, hiểu tốt ngữ cảnh CNTT, cần GEMINI_API_KEY.",
            "recommended_model": "gemini-2.5-flash",
            "recommendation_reason": "gemini-2.5-flash hỗ trợ xử lý audio ổn định và nhận dạng thuật ngữ tiếng Việt + tiếng Anh tốt.",
            "models": [
                {
                    "id": "gemini-2.5-flash",
                    "label": "gemini-2.5-flash (Khuyên dùng · Hỗ trợ audio tốt, chính xác)",
                    "recommended": True,
                    "resource_note": "Cloud API · Dùng GEMINI_API_KEY",
                },
                {
                    "id": "gemini-3.5-flash-lite",
                    "label": "gemini-3.5-flash-lite (Nhanh · Quota cao)",
                    "recommended": False,
                    "resource_note": "Cloud API · Chi phí/quota thấp",
                },
                {
                    "id": "gemini-3.5-flash",
                    "label": "gemini-3.5-flash (Cân bằng chất lượng & tốc độ)",
                    "recommended": False,
                    "resource_note": "Cloud API",
                },
            ],
        },
        {
            "id": "phowhisper",
            "label": "VinAI PhoWhisper (Chạy cục bộ · Chuyên tiếng Việt)",
            "mode": "local",
            "description": "Mô hình Whisper tinh chỉnh riêng cho tiếng Việt của VinAI (Transformers), miễn phí, chạy cục bộ bằng tài nguyên máy.",
            "recommended_model": pho_recommended,
            "recommendation_reason": pho_reason,
            "models": [
                {
                    "id": "vinai/PhoWhisper-tiny",
                    "label": "vinai/PhoWhisper-tiny (Nhẹ nhất · Chạy nhanh trên CPU)",
                    "recommended": False,
                    "resource_note": "RAM ~1.5GB · CPU phổ thông",
                },
                {
                    "id": "vinai/PhoWhisper-base",
                    "label": "vinai/PhoWhisper-base (Nhẹ · Phù hợp CPU)",
                    "recommended": False,
                    "resource_note": "RAM ~2GB · CPU",
                },
                {
                    "id": "vinai/PhoWhisper-small",
                    "label": "vinai/PhoWhisper-small (Khuyên dùng cho CPU · Chuẩn tiếng Việt)",
                    "recommended": not has_gpu,
                    "resource_note": "RAM ~3GB · Cân bằng cho CPU",
                },
                {
                    "id": "vinai/PhoWhisper-medium",
                    "label": "vinai/PhoWhisper-medium (Khuyên dùng cho GPU · Chính xác cao)",
                    "recommended": has_gpu,
                    "resource_note": "VRAM ~5GB · Nên có GPU",
                },
                {
                    "id": "vinai/PhoWhisper-large",
                    "label": "vinai/PhoWhisper-large (Độ chính xác cao nhất · Cần GPU mạnh)",
                    "recommended": False,
                    "resource_note": "VRAM ≥ 8GB",
                },
            ],
        },
        {
            "id": "whisper",
            "label": "OpenAI Whisper gốc (Chạy cục bộ · PyTorch)",
            "mode": "local",
            "description": "Thư viện openai-whisper gốc (PyTorch), miễn phí, dùng tài nguyên máy. Nên ưu tiên Faster-Whisper nếu cần tốc độ nhanh hơn.",
            "recommended_model": whisper_recommended,
            "recommendation_reason": whisper_reason,
            "models": [
                {
                    "id": "tiny",
                    "label": "tiny (Rất nhẹ · Test nhanh)",
                    "recommended": False,
                    "resource_note": "RAM ~1GB",
                },
                {
                    "id": "base",
                    "label": "base (Nhẹ · Chạy được trên CPU)",
                    "recommended": False,
                    "resource_note": "RAM ~1.5GB",
                },
                {
                    "id": "small",
                    "label": "small (Khuyên dùng cho CPU · Cân bằng tốc độ & chất lượng)",
                    "recommended": not has_gpu,
                    "resource_note": "RAM ~2.5GB",
                },
                {
                    "id": "medium",
                    "label": "medium (Khuyên dùng cho GPU · Chính xác cao)",
                    "recommended": has_gpu,
                    "resource_note": "VRAM ~5GB",
                },
                {
                    "id": "large-v3",
                    "label": "large-v3 (Cao nhất · Cần GPU ≥ 8GB VRAM)",
                    "recommended": False,
                    "resource_note": "VRAM ~8-10GB",
                },
            ],
        },
        {
            "id": "mock",
            "label": "Mock STT (Giả lập · Không cần Mic/API)",
            "mode": "mock",
            "description": "Trả về transcript mẫu để kiểm thử nhanh luồng sửa lỗi & chấm điểm RAG không tốn tài nguyên.",
            "recommended_model": "mock-stt",
            "recommendation_reason": "Chỉ dùng cho mục đích kiểm thử luồng mà không gọi STT thật.",
            "models": [
                {
                    "id": "mock-stt",
                    "label": "mock-stt (Transcript giả lập)",
                    "recommended": True,
                    "resource_note": "Không tốn tài nguyên",
                },
            ],
        },
    ]


def get_default_stt_model_for_provider(provider: str, device: str = "cpu") -> str:
    normalized = (provider or "groq").strip().lower().replace("_", "-")
    for item in build_available_stt_providers(device=device):
        if item["id"] == normalized:
            return str(item["recommended_model"])
    return "whisper-large-v3"


def _persist_env_vars(updates: dict[str, str]) -> None:
    if ENV_FILE_PATH.exists():
        lines = ENV_FILE_PATH.read_text(encoding="utf-8").splitlines()
    else:
        lines = []

    remaining = dict(updates)
    new_lines: list[str] = []
    for line in lines:
        stripped = line.strip()
        matched_key = None
        for key in list(remaining.keys()):
            if stripped.startswith(f"{key}="):
                matched_key = key
                break
        if matched_key is not None:
            new_lines.append(f"{matched_key}={remaining.pop(matched_key)}")
        else:
            new_lines.append(line)

    for key, value in remaining.items():
        new_lines.append(f"{key}={value}")

    ENV_FILE_PATH.write_text("\n".join(new_lines) + "\n", encoding="utf-8")


def persist_default_llm_model(model_name: str) -> str:
    """Cập nhật `default_llm_model` ngay lập tức trong bộ nhớ và lưu vào file `.env`."""
    cleaned = (model_name or "").strip()
    if not cleaned:
        raise ValueError("Tên mô hình LLM không được để trống.")
    if len(cleaned) > 100:
        raise ValueError("Tên mô hình LLM quá dài (tối đa 100 ký tự).")

    settings.default_llm_model = cleaned
    os.environ["DEFAULT_LLM_MODEL"] = cleaned
    _persist_env_vars({"DEFAULT_LLM_MODEL": cleaned})
    return cleaned


def persist_stt_config(stt_provider: str, stt_model: str = "") -> tuple[str, str]:
    """Cập nhật `default_stt_provider` và `default_stt_model` ngay lập tức và lưu vào `.env`."""
    normalized_provider = (stt_provider or "").strip().lower().replace("_", "-")
    if normalized_provider not in SUPPORTED_STT_PROVIDERS:
        raise ValueError(
            f"Không hỗ trợ STT provider '{stt_provider}'. "
            f"Các giá trị hợp lệ: {', '.join(SUPPORTED_STT_PROVIDERS)}."
        )

    cleaned_model = (stt_model or "").strip()
    if len(cleaned_model) > 120:
        raise ValueError("Tên mô hình STT quá dài (tối đa 120 ký tự).")

    settings.default_stt_provider = normalized_provider
    settings.default_stt_model = cleaned_model
    os.environ["DEFAULT_STT_PROVIDER"] = normalized_provider
    os.environ["DEFAULT_STT_MODEL"] = cleaned_model
    _persist_env_vars(
        {
            "DEFAULT_STT_PROVIDER": normalized_provider,
            "DEFAULT_STT_MODEL": cleaned_model,
        }
    )
    return normalized_provider, cleaned_model

