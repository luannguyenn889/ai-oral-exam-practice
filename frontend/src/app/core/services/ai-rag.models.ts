export type EmbeddingProviderOption = 'local' | 'e5-small' | 'gemini';
export type ChunkingStrategyOption = 'recursive' | 'semantic' | 'legacy';
export type RerankerProviderOption = 'minilm' | 'bge-m3';

export interface RagUploadProgressEvent {
  phase: 'uploading' | 'processing' | 'done';
  uploadPercent: number;
  result?: {
    courseId: string;
    status: string;
    totalFiles: number;
    addedOrUpdatedChunks: number;
    totalChunks: number;
  };
}

export interface RagFileUploadOnlyEvent {
  phase: 'uploading' | 'uploaded';
  uploadPercent: number;
  result?: {
    courseId: string;
    filename: string;
    sizeBytes: number;
    status: string;
  };
}

export interface SttPipelineResult {
  rawTranscript: string;
  correctedTranscript: string;
  durationSeconds: number;
  sttModel: string;
  correctionModel: string;
  processingTimeMs: number;
}

export interface RagIndexJobStatus {
  jobId: string;
  courseId: string;
  status: 'queued' | 'running' | 'completed' | 'failed' | 'cancelled';
  phase: string;
  percent: number;
  message: string;
  currentFile?: string | null;
  processedFiles: number;
  totalFiles: number;
  processedChunks: number;
  totalChunks: number;
  embeddingProvider: string;
  chunkingStrategy: string;
  elapsedSeconds: number;
  result?: {
    courseId: string;
    status: string;
    totalFiles: number;
    addedOrUpdatedChunks: number;
    removedChunks: number;
    totalChunks: number;
    embeddingModel: string;
    chunkingStrategy?: string;
    warnings?: string[];
    files?: Record<string, 'indexed' | 'unchanged' | 'empty' | 'failed' | 'stale'>;
  } | null;
  error?: string | null;
}

// --- Raw API DTOs from Python AI Service ---

export type SttProviderOptionId =
  | 'groq'
  | 'faster-whisper'
  | 'gemini'
  | 'phowhisper'
  | 'whisper'
  | 'mock';

export interface AiLlmModelOption {
  id: string;
  label: string;
}

export interface SttModelOption {
  id: string;
  label: string;
  recommended: boolean;
  resourceNote: string;
}

export interface SttProviderOption {
  id: SttProviderOptionId;
  label: string;
  mode: 'cloud' | 'local' | 'mock';
  description: string;
  recommendedModel: string;
  recommendationReason: string;
  models: SttModelOption[];
}

export interface SttRuntimeInfo {
  device: string;
  fasterWhisperInstalled: boolean;
  whisperInstalled: boolean;
  recommendedComputeType: string;
}

export interface AiConfigState {
  defaultLlmModel: string;
  availableLlmModels: AiLlmModelOption[];
  defaultSttProvider: SttProviderOptionId;
  defaultSttModel: string;
  availableSttProviders: SttProviderOption[];
  sttRuntime: SttRuntimeInfo;
}

export interface RawSttModelOption {
  id: string;
  label: string;
  recommended?: boolean;
  resource_note?: string;
}

export interface RawSttProviderOption {
  id: SttProviderOptionId;
  label: string;
  mode: 'cloud' | 'local' | 'mock';
  description: string;
  recommended_model: string;
  recommendation_reason: string;
  models: RawSttModelOption[];
}

export interface RawAiConfigResponse {
  default_llm_model: string;
  available_llm_models: AiLlmModelOption[];
  default_stt_provider?: SttProviderOptionId;
  default_stt_model?: string;
  available_stt_providers?: RawSttProviderOption[];
  stt_runtime?: {
    device?: string;
    faster_whisper_installed?: boolean;
    whisper_installed?: boolean;
    recommended_compute_type?: string;
  };
}

export interface RawAiHealth {
  status: string;
  service: string;
  version: string;
  default_stt_provider: string;
  default_stt_model?: string;
  stt_device?: string;
  faster_whisper_installed?: boolean;
  default_llm_model: string;
  embedding_provider: string;
  embedding_model: string;
  gemini_key_configured: boolean;
  groq_key_configured: boolean;
}

export interface RawRagStatus {
  course_id: string;
  status: string;
  total_chunks: number;
  total_files: number;
  files: string[];
  embedding_provider?: EmbeddingProviderOption;
  configured_embedding_provider?: EmbeddingProviderOption;
  configured_chunking_strategy?: ChunkingStrategyOption;
  embedding_model: string;
  reranker_provider?: RerankerProviderOption;
  reranker_model: string;
  chunking_strategy?: string;
  hybrid_bm25_active: boolean;
  search_modes_available: string[];
  features: string[];
  warnings?: string[];
  error?: string | null;
}

export interface RawRagIndexResponse {
  course_id: string;
  status: string;
  total_files: number;
  added_or_updated_chunks: number;
  removed_chunks: number;
  total_chunks: number;
  embedding_model: string;
  chunking_strategy?: string;
  warnings?: string[];
  files?: Record<string, 'indexed' | 'unchanged' | 'empty' | 'failed' | 'stale'>;
}

