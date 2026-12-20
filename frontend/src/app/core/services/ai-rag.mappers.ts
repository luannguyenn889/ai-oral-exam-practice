import {
  AiHealthStatus,
  Evaluation,
  QuestionExtractResult,
  RagChatResponse,
  RagChunkResult,
  RagSearchResponse,
  RagStatus,
  RagSuggestAnswerResponse,
  StudentHintResponse,
} from '../../shared/models';
import {
  RagIndexJobStatus,
  RawAiHealth,
  RawEvaluationResponse,
  RawQuestionGenerateResponse,
  RawRagChatResponse,
  RawRagChunkItem,
  RawRagIndexJob,
  RawRagSearchResponse,
  RawRagStatus,
  RawStudentHintResponse,
  RawSuggestAnswerResponse,
} from './ai-rag.models';

export function mapAiHealth(res: RawAiHealth): AiHealthStatus {
  return {
    status: res.status,
    service: res.service,
    version: res.version,
    defaultSttProvider: res.default_stt_provider,
    defaultSttModel: res.default_stt_model,
    sttDevice: res.stt_device,
    fasterWhisperInstalled: res.faster_whisper_installed,
    defaultLlmModel: res.default_llm_model,
    embeddingProvider: res.embedding_provider,
    embeddingModel: res.embedding_model,
    geminiKeyConfigured: res.gemini_key_configured,
    groqKeyConfigured: res.groq_key_configured,
  };
}

export function mapRagStatus(res: RawRagStatus): RagStatus {
  return {
    courseId: res.course_id,
    status: res.status,
    totalChunks: res.total_chunks,
    totalFiles: res.total_files,
    files: res.files || [],
    embeddingProvider: res.embedding_provider,
    configuredEmbeddingProvider: res.configured_embedding_provider,
    configuredChunkingStrategy: res.configured_chunking_strategy,
    warnings: res.warnings || [],
    embeddingModel: res.embedding_model,
    rerankerProvider: res.reranker_provider,
    rerankerModel: res.reranker_model,
    chunkingStrategy: res.chunking_strategy,
    hybridBm25Active: res.hybrid_bm25_active,
    searchModesAvailable: res.search_modes_available || [],
    features: res.features || [],
    error: res.error,
  };
}

export function mapRagChunkResult(r: RawRagChunkItem): RagChunkResult {
  return {
    chunkId: r.chunk_id,
    source: r.source,
    courseId: r.course_id,
    index: r.index,
    text: r.text,
    retrievedBy: r.retrieved_by,
    denseSim: r.dense_sim,
    bm25Score: r.bm25_score,
    rrfScore: r.rrf_score,
    rerankScore: r.rerank_score,
    method: r.method,
    pageStart: r.page_start ?? null,
    pageEnd: r.page_end ?? null,
    startOffset: r.start_offset ?? null,
    endOffset: r.end_offset ?? null,
    matchedTerms: r.matched_terms || [],
  };
}

export function mapIndexJob(res: RawRagIndexJob): RagIndexJobStatus {
  return {
    jobId: res.job_id,
    courseId: res.course_id,
    status: res.status,
    phase: res.phase,
    percent: Number(res.percent) || 0,
    message: res.message || '',
    currentFile: res.current_file ?? null,
    processedFiles: Number(res.processed_files) || 0,
    totalFiles: Number(res.total_files) || 0,
    processedChunks: Number(res.processed_chunks) || 0,
    totalChunks: Number(res.total_chunks) || 0,
    embeddingProvider: res.embedding_provider,
    chunkingStrategy: res.chunking_strategy,
    elapsedSeconds: Number(res.elapsed_seconds) || 0,
    result: res.result
      ? {
          courseId: res.result.course_id,
          status: res.result.status,
          totalFiles: res.result.total_files,
          addedOrUpdatedChunks: res.result.added_or_updated_chunks,
          removedChunks: res.result.removed_chunks,
          totalChunks: res.result.total_chunks,
          embeddingModel: res.result.embedding_model,
          chunkingStrategy: res.result.chunking_strategy,
          warnings: res.result.warnings || [],
          files: res.result.files || {},
        }
      : null,
    error: res.error ?? null,
  };
}

export function mapRagSearchResponse(res: RawRagSearchResponse): RagSearchResponse {
  return {
    courseId: res.course_id,
    queryText: res.query_text,
    cleanedQuery: res.cleaned_query,
    searchMode: res.search_mode,
    topK: res.top_k,
    results: (res.results || []).map(mapRagChunkResult),
    formattedContext: res.formatted_context,
  };
}

export function mapSuggestAnswerResponse(res: RawSuggestAnswerResponse): RagSuggestAnswerResponse {
  return {
    courseId: res.course_id,
    answerStyle: res.answer_style || 'presentation',
    sampleAnswer: res.sample_answer || '',
    suggestedCriteria: (res.suggested_criteria || []).map((c) => ({
      name: c.name,
      description: c.description || '',
      maxScore: Number(c.max_score) || 0,
    })),
    ragReferences: (res.rag_references || []).map(mapRagChunkResult),
    usedChunkIds: res.used_chunk_ids || [],
    embeddingProvider: res.embedding_provider,
    embeddingModel: res.embedding_model,
    rerankerProvider: res.reranker_provider,
    rerankerModel: res.reranker_model,
    llmModel: res.llm_model,
    status: res.status || 'ai_draft',
    notice: res.notice || '',
    warnings: res.warnings || [],
  };
}

