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
  } | null;
  error?: string | null;
}

// --- Raw API DTOs from Python AI Service ---

export interface AiLlmModelOption {
  id: string;
  label: string;
}

export interface RawAiConfigResponse {
  default_llm_model: string;
  available_llm_models: AiLlmModelOption[];
}

export interface RawAiHealth {
  status: string;
  service: string;
  version: string;
  default_stt_provider: string;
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
  embedding_model: string;
  reranker_provider?: RerankerProviderOption;
  reranker_model: string;
  chunking_strategy?: string;
  hybrid_bm25_active: boolean;
  search_modes_available: string[];
  features: string[];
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

export interface RawSuggestAnswerResponse {
  course_id: string;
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
