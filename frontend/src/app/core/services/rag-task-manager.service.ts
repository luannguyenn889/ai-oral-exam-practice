import { Injectable, inject } from '@angular/core';
import { Subject, Subscription } from 'rxjs';
import {
  AiRagService,
  ChunkingStrategyOption,
  EmbeddingProviderOption,
  RagIndexJobStatus,
} from './ai-rag.service';
import { ToastService } from './toast.service';

export type StagedFileStatus =
  | 'pending'
  | 'uploading'
  | 'uploaded'
  | 'processing'
  | 'done'
  | 'error';

export interface StagedUploadItem {
  file: File;
  status: StagedFileStatus;
  uploadPercent: number;
  addedChunks?: number;
  errorMessage?: string;
}

export interface RagStatusChangeEvent {
  courseCode: string;
  uploadedFilename?: string;
}

/**
 * Singleton quản lý vòng đời Upload tài liệu & Tác vụ lập chỉ mục RAG chạy nền.
 *
 * - Giữ nguyên hàng đợi upload và tiến trình khi người dùng chuyển tab nội bộ trong Angular SPA.
 * - Tách pha Upload tệp (`/ai/rag/upload/file`) khỏi pha xử lý RAG (`/ai/rag/index/start`)
 *   để sau khi tệp lên máy chủ, quá trình chunking/embedding vẫn chạy trọn vẹn dù chuyển tab hay đăng xuất.
 * - Cảnh báo `beforeunload` khi đang truyền byte tệp lên máy chủ.
 */
@Injectable({
  providedIn: 'root',
})
export class RagTaskManagerService {
  private readonly aiRagService = inject(AiRagService);
  private readonly toast = inject(ToastService);

  private readonly stagedByCourse = new Map<string, StagedUploadItem[]>();

  // Trạng thái pha Upload (trình duyệt -> server)
  isUploading = false;
  uploadingCourseCode = '';
  activeUploadPhase: 'uploading' | 'processing' = 'uploading';
  activeUploadPercent = 0;
  uploadElapsedSeconds = 0;
  uploadingProgressText = '';
  private uploadTimerId: ReturnType<typeof setInterval> | null = null;
  private activeUploadSub: Subscription | null = null;
  private uploadAborted = false;

  // Trạng thái pha RAG nền (server background job)
  isSyncing = false;
  isCancellingSync = false;
  syncCourseCode = '';
  activeSyncJobId: string | null = null;
  syncPercent = 0;
  syncMessage = '';
  syncCurrentFile = '';
  syncProcessedChunks = 0;
  syncTotalChunks = 0;
  syncElapsedSeconds = 0;
  private syncTimerId: ReturnType<typeof setInterval> | null = null;
  private syncPollTimerId: ReturnType<typeof setInterval> | null = null;

  private readonly ragStatusChangedSubject = new Subject<RagStatusChangeEvent>();
  readonly ragStatusChanged$ = this.ragStatusChangedSubject.asObservable();

  private readonly beforeUnloadHandler = (event: BeforeUnloadEvent): string | undefined => {
    if (!this.isUploading) return undefined;
    event.preventDefault();
    event.returnValue =
      'Đang tải tài liệu lên máy chủ. Đóng hoặc tải lại trang sẽ làm gián đoạn các tệp chưa tải xong.';
    return event.returnValue;
  };

  constructor() {
    if (typeof window !== 'undefined') {
      window.addEventListener('beforeunload', this.beforeUnloadHandler);
    }
  }

  private normalizeCode(courseCode: string): string {
    return (courseCode || '').trim().toUpperCase();
  }

  get hasActiveTask(): boolean {
    return this.isUploading || this.isSyncing;
  }

  get activeCourseCode(): string {
    return this.uploadingCourseCode || this.syncCourseCode;
  }

  get remainingUploadCount(): number {
    if (!this.isUploading || !this.uploadingCourseCode) return 0;
    const list = this.stagedByCourse.get(this.uploadingCourseCode) || [];
    return list.filter((i) => i.status === 'pending' || i.status === 'uploading').length;
  }