export interface RawRagChunkItem {
  chunk_id: string;
  source: string;
  course_id: string;
  index: number;
  text: string;
  retrieved_by: string;
  dense_sim?: number | null;
  bm25_score?: number | null;
  rrf_score: number;
  rerank_score?: number | null;
  method: string;
  page_start?: number | null;
  page_end?: number | null;
  start_offset?: number | null;
  end_offset?: number | null;
  matched_terms?: string[];
}

export interface RawRagSearchResponse {
  course_id: string;
  query_text: string;
  cleaned_query: string;
  search_mode: string;
  top_k: number;
  results: RawRagChunkItem[];
  formatted_context: string;
}

export interface RawRagIndexJob {
  job_id: string;
  course_id: string;
  status: 'queued' | 'running' | 'completed' | 'failed' | 'cancelled';
  phase: string;
  percent: number;
  message: string;
  current_file?: string | null;
  processed_files: number;
  total_files: number;
  processed_chunks: number;
  total_chunks: number;
  embedding_provider: string;
  chunking_strategy: string;
  elapsed_seconds: number;
  result?: RawRagIndexResponse | null;
  error?: string | null;
}

export interface RawCourseRagConfigResponse {
  course_id: string;
  embedding_provider: EmbeddingProviderOption;
  chunking_strategy: ChunkingStrategyOption;
  embedding_model: string;
  reranker_provider: RerankerProviderOption;
  reranker_model: string;
}

export type AnswerStyleOption = 'short' | 'presentation' | 'detailed';

export interface RawSuggestAnswerResponse {
  course_id: string;
  answer_style?: AnswerStyleOption;
  sample_answer: string;
  suggested_criteria: {
    name: string;
    description: string;
    max_score: number;
  }[];
  rag_references: RawRagChunkItem[];
  used_chunk_ids: string[];
  embedding_provider?: string;
  embedding_model?: string;
  reranker_provider?: string;
  reranker_model?: string;
  llm_model: string;
  status: 'ai_draft';
  notice: string;
  warnings?: string[];
}

export interface RawEvaluationResponse {
  total_score: number;
  max_score: number;
  summary: string;
  criteria: {
    criterion_id: string;
    score: number;
    max_score: number;
    evidence: string;
    missing_or_incorrect: string[];
    error_citations?: {
      error_type: 'incorrect' | 'missing';
      student_claim: string;
      correction: string;
      ref_index?: number | null;
      chunk_id?: string | null;
      source: string;
      section_title?: string;
      page_start?: number | null;
      page_end?: number | null;
      evidence_quote: string;
    }[];
    feedback: string;
  }[];
  strengths: string[];
  weaknesses: string[];
  improvements: string[];
  uncertainty_notes: string[];
  needs_human_review: boolean;
  rag_references: {
    chunk_id: string;
    source: string;
    section_title?: string;
    page_start?: number | null;
    page_end?: number | null;
    retrieved_by: string;
    dense_sim?: number | null;
    rrf_score: number;
    text_preview: string;
  }[];
  metadata: {
    llm_model: string;
    embedding_model: string;
    processing_time_ms: number;
  };
}


export interface RawQuestionGenerateResponse {
  file_name: string;
  total_detected: number;
  valid_count: number;
  error_count: number;
  warning_count: number;
  questions: {
    temp_id: string;
    code: string;
    topic: string;
    title: string;
    content: string;
    sample_answer: string;
    difficulty: 'easy' | 'medium' | 'hard';
    time_limit_seconds: number;
    parent_code?: string | null;
    is_followup?: boolean;
    tags?: string[];
    criteria?: { name: string; description: string; max_score: number }[];
    total_score: number;
    status: 'valid' | 'warning' | 'error';
    errors?: string[];
    warnings?: string[];
    ai_generated_answer?: boolean;
    ai_generated_rubric?: boolean;
    source_citations?: string[];
    source_chunks?: {
      chunk_id?: string;
      source: string;
      course_id?: string;
      index?: number;
      text?: string;
      section_title?: string;
      page_start?: number | null;
      page_end?: number | null;
      citation?: string;
      matched_terms?: string[];
    }[];
  }[];
}


export interface RawStudentHintResponse {
  course_id: string;
  hint_level: 'keywords' | 'outline';
  keywords: string[];
  outline_steps: string[];
  study_references?: string[];
  notice: string;
  llm_model: string;
  warnings?: string[];
}


export interface RawRagChatResponse {
  reply: string;
  citations: {
    source: string;
    section_title?: string;
    page_start?: number | null;
    page_end?: number | null;
    snippet?: string;
  }[];
  used_rag: boolean;
  course_id?: string | null;
  llm_model: string;
  warnings?: string[];
}

export interface OcrWordBox {
  text: string;
  x: number;
  y: number;
  w: number;
  h: number;
  confidence: number;
  block: number;
  paragraph: number;
  line: number;
}

export interface OcrPageLayout {
  page: number;
  type: 'ocr';
  version: number;
  rotation: number;
  imageWidth: number;
  imageHeight: number;
  language: string;
  cached: boolean;
  words: OcrWordBox[];
}
