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
    default_llm_model: str = "gemini-3.5-flash-lite"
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

    @property
    def resolved_ocr_layout_cache_dir(self) -> Path:
        return (BASE_DIR / self.ocr_layout_cache_dir).resolve()

    max_upload_size_mb: int = 50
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


def persist_default_llm_model(model_name: str) -> str:
    """Cập nhật `default_llm_model` ngay lập tức trong bộ nhớ và lưu vào file `.env`."""
    cleaned = (model_name or "").strip()
    if not cleaned:
        raise ValueError("Tên mô hình LLM không được để trống.")
    if len(cleaned) > 100:
        raise ValueError("Tên mô hình LLM quá dài (tối đa 100 ký tự).")

    settings.default_llm_model = cleaned
    os.environ["DEFAULT_LLM_MODEL"] = cleaned

    if ENV_FILE_PATH.exists():
        lines = ENV_FILE_PATH.read_text(encoding="utf-8").splitlines()
    else:
        lines = []

    updated = False
    new_lines: list[str] = []
    for line in lines:
        if line.strip().startswith("DEFAULT_LLM_MODEL="):
            new_lines.append(f"DEFAULT_LLM_MODEL={cleaned}")
            updated = True
        else:
            new_lines.append(line)
    if not updated:
        new_lines.append(f"DEFAULT_LLM_MODEL={cleaned}")

    ENV_FILE_PATH.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    return cleaned