  get headerBadgeText(): string {
    if (this.isUploading) {
      const code = this.uploadingCourseCode || 'RAG';
      return `Đang tải lên ${code} (${this.activeUploadPercent}%)`;
    }
    if (this.isSyncing) {
      const code = this.syncCourseCode || 'RAG';
      return `Đang xử lý RAG ${code} (${this.syncPercent}%)`;
    }
    return '';
  }

  isUploadingCourse(courseCode: string): boolean {
    const code = this.normalizeCode(courseCode);
    return this.isUploading && this.uploadingCourseCode === code;
  }

  isSyncingCourse(courseCode: string): boolean {
    const code = this.normalizeCode(courseCode);
    return this.isSyncing && this.syncCourseCode === code;
  }

  getStagedFiles(courseCode: string): StagedUploadItem[] {
    const code = this.normalizeCode(courseCode);
    if (!code) return [];
    return this.stagedByCourse.get(code) || [];
  }

  pendingOrErrorCount(courseCode: string): number {
    return this.getStagedFiles(courseCode).filter(
      (i) => i.status === 'pending' || i.status === 'error',
    ).length;
  }

  addFilesToStage(courseCode: string, fileList: FileList | File[]): void {
    const code = this.normalizeCode(courseCode);
    if (!code || this.isUploading) return;

    const files = Array.from(fileList);
    const current = [...(this.stagedByCourse.get(code) || [])];
    let addedCount = 0;
    let invalidCount = 0;

    for (const file of files) {
      const lowerName = file.name.toLowerCase();
      if (
        !lowerName.endsWith('.pdf') &&
        !lowerName.endsWith('.docx') &&
        !lowerName.endsWith('.pptx') &&
        !lowerName.endsWith('.txt')
      ) {
        invalidCount++;
        continue;
      }

      const newItem: StagedUploadItem = {
        file,
        status: 'pending',
        uploadPercent: 0,
      };
      const existingIndex = current.findIndex((item) => item.file.name === file.name);
      if (existingIndex !== -1) {
        current[existingIndex] = newItem;
      } else {
        current.push(newItem);
      }
      addedCount++;
    }

    this.stagedByCourse.set(code, current);

    if (invalidCount > 0) {
      this.toast.warning(
        `Có ${invalidCount} tệp không đúng định dạng (.pdf, .docx, .pptx, .txt) đã được bỏ qua.`,
      );
    }
    if (addedCount > 0) {
      this.toast.info(
        `Đã thêm ${addedCount} tệp vào danh sách chờ. Kiểm tra lại rồi bấm "Bắt đầu tải lên & Xử lý RAG".`,
      );
    }
  }

  removeStagedFile(courseCode: string, index: number): void {
    const code = this.normalizeCode(courseCode);
    if (!code || this.isUploading) return;
    const list = this.getStagedFiles(code).filter((_, idx) => idx !== index);
    this.stagedByCourse.set(code, list);
  }

  clearStagedFiles(courseCode: string): void {
    const code = this.normalizeCode(courseCode);
    if (!code || this.isUploading) return;
    this.stagedByCourse.set(code, []);
  }

  private startUploadTimer(): void {
    this.stopUploadTimer();
    this.uploadElapsedSeconds = 0;
    this.uploadTimerId = setInterval(() => {
      this.uploadElapsedSeconds += 1;
    }, 1000);
  }

  private stopUploadTimer(): void {
    if (this.uploadTimerId !== null) {
      clearInterval(this.uploadTimerId);
      this.uploadTimerId = null;
    }
  }