export function mapEvaluationResponse(res: RawEvaluationResponse): Evaluation {
  return {
    totalScore: res.total_score,
    maxScore: res.max_score,
    summary: res.summary,
    criteria: (res.criteria || []).map((c) => ({
      criterionId: c.criterion_id,
      score: c.score,
      maxScore: c.max_score,
      evidence: c.evidence,
      missingOrIncorrect: c.missing_or_incorrect || [],
      errorCitations: (c.error_citations || []).map((ec) => ({
        errorType: ec.error_type === 'missing' ? 'missing' : 'incorrect',
        studentClaim: ec.student_claim || '',
        correction: ec.correction || '',
        refIndex: ec.ref_index ?? null,
        chunkId: ec.chunk_id ?? null,
        source: ec.source || '',
        sectionTitle: ec.section_title || '',
        pageStart: ec.page_start ?? null,
        pageEnd: ec.page_end ?? null,
        evidenceQuote: ec.evidence_quote || '',
      })),
      feedback: c.feedback,
    })),
    strengths: res.strengths || [],
    weaknesses: res.weaknesses || [],
    improvements: res.improvements || [],
    uncertaintyNotes: res.uncertainty_notes || [],
    needsHumanReview: res.needs_human_review,
    ragReferences: (res.rag_references || []).map((r) => ({
      chunkId: r.chunk_id,
      source: r.source,
      sectionTitle: r.section_title || '',
      pageStart: r.page_start ?? null,
      pageEnd: r.page_end ?? null,
      retrievedBy: r.retrieved_by,
      denseSim: r.dense_sim,
      rrfScore: r.rrf_score,
      textPreview: r.text_preview,
    })),
    llmModel: res.metadata?.llm_model,
    embeddingModel: res.metadata?.embedding_model,
    processingTimeMs: res.metadata?.processing_time_ms,
  };
}


export function mapQuestionGenerateResponse(
  res: RawQuestionGenerateResponse,
): QuestionExtractResult {
  return {
    fileName: res.file_name,
    totalDetected: res.total_detected,
    validCount: res.valid_count,
    errorCount: res.error_count,
    warningCount: res.warning_count,
    questions: (res.questions || []).map((q) => ({
      tempId: q.temp_id,
      code: q.code,
      topic: q.topic || 'Chung',
      title: q.title,
      content: q.content,
      sampleAnswer: q.sample_answer || '',
      difficulty: q.difficulty || 'medium',
      timeLimitSeconds: q.time_limit_seconds || 180,
      parentCode: q.parent_code ?? null,
      isFollowup: Boolean(q.is_followup),
      tags: q.tags || [],
      criteria: (q.criteria || []).map((c) => ({
        name: c.name,
        description: c.description || '',
        maxScore: Number(c.max_score) || 0,
      })),
      totalScore: Number(q.total_score) || 0,
      status: q.status || 'valid',
      errors: q.errors || [],
      warnings: q.warnings || [],
      aiGeneratedAnswer: Boolean(q.ai_generated_answer),
      aiGeneratedRubric: Boolean(q.ai_generated_rubric),
      sourceCitations: q.source_citations || [],
      sourceChunks: (q.source_chunks || []).map((sc, idx) => ({
        chunkId: sc.chunk_id || `rag-src-${idx}`,
        source: sc.source,
        courseId: sc.course_id || '',
        index: Number(sc.index) || 0,
        text: sc.text || '',
        retrievedBy: 'rag_generate',
        rrfScore: 0,
        method: 'hybrid',
        pageStart: sc.page_start ?? null,
        pageEnd: sc.page_end ?? null,
        matchedTerms: sc.matched_terms || [],
      })),
    })),
  };
}


export function mapStudentHintResponse(res: RawStudentHintResponse): StudentHintResponse {
  return {
    courseId: res.course_id,
    hintLevel: res.hint_level === 'outline' ? 'outline' : 'keywords',
    keywords: res.keywords || [],
    outlineSteps: res.outline_steps || [],
    studyReferences: res.study_references || [],
    notice: res.notice || '',
    llmModel: res.llm_model || '',
    warnings: res.warnings || [],
  };
}


export function mapRagChatResponse(res: RawRagChatResponse): RagChatResponse {
  return {
    reply: res.reply || '',
    citations: (res.citations || []).map((c) => ({
      source: c.source || 'Giáo trình',
      sectionTitle: c.section_title || '',
      pageStart: c.page_start ?? null,
      pageEnd: c.page_end ?? null,
      snippet: c.snippet || '',
    })),
    usedRag: Boolean(res.used_rag),
    courseId: res.course_id ?? null,
    llmModel: res.llm_model || '',
    warnings: res.warnings || [],
  };
}
