import { Injectable, inject } from '@angular/core';
import { ToastService } from './toast.service';
import { HttpClient, HttpErrorResponse, HttpEvent, HttpEventType } from '@angular/common/http';
import type { OcrPageLayout } from './ai-rag.models';
import { Observable, filter, map, of, tap } from 'rxjs';
import { environment } from '../../../environments/environment';
import { SseFetchError, observeSsePost } from './sse-fetch.util';
import {
  AiHealthStatus,
  AnswerStyleOption,
  Evaluation,
  Question,
  QuestionExtractResult,
  RagChatResponse,
  RagChunkResult,
  RagSearchResponse,
  RagStatus,
  RagSuggestAnswerResponse,
  StudentHintLevel,
  StudentHintResponse,
} from '../../shared/models';
import {
  AiConfigState,
  AiLlmModelOption,
  ChunkingStrategyOption,
  EmbeddingProviderOption,
  RagFileUploadOnlyEvent,
  RagIndexJobStatus,
  RagUploadProgressEvent,
  RawAiConfigResponse,
  RawAiHealth,
  RawCourseRagConfigResponse,
  RawEvaluationResponse,
  RawQuestionGenerateResponse,
  RawRagChatResponse,
  RawRagIndexJob,
  RawRagIndexResponse,
  RawRagSearchResponse,
  RawRagStatus,
  RawStudentHintResponse,
  RawSuggestAnswerResponse,
  RerankerProviderOption,
  SttModelOption,
  SttPipelineResult,
  SttProviderOption,
  SttProviderOptionId,
  SttRuntimeInfo,
} from './ai-rag.models';
import {
  mapAiHealth,
  mapEvaluationResponse,
  mapIndexJob,
  mapQuestionGenerateResponse,
  mapRagChatResponse,
  mapRagSearchResponse,
  mapRagStatus,
  mapStudentHintResponse,
  mapSuggestAnswerResponse,
} from './ai-rag.mappers';

export type {
  AiConfigState,
  AiLlmModelOption,
  ChunkingStrategyOption,
  EmbeddingProviderOption,
  RagFileUploadOnlyEvent,
  RagIndexJobStatus,
  RagUploadProgressEvent,
  RerankerProviderOption,
  SttModelOption,
  SttPipelineResult,
  SttProviderOption,
  SttProviderOptionId,
  SttRuntimeInfo,
};

export interface TtsVoiceOption {
  id: string;
  label: string;
  gender: string;
  locale: string;
}

export interface DocumentPreviewResult {
  courseId: string;
  filename: string;
  sizeBytes: number;
  totalChars: number;
  content: string;
  windowStartPage?: number | null;
  windowEndPage?: number | null;
  pdfPreviewAvailable?: boolean;
  pdfPreviewCached?: boolean;
}

export type TranscriptionStreamStage = 'transcribing' | 'correcting';

export type TranscriptionStreamEvent =
  | { type: 'stage'; stage: TranscriptionStreamStage; provider?: string }
  | { type: 'segment'; start: number; end: number; text: string }
  | { type: 'result'; result: SttPipelineResult };

export type EvaluationStreamStage =
  | 'retrieving_rag'
  | 'grading_rubric'
  | 'verifying_citations';

export type EvaluationStreamEvent =
  | { type: 'stage'; stage: EvaluationStreamStage }
  | { type: 'result'; result: Evaluation };

export const AI_HTTP_ERROR_MESSAGES: Record<number, string> = {
  401: 'Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.',
  403: 'Bạn không có quyền sử dụng chức năng này.',
  413: 'Tệp âm thanh vượt quá dung lượng cho phép.',
  429: 'Bạn đã vượt quá giới hạn sử dụng. Vui lòng thử lại sau.',
  503: 'Dịch vụ xác thực tạm thời không khả dụng.',
};

export function extractAiHttpStatus(err: unknown): number | null {
  if (err instanceof HttpErrorResponse) return err.status;
  if (err instanceof SseFetchError) return err.code || null;
  if (err && typeof err === 'object') {
    const record = err as { status?: unknown; code?: unknown };
    if (typeof record.status === 'number') return record.status;
    if (typeof record.code === 'number') return record.code;
  }
  return null;
}

export function formatAiHttpError(err: unknown, fallbackMessage: string): string {
  const status = extractAiHttpStatus(err);
  if (status !== null && AI_HTTP_ERROR_MESSAGES[status]) {
    return AI_HTTP_ERROR_MESSAGES[status];
  }
  if (err instanceof HttpErrorResponse) {
    const detail = (err.error as { detail?: unknown; message?: unknown } | null)?.detail;
    if (typeof detail === 'string' && detail.trim()) return detail;
  }
  if (err instanceof Error && err.message.trim()) {
    return err.message;
  }
  return fallbackMessage;
}

@Injectable({
  providedIn: 'root',
})
export class AiRagService {
  private readonly ocrLayoutCache = new Map<string, OcrPageLayout>();