  async processStagedFiles(
    courseCode: string,
    embeddingProvider: EmbeddingProviderOption,
    chunkingStrategy: ChunkingStrategyOption,
  ): Promise<void> {
    const code = this.normalizeCode(courseCode);
    if (!code || this.isUploading) return;
    if (this.pendingOrErrorCount(code) === 0) return;

    const list = this.getStagedFiles(code);
    const itemsToUpload = list.filter(
      (item) => item.status === 'pending' || item.status === 'error',
    );
    const total = itemsToUpload.length;

    this.uploadAborted = false;
    this.isUploading = true;
    this.uploadingCourseCode = code;
    this.activeUploadPhase = 'uploading';
    this.activeUploadPercent = 0;
    this.startUploadTimer();

    let uploadedCount = 0;
    let hadError = false;

    try {
      for (let i = 0; i < total; i++) {
        if (this.uploadAborted) break;

        const item = itemsToUpload[i];
        item.status = 'uploading';
        item.uploadPercent = 0;
        item.errorMessage = undefined;
        this.activeUploadPhase = 'uploading';
        this.activeUploadPercent = 0;
        this.uploadingProgressText = `Đang tải lên (${i + 1}/${total}): ${item.file.name}`;

        try {
          await new Promise<void>((resolve, reject) => {
            this.activeUploadSub = this.aiRagService
              .uploadCourseFileOnlyWithProgress(code, item.file)
              .subscribe({
                next: (ev) => {
                  this.activeUploadPercent = ev.uploadPercent;
                  item.uploadPercent = ev.uploadPercent;
                  if (ev.phase === 'uploaded') {
                    item.status = 'uploaded';
                    uploadedCount++;
                    this.ragStatusChangedSubject.next({
                      courseCode: code,
                      uploadedFilename: item.file.name,
                    });
                  }
                },
                error: (err) => reject(err),
                complete: () => resolve(),
              });
          });
        } catch (err: any) {
          if (this.uploadAborted) break;
          hadError = true;
          item.status = 'error';
          item.errorMessage = err?.error?.detail || `Lỗi khi tải lên tệp "${item.file.name}".`;
          this.toast.error(item.errorMessage!);
        } finally {
          this.activeUploadSub = null;
        }
      }
    } finally {
      this.stopUploadTimer();
      this.isUploading = false;
      this.uploadingCourseCode = '';
      this.uploadingProgressText = '';
    }

    if (this.uploadAborted) {
      return;
    }

    if (uploadedCount > 0) {
      // Đánh dấu các tệp vừa tải lên sang pha chờ/đang lập chỉ mục nền trên server
      for (const item of this.getStagedFiles(code)) {
        if (item.status === 'uploaded') {
          item.status = 'processing';
        }
      }
      this.toast.info(
        `Đã tải lên ${uploadedCount}/${total} tệp. Đang khởi chạy lập chỉ mục RAG nền trên máy chủ (bạn có thể chuyển tab bình thường)...`,
      );
      this.startSyncJob(code, false, embeddingProvider, chunkingStrategy);
    } else if (!hadError) {
      this.ragStatusChangedSubject.next({ courseCode: code });
    }
  }

  private startSyncTimer(initialSeconds = 0): void {
    this.stopSyncTimer();
    this.syncElapsedSeconds = initialSeconds;
    this.syncTimerId = setInterval(() => {
      this.syncElapsedSeconds += 1;
    }, 1000);
  }

  private stopSyncTimer(): void {
    if (this.syncTimerId !== null) {
      clearInterval(this.syncTimerId);
      this.syncTimerId = null;
    }
  }

  private stopPollingSyncJob(): void {
    if (this.syncPollTimerId !== null) {
      clearInterval(this.syncPollTimerId);
      this.syncPollTimerId = null;
    }
    this.activeSyncJobId = null;
  }

  private reportCompletedJob(courseCode: string, job: RagIndexJobStatus): void {
    const warnings = job.result?.warnings || [];
    const files = job.result?.files || {};
    this.finishProcessingStagedItems(courseCode, 'done', undefined, files);
    if (warnings.length) {
      this.toast.warning(`Đồng bộ ${courseCode} có cảnh báo. ${warnings[0]}`);
      return;
    }
    const count = job.result?.totalChunks ?? job.totalChunks;
    this.toast.success(`Đã đồng bộ học phần ${courseCode} (${count} đoạn).`);
  }

  private applySyncJobSnapshot(job: RagIndexJobStatus): void {
    this.activeSyncJobId = job.jobId;
    this.syncCourseCode = this.normalizeCode(job.courseId) || this.syncCourseCode;
    this.syncPercent = Math.max(0, Math.min(100, job.percent));
    this.syncMessage = job.message || '';
    this.syncCurrentFile = job.currentFile || '';
    this.syncProcessedChunks = job.processedChunks || 0;
    this.syncTotalChunks = job.totalChunks || 0;
    if (job.elapsedSeconds > this.syncElapsedSeconds) {
      this.syncElapsedSeconds = job.elapsedSeconds;
    }
  }

  private finishProcessingStagedItems(
    courseCode: string,
    status: 'done' | 'error',
    errorMessage?: string,
    files: Record<string, string> = {},
  ): void {
    const code = this.normalizeCode(courseCode);
    const list = this.stagedByCourse.get(code);
    if (!list) return;
    for (const item of list) {
      if (item.status === 'processing' || item.status === 'uploaded') {
        const fileState = files[item.file.name];
        const fileError = fileState === 'stale' ? 'Đang dùng chỉ mục cũ'
          : fileState === 'empty' ? 'Tài liệu không có đoạn hợp lệ'
          : fileState === 'failed' ? 'Lập chỉ mục thất bại' : undefined;
        item.status = fileError ? 'error' : status;
        if (fileError) item.errorMessage = fileError;
        if (status === 'error' && errorMessage) {
          item.errorMessage = errorMessage;
        }
      }
    }
  }

  private startPollingSyncJob(jobId: string, courseCode: string): void {
    this.stopPollingSyncJob();
    this.activeSyncJobId = jobId;
    this.syncCourseCode = this.normalizeCode(courseCode);

    this.syncPollTimerId = setInterval(() => {
      this.aiRagService.getIndexJobStatus(jobId).subscribe({
        next: (job) => {
          this.applySyncJobSnapshot(job);
          if (job.status === 'completed') {
            const finishedCourse = this.syncCourseCode;
            this.stopPollingSyncJob();
            this.stopSyncTimer();
            this.isSyncing = false;
            this.isCancellingSync = false;
            this.syncCourseCode = '';
            this.reportCompletedJob(finishedCourse, job);
            this.ragStatusChangedSubject.next({ courseCode: finishedCourse });
          } else if (job.status === 'cancelled') {
            const cancelledCourse = this.syncCourseCode;
            this.stopPollingSyncJob();
            this.stopSyncTimer();
            this.isSyncing = false;
            this.isCancellingSync = false;
            this.syncCourseCode = '';
            this.toast.info(`Đã hủy quá trình đồng bộ chỉ mục RAG (${cancelledCourse}).`);
            this.ragStatusChangedSubject.next({ courseCode: cancelledCourse });
          } else if (job.status === 'failed') {
            const failedCourse = this.syncCourseCode;
            this.stopPollingSyncJob();
            this.stopSyncTimer();
            this.isSyncing = false;
            this.isCancellingSync = false;
            this.syncCourseCode = '';
            const msg = job.error || 'Lỗi khi đồng bộ chỉ mục RAG tại Server.';
            this.finishProcessingStagedItems(failedCourse, 'error', msg);
            this.toast.error(msg);
          }
        },
        error: (err) => {
          if (err?.status === 404) {
            this.stopPollingSyncJob();
            this.stopSyncTimer();
            this.isSyncing = false;
            this.isCancellingSync = false;
            this.syncCourseCode = '';
          }
        },
      });
    }, 1500);
  }

  checkActiveSyncJob(courseCode: string, embeddingProvider?: EmbeddingProviderOption): void {
    const code = this.normalizeCode(courseCode);
    if (!code) return;
    // Nếu singleton đang theo dõi đúng job của học phần này rồi thì không cần hỏi lại
    if (this.isSyncing && this.syncCourseCode === code && this.activeSyncJobId) {
      return;
    }

    this.aiRagService.getActiveIndexJob(code, embeddingProvider).subscribe({
      next: (job) => {
        if (job && (job.status === 'queued' || job.status === 'running')) {
          this.isSyncing = true;
          this.isCancellingSync = false;
          this.syncCourseCode = code;
          this.startSyncTimer(job.elapsedSeconds);
          this.applySyncJobSnapshot(job);
          this.startPollingSyncJob(job.jobId, code);
        }
      },
      error: () => {
        // Bỏ qua nếu chưa hỏi được job đang chạy
      },
    });
  }