  deriveOcrLayoutUrl(pdfUrl: string): string | null {
    const url = pdfUrl.split(/[?#]/)[0];
    return url.startsWith(this.aiUrl + '/ai/rag/documents/') && /\.pdf$/i.test(url)
      ? url + '/ocr-layout' : null;
  }

  deriveLocatePdfPageUrl(pdfUrl: string): string | null {
    const clean = (pdfUrl || '').split(/[?#]/)[0].trim();
    if (!clean.startsWith(`${this.aiUrl}/ai/rag/documents/`)) return null;
    if (clean.endsWith('/preview-pdf')) {
      return `${clean.slice(0, -'/preview-pdf'.length)}/locate-pdf-page`;
    }
    if (/\.pdf$/i.test(clean)) {
      return `${clean}/locate-pdf-page`;
    }
    return null;
  }

  locatePdfPage(
    url: string,
    excerpt: string,
    positionRatio?: number | null,
  ): Observable<{ found: boolean; page: number | null; totalPages: number }> {
    return this.http
      .post<{
        found: boolean;
        page?: number | null;
        total_pages?: number;
      }>(url, {
        excerpt: excerpt.slice(0, 3500),
        ...(positionRatio !== null && positionRatio !== undefined && positionRatio >= 0 && positionRatio <= 1
          ? { position_ratio: positionRatio }
          : {}),
      })
      .pipe(
        map((res) => ({
          found: Boolean(res.found),
          page: res.page ?? null,
          totalPages: res.total_pages ?? 0,
        })),
      );
  }

  getDocumentOcrLayout(url: string, page: number): Observable<OcrPageLayout> {
    const key = url + '?page=' + page;
    const hit = this.ocrLayoutCache.get(key);
    if (hit) {
      this.ocrLayoutCache.delete(key);
      this.ocrLayoutCache.set(key, hit);
      return of(hit);
    }
    type Response = Omit<OcrPageLayout, 'imageWidth' | 'imageHeight'> &
      { image_width: number; image_height: number };
    return this.http.get<Response>(url, { params: { page } }).pipe(
      map(({ image_width, image_height, ...layout }) => ({
        ...layout, imageWidth: image_width, imageHeight: image_height,
      })),
      tap(layout => {
        this.ocrLayoutCache.set(key, layout);
        if (this.ocrLayoutCache.size > 20) {
          this.ocrLayoutCache.delete(this.ocrLayoutCache.keys().next().value!);
        }
      }),
    );
  }

  private http = inject(HttpClient);
  private readonly toast = inject(ToastService);
  private readonly aiUrl = environment.aiServiceUrl || 'http://localhost:8000';
  private readonly previewCache = new Map<string, DocumentPreviewResult>();
  private readonly previewCacheMax = 30;

  getHealth(): Observable<AiHealthStatus> {
    return this.http.get<RawAiHealth>(`${this.aiUrl}/ai/health`).pipe(map(mapAiHealth));
  }

  private mapAiConfigResponse(res: RawAiConfigResponse): AiConfigState {
    return {
      defaultLlmModel: res.default_llm_model,
      availableLlmModels: res.available_llm_models || [],
      defaultSttProvider: (res.default_stt_provider || 'groq') as SttProviderOptionId,
      defaultSttModel: res.default_stt_model || '',
      availableSttProviders: (res.available_stt_providers || []).map((p) => ({
        id: p.id,
        label: p.label,
        mode: p.mode,
        description: p.description,
        recommendedModel: p.recommended_model,
        recommendationReason: p.recommendation_reason,
        models: (p.models || []).map((m) => ({
          id: m.id,
          label: m.label,
          recommended: Boolean(m.recommended),
          resourceNote: m.resource_note || '',
        })),
      })),
      sttRuntime: {
        device: res.stt_runtime?.device || 'cpu',
        fasterWhisperInstalled: Boolean(res.stt_runtime?.faster_whisper_installed),
        whisperInstalled: Boolean(res.stt_runtime?.whisper_installed),
        recommendedComputeType: res.stt_runtime?.recommended_compute_type || 'int8',
      },
    };
  }

  getAiConfig(): Observable<AiConfigState> {
    return this.http
      .get<RawAiConfigResponse>(`${this.aiUrl}/ai/config`)
      .pipe(map((res) => this.mapAiConfigResponse(res)));
  }

  updateAiConfig(
    config:
      | string
      | {
          defaultLlmModel?: string;
          defaultSttProvider?: SttProviderOptionId;
          defaultSttModel?: string;
        },
  ): Observable<AiConfigState> {
    const body: Record<string, string> = {};
    if (typeof config === 'string') {
      body['default_llm_model'] = config;
    } else {
      if (config.defaultLlmModel !== undefined) {
        body['default_llm_model'] = config.defaultLlmModel;
      }
      if (config.defaultSttProvider !== undefined) {
        body['default_stt_provider'] = config.defaultSttProvider;
      }
      if (config.defaultSttModel !== undefined) {
        body['default_stt_model'] = config.defaultSttModel;
      }
    }
    return this.http
      .put<RawAiConfigResponse>(`${this.aiUrl}/ai/config`, body)
      .pipe(map((res) => this.mapAiConfigResponse(res)));
  }

  getRagStatus(
    courseId = 'IT2030',
    embeddingProvider?: EmbeddingProviderOption,
  ): Observable<RagStatus> {
    const params: Record<string, string> = { course_id: courseId };
    if (embeddingProvider) {
      params['embedding_provider'] = embeddingProvider;
    }
    return this.http
      .get<RawRagStatus>(`${this.aiUrl}/ai/rag/status`, { params })
      .pipe(map(mapRagStatus));
  }

  updateCourseRagConfig(
    courseId: string,
    config: {
      embeddingProvider?: EmbeddingProviderOption;
      chunkingStrategy?: ChunkingStrategyOption;
      rerankerProvider?: RerankerProviderOption;
    },
  ): Observable<{
    courseId: string;
    embeddingProvider: EmbeddingProviderOption;
    chunkingStrategy: ChunkingStrategyOption;
    embeddingModel: string;
    rerankerProvider: RerankerProviderOption;
    rerankerModel: string;
  }> {
    return this.http
      .put<RawCourseRagConfigResponse>(
        `${this.aiUrl}/ai/rag/courses/${encodeURIComponent(courseId)}/config`,
        {
          ...(config.embeddingProvider ? { embedding_provider: config.embeddingProvider } : {}),
          ...(config.chunkingStrategy ? { chunking_strategy: config.chunkingStrategy } : {}),
          ...(config.rerankerProvider ? { reranker_provider: config.rerankerProvider } : {}),
        },
      )
      .pipe(
        map((res) => ({
          courseId: res.course_id,
          embeddingProvider: res.embedding_provider,
          chunkingStrategy: res.chunking_strategy,
          embeddingModel: res.embedding_model,
          rerankerProvider: res.reranker_provider,
          rerankerModel: res.reranker_model,
        })),
      );
  }

  indexCourseDocuments(
    courseId = 'IT2030',
    forceReindex = false,
    embeddingProvider?: EmbeddingProviderOption,
    chunkingStrategy?: ChunkingStrategyOption,
  ): Observable<{
    courseId: string;
    status: string;
    totalFiles: number;
    addedOrUpdatedChunks: number;
    totalChunks: number;
    embeddingModel: string;
    chunkingStrategy?: string;
  }> {
    return this.http
      .post<RawRagIndexResponse>(`${this.aiUrl}/ai/rag/index`, {
        course_id: courseId,
        force_reindex: forceReindex,
        ...(embeddingProvider ? { embedding_provider: embeddingProvider } : {}),
        ...(chunkingStrategy ? { chunking_strategy: chunkingStrategy } : {}),
      })
      .pipe(
        map((res) => ({
          courseId: res.course_id,
          status: res.status,
          totalFiles: res.total_files,
          addedOrUpdatedChunks: res.added_or_updated_chunks,
          totalChunks: res.total_chunks,
          embeddingModel: res.embedding_model,
          chunkingStrategy: res.chunking_strategy,
        })),
      );
  }

  startIndexCourseDocumentsJob(
    courseId = 'IT2030',
    forceReindex = false,
    embeddingProvider?: EmbeddingProviderOption,
    chunkingStrategy?: ChunkingStrategyOption,
  ): Observable<RagIndexJobStatus> {
    return this.http
      .post<RawRagIndexJob>(`${this.aiUrl}/ai/rag/index/start`, {
        course_id: courseId,
        force_reindex: forceReindex,
        ...(embeddingProvider ? { embedding_provider: embeddingProvider } : {}),
        ...(chunkingStrategy ? { chunking_strategy: chunkingStrategy } : {}),
      })
      .pipe(map(mapIndexJob));
  }

  getIndexJobStatus(jobId: string): Observable<RagIndexJobStatus> {
    return this.http
      .get<RawRagIndexJob>(`${this.aiUrl}/ai/rag/index/jobs/${encodeURIComponent(jobId)}`)
      .pipe(map(mapIndexJob));
  }

  cancelIndexJob(jobId: string): Observable<RagIndexJobStatus> {
    return this.http
      .post<RawRagIndexJob>(
        `${this.aiUrl}/ai/rag/index/jobs/${encodeURIComponent(jobId)}/cancel`,
        {},
      )
      .pipe(map(mapIndexJob));
  }

  getActiveIndexJob(
    courseId: string,
    embeddingProvider?: EmbeddingProviderOption,
  ): Observable<RagIndexJobStatus | null> {
    const params: Record<string, string> = { course_id: courseId };
    if (embeddingProvider) {
      params['embedding_provider'] = embeddingProvider;
    }
    return this.http
      .get<RawRagIndexJob | null>(`${this.aiUrl}/ai/rag/index/active`, { params })
      .pipe(map((res) => (res ? mapIndexJob(res) : null)));
  }

  uploadCourseDocument(
    courseId: string,
    file: File,
    forceReindex = false,
    embeddingProvider?: EmbeddingProviderOption,
    chunkingStrategy?: ChunkingStrategyOption,
  ): Observable<{
    courseId: string;
    status: string;
    totalFiles: number;
    addedOrUpdatedChunks: number;
    totalChunks: number;
  }> {
    const formData = this.buildUploadFormData(
      courseId,
      file,
      forceReindex,
      embeddingProvider,
      chunkingStrategy,
    );
    return this.http.post<RawRagIndexResponse>(`${this.aiUrl}/ai/rag/upload`, formData).pipe(
      map((res) => ({
        courseId: res.course_id,
        status: res.status,
        totalFiles: res.total_files,
        addedOrUpdatedChunks: res.added_or_updated_chunks,
        totalChunks: res.total_chunks,
      })),
    );
  }

  uploadCourseDocumentWithProgress(
    courseId: string,
    file: File,
    forceReindex = false,
    embeddingProvider?: EmbeddingProviderOption,
    chunkingStrategy?: ChunkingStrategyOption,
  ): Observable<RagUploadProgressEvent> {
    const formData = this.buildUploadFormData(
      courseId,
      file,
      forceReindex,
      embeddingProvider,
      chunkingStrategy,
    );

    return this.http
      .post<RawRagIndexResponse>(`${this.aiUrl}/ai/rag/upload`, formData, {
        reportProgress: true,
        observe: 'events',
      })
      .pipe(
        map((event: HttpEvent<RawRagIndexResponse>): RagUploadProgressEvent | null => {
          if (event.type === HttpEventType.Sent) {
            return { phase: 'uploading', uploadPercent: 0 };
          }
          if (event.type === HttpEventType.UploadProgress) {
            const pct = event.total
              ? Math.min(100, Math.round((100 * event.loaded) / event.total))
              : 0;
            return {
              phase: pct >= 100 ? 'processing' : 'uploading',
              uploadPercent: pct,
            };
          }
          if (event.type === HttpEventType.Response && event.body) {
            this.invalidateDocumentPreviewCache(courseId, file.name);
            const res = event.body;
            return {
              phase: 'done',
              uploadPercent: 100,
              result: {
                courseId: res.course_id,
                status: res.status,
                totalFiles: res.total_files,
                addedOrUpdatedChunks: res.added_or_updated_chunks,
                totalChunks: res.total_chunks,
              },
            };
          }
          return null;
        }),
        filter((ev): ev is RagUploadProgressEvent => ev !== null),
      );
  }

  uploadCourseFileOnlyWithProgress(
    courseId: string,
    file: File,
  ): Observable<RagFileUploadOnlyEvent> {
    const formData = new FormData();
    formData.append('course_id', courseId);
    formData.append('file', file, file.name);

    return this.http
      .post<{
        course_id: string;
        filename: string;
        size_bytes: number;
        status: string;
      }>(`${this.aiUrl}/ai/rag/upload/file`, formData, {
        reportProgress: true,
        observe: 'events',
      })
      .pipe(
        map(
          (
            event: HttpEvent<{
              course_id: string;
              filename: string;
              size_bytes: number;
              status: string;
            }>,
          ): RagFileUploadOnlyEvent | null => {
            if (event.type === HttpEventType.Sent) {
              return { phase: 'uploading', uploadPercent: 0 };
            }
            if (event.type === HttpEventType.UploadProgress) {
              const pct = event.total
                ? Math.min(100, Math.round((100 * event.loaded) / event.total))
                : 0;
              return { phase: 'uploading', uploadPercent: pct };
            }
            if (event.type === HttpEventType.Response && event.body) {
              this.invalidateDocumentPreviewCache(courseId, file.name);
              const res = event.body;
              return {
                phase: 'uploaded',
                uploadPercent: 100,
                result: {
                  courseId: res.course_id,
                  filename: res.filename,
                  sizeBytes: res.size_bytes,
                  status: res.status,
                },
              };
            }
            return null;
          },
        ),
        filter((ev): ev is RagFileUploadOnlyEvent => ev !== null),
      );
  }

  private buildUploadFormData(
    courseId: string,
    file: File,
    forceReindex: boolean,
    embeddingProvider?: EmbeddingProviderOption,
    chunkingStrategy?: ChunkingStrategyOption,
  ): FormData {
    const formData = new FormData();
    formData.append('course_id', courseId);
    formData.append('force_reindex', String(forceReindex));
    if (embeddingProvider) {
      formData.append('embedding_provider', embeddingProvider);
    }
    if (chunkingStrategy) {
      formData.append('chunking_strategy', chunkingStrategy);
    }
    formData.append('file', file, file.name);
    return formData;
  }

  getAuthHeaders(): Record<string, string> {
    if (typeof localStorage === 'undefined') return {};
    const token = localStorage.getItem('oral_exam_access_token');
    return token ? { Authorization: `Bearer ${token}` } : {};
  }

  getServerDocumentUrl(courseId: string, filename: string): string {
    return `${this.aiUrl}/ai/rag/documents/${encodeURIComponent(courseId)}/${encodeURIComponent(filename)}`;
  }

  downloadDocument(event: MouseEvent, url: string, fallbackName?: string): void {
    event.preventDefault();
    const [fileUrl] = url.split('#', 2);
    if (!fileUrl.startsWith(`${this.aiUrl}/ai/rag/documents/`)) return;

    this.http.get(fileUrl, { params: { download: 'true' }, responseType: 'blob' }).subscribe({
      next: (blob) => {
        const objectUrl = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = objectUrl;
        const decoded = decodeURIComponent(fileUrl.split('/').pop() || fallbackName || 'tai-lieu');
        link.download = fallbackName || decoded.split('/').pop() || 'tai-lieu';
        link.click();
        setTimeout(() => URL.revokeObjectURL(objectUrl), 60_000);
      },
      error: () => {
        this.toast.error('Không tải được tài liệu. Vui lòng kiểm tra phiên đăng nhập và quyền truy cập.');
      },
    });
  }

  openDocument(event: MouseEvent, url: string): void {
    event.preventDefault();
    const [fileUrl, fragment] = url.split('#', 2);
    if (!fileUrl.startsWith(`${this.aiUrl}/ai/rag/documents/`)) return;

    const tab = window.open('', '_blank');
    if (tab) tab.opener = null;
    this.http.get(fileUrl, { responseType: 'blob' }).subscribe({
      next: (blob) => {
        const objectUrl = URL.createObjectURL(blob);
        if (tab && !tab.closed) {
          tab.location.replace(fragment ? `${objectUrl}#${fragment}` : objectUrl);
        } else {
          const link = document.createElement('a');
          link.href = objectUrl;
          link.download = decodeURIComponent(fileUrl.split('/').pop() || 'tai-lieu').split('/').pop() || 'tai-lieu';
          link.click();
        }
        setTimeout(() => URL.revokeObjectURL(objectUrl), 60_000);
      },
      error: () => {
        tab?.close();
        this.toast.error('Không mở được tài liệu. Vui lòng kiểm tra phiên đăng nhập và quyền truy cập.');
      },
    });
  }

  getChunkDocumentUrl(
    courseId: string,
    chunk: Pick<RagChunkResult, 'source' | 'pageStart'>,
  ): string {
    const base = this.getServerDocumentUrl(courseId, chunk.source);
    if (chunk.source.trim().toLowerCase().endsWith('.pdf') && chunk.pageStart) {
      return `${base}#page=${chunk.pageStart}`;
    }
    return base;
  }

  getDocumentPdfPreviewUrl(
    courseId: string,
    filename: string,
    pageStart?: number | null,
  ): string {
    const lower = (filename || '').trim().toLowerCase();
    const base = this.getServerDocumentUrl(courseId, filename);
    let url = '';
    if (lower.endsWith('.pdf')) {
      url = base;
    } else if (lower.endsWith('.docx') || lower.endsWith('.pptx')) {
      url = `${base}/preview-pdf`;
    } else {
      return '';
    }
    return pageStart && pageStart >= 1 ? `${url}#page=${pageStart}` : url;
  }

  invalidateDocumentPreviewCache(courseId: string, filename?: string): void {
    const normCourse = (courseId || '').trim().toUpperCase();
    const prefix = filename ? `${normCourse}::${filename}::` : `${normCourse}::`;
    for (const key of Array.from(this.previewCache.keys())) {
      if (key.startsWith(prefix)) {
        this.previewCache.delete(key);
      }
    }
    const urlSegment = `/ai/rag/documents/${encodeURIComponent(courseId)}/${filename ? encodeURIComponent(filename) : ''}`;
    for (const key of this.ocrLayoutCache.keys()) {
      if (key.includes(urlSegment)) this.ocrLayoutCache.delete(key);
    }
  }

  fetchPdfBinary(url: string): Observable<ArrayBuffer> {
    const cleanUrl = (url || '').split('#')[0].trim();
    return this.http.get(cleanUrl, {
      responseType: 'arraybuffer',
    });
  }

  previewCourseDocument(
    courseId: string,
    filename: string,
    options?: { aroundPage?: number | null; pageRadius?: number },
  ): Observable<DocumentPreviewResult> {
    const aroundPage =
      options?.aroundPage && options.aroundPage >= 1 ? Math.floor(options.aroundPage) : null;
    const pageRadius = options?.pageRadius ?? 3;
    const cacheKey = `${(courseId || '').trim().toUpperCase()}::${filename}::${aroundPage ?? 'all'}::${aroundPage !== null ? pageRadius : 0}`;
    const cached = this.previewCache.get(cacheKey);
    if (cached) {
      // Đưa lên cuối để giữ LRU đơn giản
      this.previewCache.delete(cacheKey);
      this.previewCache.set(cacheKey, cached);
      return of(cached);
    }

    const params: Record<string, string> = {};
    if (aroundPage !== null) {
      params['around_page'] = String(aroundPage);
      params['page_radius'] = String(pageRadius);
    }

    return this.http
      .get<{
        course_id: string;
        filename: string;
        size_bytes: number;
        total_chars: number;
        content: string;
        window_start_page?: number | null;
        window_end_page?: number | null;
        pdf_preview_available?: boolean;
        pdf_preview_cached?: boolean;
      }>(
        `${this.aiUrl}/ai/rag/documents/${encodeURIComponent(courseId)}/${encodeURIComponent(filename)}/preview`,
        { params },
      )
      .pipe(
        map((res) => ({
          courseId: res.course_id,
          filename: res.filename,
          sizeBytes: res.size_bytes,
          totalChars: res.total_chars,
          content: res.content,
          windowStartPage: res.window_start_page ?? null,
          windowEndPage: res.window_end_page ?? null,
          pdfPreviewAvailable: Boolean(res.pdf_preview_available),
          pdfPreviewCached:
            res.pdf_preview_cached !== undefined
              ? Boolean(res.pdf_preview_cached)
              : filename.trim().toLowerCase().endsWith('.pdf'),
        })),
        tap((mapped) => {
          this.previewCache.set(cacheKey, mapped);
          if (this.previewCache.size > this.previewCacheMax) {
            const oldestKey = this.previewCache.keys().next().value;
            if (oldestKey) this.previewCache.delete(oldestKey);
          }
        }),
      );
  }

  deleteCourseDocument(
    courseId: string,
    filename: string,
  ): Observable<{
    courseId: string;
    status: string;
    totalFiles: number;
    totalChunks: number;
  }> {
    return this.http
      .delete<RawRagIndexResponse>(
        `${this.aiUrl}/ai/rag/documents/${encodeURIComponent(courseId)}/${encodeURIComponent(filename)}`,
      )
      .pipe(
        tap(() => this.invalidateDocumentPreviewCache(courseId, filename)),
        map((res) => ({
          courseId: res.course_id,
          status: res.status,
          totalFiles: res.total_files,
          totalChunks: res.total_chunks,
        })),
      );
  }

  searchCourseDocuments(params: {
    courseId: string;
    queryText: string;
    topK?: number;
    searchMode?: 'hybrid' | 'dense' | 'bm25';
    useRerank?: boolean;
    embeddingProvider?: EmbeddingProviderOption;
  }): Observable<RagSearchResponse> {
    return this.http
      .post<RawRagSearchResponse>(`${this.aiUrl}/ai/rag/search`, {
        course_id: params.courseId,
        query_text: params.queryText,
        top_k: params.topK ?? 3,
        search_mode: params.searchMode ?? 'hybrid',
        use_rerank: params.useRerank ?? true,
        ...(params.embeddingProvider ? { embedding_provider: params.embeddingProvider } : {}),
      })
      .pipe(map(mapRagSearchResponse));
  }

  suggestReferenceAnswer(params: {
    courseId: string;
    question: string;
    topic?: string;
    referenceAnswer?: string;
    answerStyle?: 'short' | 'presentation' | 'detailed';
    topK?: number;
    searchMode?: 'hybrid' | 'dense' | 'bm25';
    includeRubric?: boolean;
    selectedChunkIds?: string[];
    embeddingProvider?: EmbeddingProviderOption;
    rerankerProvider?: RerankerProviderOption;
  }): Observable<RagSuggestAnswerResponse> {
    return this.http
      .post<RawSuggestAnswerResponse>(`${this.aiUrl}/ai/rag/suggest-answer`, {
        course_id: params.courseId,
        question: params.question,
        topic: params.topic || null,
        reference_answer: params.referenceAnswer || null,
        answer_style: params.answerStyle ?? 'presentation',
        top_k: params.topK ?? 4,
        search_mode: params.searchMode ?? 'hybrid',
        include_rubric: params.includeRubric ?? false,
        ...(params.selectedChunkIds !== undefined
          ? { selected_chunk_ids: params.selectedChunkIds }
          : {}),
        ...(params.embeddingProvider ? { embedding_provider: params.embeddingProvider } : {}),
        ...(params.rerankerProvider ? { reranker_provider: params.rerankerProvider } : {}),
      })
      .pipe(map(mapSuggestAnswerResponse));
  }

  generateQuestionsFromRag(params: {
    courseId: string;
    topic?: string;
    sourceFiles?: string[];
    numQuestions?: number;
    difficulty?: 'mixed' | 'easy' | 'medium' | 'hard';
    answerStyle?: AnswerStyleOption;
    includeRubric?: boolean;
  }): Observable<QuestionExtractResult> {
    return this.http
      .post<RawQuestionGenerateResponse>(`${this.aiUrl}/ai/questions/generate-from-rag`, {
        course_id: params.courseId,
        topic: params.topic?.trim() || null,
        source_files:
          params.sourceFiles && params.sourceFiles.length > 0 ? params.sourceFiles : null,
        num_questions: params.numQuestions ?? 5,
        difficulty: params.difficulty ?? 'mixed',
        answer_style: params.answerStyle ?? 'presentation',
        include_rubric: params.includeRubric ?? true,
      })
      .pipe(map(mapQuestionGenerateResponse));
  }

  getStudentHint(params: {
    courseId: string;
    question: string;
    topic?: string;
    referenceAnswer?: string;
    rubric?: { name: string; description: string }[];
    hintLevel: StudentHintLevel;
  }): Observable<StudentHintResponse> {
    return this.http
      .post<RawStudentHintResponse>(`${this.aiUrl}/ai/rag/student-hint`, {
        course_id: params.courseId,
        question: params.question,
        topic: params.topic || null,
        reference_answer: params.referenceAnswer || null,
        rubric: params.rubric || [],
        hint_level: params.hintLevel,
      })
      .pipe(map(mapStudentHintResponse));
  }

  chatWithAssistant(params: {
    message: string;
    history?: { role: 'user' | 'assistant'; content: string }[];
    userRole: 'student' | 'instructor' | 'admin';
    courseId?: string | null;
    useRag?: boolean;
    inExamRoom?: boolean;
  }): Observable<RagChatResponse> {
    return this.http
      .post<RawRagChatResponse>(`${this.aiUrl}/ai/rag/chat`, {
        message: params.message,
        history: (params.history || []).slice(-8),
        user_role: params.userRole,
        course_id: params.courseId || null,
        use_rag: params.useRag ?? true,
        in_exam_room: params.inExamRoom ?? false,
      })
      .pipe(map(mapRagChatResponse));
  }

  transcribeUploadedAudio(
    audioBlob: Blob,
    questionText: string,
    rubricSummary: string,
    sttProvider?: SttProviderOptionId,
    enableSpellCorrection = true,
    sttModelName?: string,
  ): Observable<SttPipelineResult> {
    const formData = new FormData();
    const ext = audioBlob.type.includes('wav')
      ? 'wav'
      : audioBlob.type.includes('mp3') || audioBlob.type.includes('mpeg')
        ? 'mp3'
        : 'webm';
    formData.append('file', audioBlob, `recording.${ext}`);
    formData.append('question_text', questionText);
    formData.append('rubric_summary', rubricSummary);
    if (sttProvider) {
      formData.append('stt_provider', sttProvider);
    }
    if (sttModelName) {
      formData.append('stt_model_name', sttModelName);
    }
    formData.append('enable_spell_correction', String(enableSpellCorrection));

    return this.http
      .post<{
        raw_transcript: string;
        corrected_transcript: string;
        duration_seconds: number;
        stt_model: string;
        correction_model: string;
        processing_time_ms: number;
      }>(`${this.aiUrl}/ai/transcriptions/upload`, formData)
      .pipe(
        map((res) => ({
          rawTranscript: res.raw_transcript,
          correctedTranscript: res.corrected_transcript,
          durationSeconds: res.duration_seconds,
          sttModel: res.stt_model,
          correctionModel: res.correction_model,
          processingTimeMs: res.processing_time_ms,
        })),
      );
  }

  transcribeUploadedAudioStream(params: {
    audioBlob: Blob;
    questionText: string;
    rubricSummary: string;
    courseId?: string;
    sessionId?: string;
    sttProvider?: SttProviderOptionId;
    enableSpellCorrection?: boolean;
    sttModelName?: string;
  }): Observable<TranscriptionStreamEvent> {
    const formData = new FormData();
    const ext = params.audioBlob.type.includes('wav')
      ? 'wav'
      : params.audioBlob.type.includes('mp3') || params.audioBlob.type.includes('mpeg')
        ? 'mp3'
        : 'webm';
    formData.append('file', params.audioBlob, `recording.${ext}`);
    formData.append('question_text', params.questionText);
    formData.append('rubric_summary', params.rubricSummary);
    if (params.courseId) {
      formData.append('course_id', params.courseId);
    }
    if (params.sessionId) {
      formData.append('session_id', params.sessionId);
    }
    if (params.sttProvider) {
      formData.append('stt_provider', params.sttProvider);
    }
    if (params.sttModelName) {
      formData.append('stt_model_name', params.sttModelName);
    }
    formData.append('enable_spell_correction', String(params.enableSpellCorrection ?? true));

    return observeSsePost(`${this.aiUrl}/ai/transcriptions/upload/stream`, { body: formData }).pipe(
      map((msg): TranscriptionStreamEvent | null => {
        if (msg.event === 'stage' && msg.data && typeof msg.data === 'object') {
          const payload = msg.data as { stage?: string; provider?: string };
          if (payload.stage === 'transcribing' || payload.stage === 'correcting') {
            return { type: 'stage', stage: payload.stage, provider: payload.provider };
          }
        }
        if (msg.event === 'segment' && msg.data && typeof msg.data === 'object') {
          const payload = msg.data as { start?: number; end?: number; text?: string };
          if (typeof payload.text === 'string') {
            return {
              type: 'segment',
              start: Number(payload.start) || 0,
              end: Number(payload.end) || 0,
              text: payload.text,
            };
          }
        }
        if (msg.event === 'result' && msg.data && typeof msg.data === 'object') {
          const res = msg.data as {
            raw_transcript: string;
            corrected_transcript: string;
            duration_seconds: number;
            stt_model: string;
            correction_model: string;
            processing_time_ms: number;
          };
          return {
            type: 'result',
            result: {
              rawTranscript: res.raw_transcript,
              correctedTranscript: res.corrected_transcript,
              durationSeconds: res.duration_seconds,
              sttModel: res.stt_model,
              correctionModel: res.correction_model,
              processingTimeMs: res.processing_time_ms,
            },
          };
        }
        return null;
      }),
      filter((event): event is TranscriptionStreamEvent => event !== null),
    );
  }

  correctTranscript(
    transcript: string,
    questionText: string,
    rubricSummary: string,
  ): Observable<{ rawTranscript: string; correctedTranscript: string; correctionModel: string }> {
    return this.http
      .post<{
        raw_transcript: string;
        corrected_transcript: string;
        correction_model: string;
      }>(`${this.aiUrl}/ai/transcriptions/correct`, {
        transcript,
        question_text: questionText,
        rubric_summary: rubricSummary,
      })
      .pipe(
        map((res) => ({
          rawTranscript: res.raw_transcript,
          correctedTranscript: res.corrected_transcript,
          correctionModel: res.correction_model,
        })),
      );
  }

  evaluateSubmission(params: {
    sessionId: string;
    courseId: string;
    question: Question;
    transcript: string;
    enableRag?: boolean;
    searchMode?: 'hybrid' | 'dense' | 'bm25';
    topK?: number;
    useRerank?: boolean;
    embeddingProvider?: EmbeddingProviderOption;
  }): Observable<Evaluation> {
    const rubricItems = (params.question.rubric?.criteria || []).map((c) => ({
      criterion_id: c.id,
      name: c.name,
      description: c.description,
      max_score: c.maxScore,
    }));

    return this.http
      .post<RawEvaluationResponse>(`${this.aiUrl}/ai/evaluations`, {
        session_id: params.sessionId,
        course_id: params.courseId || 'IT2030',
        question: params.question.content,
        reference_answer: params.question.sampleAnswer || '',
        transcript: params.transcript,
        rubric: rubricItems,
        rag_config: {
          enabled: params.enableRag ?? true,
          search_mode: params.searchMode ?? 'hybrid',
          top_k: params.topK ?? 3,
          use_rerank: params.useRerank ?? true,
          ...(params.embeddingProvider ? { embedding_provider: params.embeddingProvider } : {}),
        },
      })
      .pipe(map(mapEvaluationResponse));
  }

  evaluateSubmissionStream(params: {
    sessionId: string;
    courseId: string;
    question: Question;
    transcript: string;
    enableRag?: boolean;
    searchMode?: 'hybrid' | 'dense' | 'bm25';
    topK?: number;
    useRerank?: boolean;
    embeddingProvider?: EmbeddingProviderOption;
  }): Observable<EvaluationStreamEvent> {
    const rubricItems = (params.question.rubric?.criteria || []).map((c) => ({
      criterion_id: c.id,
      name: c.name,
      description: c.description,
      max_score: c.maxScore,
    }));

    const payload = {
      session_id: params.sessionId,
      course_id: params.courseId || 'IT2030',
      question: params.question.content,
      reference_answer: params.question.sampleAnswer || '',
      transcript: params.transcript,
      rubric: rubricItems,
      rag_config: {
        enabled: params.enableRag ?? true,
        search_mode: params.searchMode ?? 'hybrid',
        top_k: params.topK ?? 3,
        use_rerank: params.useRerank ?? true,
        ...(params.embeddingProvider ? { embedding_provider: params.embeddingProvider } : {}),
      },
    };

    return observeSsePost(`${this.aiUrl}/ai/evaluations/stream`, {
      body: JSON.stringify(payload),
      contentType: 'application/json',
    }).pipe(
      map((msg): EvaluationStreamEvent | null => {
        if (msg.event === 'stage' && msg.data && typeof msg.data === 'object') {
          const stagePayload = msg.data as { stage?: string };
          if (
            stagePayload.stage === 'retrieving_rag' ||
            stagePayload.stage === 'grading_rubric' ||
            stagePayload.stage === 'verifying_citations'
          ) {
            return { type: 'stage', stage: stagePayload.stage };
          }
        }
        if (msg.event === 'result' && msg.data && typeof msg.data === 'object') {
          return {
            type: 'result',
            result: mapEvaluationResponse(msg.data as RawEvaluationResponse),
          };
        }
        return null;
      }),
      filter((event): event is EvaluationStreamEvent => event !== null),
    );
  }

  getTtsVoices(): Observable<{ defaultVoice: string; voices: TtsVoiceOption[] }> {
    return this.http
      .get<{ default_voice: string; voices: TtsVoiceOption[] }>(`${this.aiUrl}/ai/tts/voices`)
      .pipe(
        map((res) => ({
          defaultVoice: res.default_voice,
          voices: res.voices || [],
        })),
      );
  }

  synthesizeSpeech(params: {
    text: string;
    voice?: string;
    rate?: string;
  }): Observable<Blob> {
    return this.http.post(
      `${this.aiUrl}/ai/tts`,
      {
        text: params.text,
        ...(params.voice ? { voice: params.voice } : {}),
        ...(params.rate ? { rate: params.rate } : {}),
      },
      { responseType: 'blob' },
    );
  }
}