  startSyncJob(
    courseCode: string,
    forceReindex = false,
    embeddingProvider?: EmbeddingProviderOption,
    chunkingStrategy?: ChunkingStrategyOption,
  ): void {
    const code = this.normalizeCode(courseCode);
    if (!code || this.isSyncing) return;

    this.isSyncing = true;
    this.isCancellingSync = false;
    this.syncCourseCode = code;
    this.syncPercent = 1;
    this.syncMessage = 'Đang khởi chạy tác vụ đồng bộ nền tại AI Service...';
    this.syncCurrentFile = '';
    this.syncProcessedChunks = 0;
    this.syncTotalChunks = 0;
    this.startSyncTimer(0);

    this.aiRagService
      .startIndexCourseDocumentsJob(code, forceReindex, embeddingProvider, chunkingStrategy)
      .subscribe({
        next: (job) => {
          this.applySyncJobSnapshot(job);
          if (job.status === 'completed') {
            this.stopSyncTimer();
            this.isSyncing = false;
            this.syncCourseCode = '';
            this.reportCompletedJob(code, job);
            this.ragStatusChangedSubject.next({ courseCode: code });
            return;
          }
          this.startPollingSyncJob(job.jobId, code);
        },
        error: () => {
          this.stopPollingSyncJob();
          this.stopSyncTimer();
          this.isSyncing = false;
          this.syncCourseCode = '';
          this.finishProcessingStagedItems(
            code,
            'error',
            'Không thể khởi chạy đồng bộ chỉ mục RAG tại Server.',
          );
          this.toast.error('Không thể khởi chạy đồng bộ chỉ mục RAG tại Server.');
        },
      });
  }

  cancelSyncJob(): void {
    if (!this.activeSyncJobId || this.isCancellingSync) return;
    this.isCancellingSync = true;
    this.syncMessage = 'Đang gửi yêu cầu hủy tác vụ lập chỉ mục...';
    const currentCourse = this.syncCourseCode;

    this.aiRagService.cancelIndexJob(this.activeSyncJobId).subscribe({
      next: (job) => {
        this.applySyncJobSnapshot(job);
        if (job.status === 'cancelled' || job.status === 'completed' || job.status === 'failed') {
          this.stopPollingSyncJob();
          this.stopSyncTimer();
          this.isSyncing = false;
          this.isCancellingSync = false;
          this.syncCourseCode = '';
          if (job.status === 'cancelled') {
            this.toast.info('Đã hủy quá trình đồng bộ chỉ mục RAG.');
          }
          this.ragStatusChangedSubject.next({ courseCode: currentCourse });
        }
      },
      error: () => {
        this.isCancellingSync = false;
        this.toast.error('Không thể gửi yêu cầu hủy tác vụ lúc này.');
      },
    });
  }

  /**
   * Dọn dẹp trạng thái phía client khi người dùng xác nhận Đăng xuất.
   * - Hủy ngay kết nối upload tệp đang truyền dở (nếu có) và xóa hàng đợi client.
   * - Ngừng polling tiến trình trên trình duyệt (tác vụ RAG đã gửi lên server vẫn tự chạy nốt an toàn).
   */
  cleanupForLogout(): void {
    if (this.isUploading) {
      this.uploadAborted = true;
      this.activeUploadSub?.unsubscribe();
      this.activeUploadSub = null;
      this.stopUploadTimer();
      this.isUploading = false;
      this.uploadingCourseCode = '';
      this.uploadingProgressText = '';
    }
    this.stagedByCourse.clear();

    this.stopPollingSyncJob();
    this.stopSyncTimer();
    this.isSyncing = false;
    this.isCancellingSync = false;
    this.syncCourseCode = '';
  }
}
