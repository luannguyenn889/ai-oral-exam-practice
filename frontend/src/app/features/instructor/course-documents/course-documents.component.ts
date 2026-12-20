import { Component, inject, OnInit, OnDestroy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterModule } from '@angular/router';
import { Subscription } from 'rxjs';
import {
  AiRagService,
  ChunkingStrategyOption,
  EmbeddingProviderOption,
  RerankerProviderOption,
} from '../../../core/services/ai-rag.service';
import {
  RagTaskManagerService,
  StagedFileStatus,
  StagedUploadItem,
} from '../../../core/services/rag-task-manager.service';
import { PracticeApi } from '../../../data-access/api/practice.api';
import { ToastService } from '../../../core/services/toast.service';
import { ConfirmDialogService } from '../../../core/services/confirm-dialog.service';
import { AuthService } from '../../../core/auth/auth.service';
import { Course, RagStatus } from '../../../shared/models';
import { SkeletonComponent } from '../../../shared/components/skeleton/skeleton.component';
import { ErrorStateComponent } from '../../../shared/components/error-state/error-state.component';
import { isPdfSource } from '../../../shared/utils/rag-highlight.util';
import { GoogleDrivePickerService } from './google-drive-picker.service';
import { RagDocumentPreviewComponent } from './rag-document-preview/rag-document-preview.component';
import { RagSearchTesterComponent } from './rag-search-tester/rag-search-tester.component';

export type { StagedFileStatus, StagedUploadItem };

@Component({
  selector: 'app-course-documents',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    RouterModule,
    SkeletonComponent,
    ErrorStateComponent,
    RagDocumentPreviewComponent,
    RagSearchTesterComponent,
  ],
  templateUrl: './course-documents.component.html',
  styleUrl: './course-documents.component.css',
})
export class CourseDocumentsComponent implements OnInit, OnDestroy {
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly aiRagService = inject(AiRagService);
  private readonly ragTaskManager = inject(RagTaskManagerService);
  private readonly drivePicker = inject(GoogleDrivePickerService);
  private readonly practiceApi = inject(PracticeApi);
  private readonly toast = inject(ToastService);
  private readonly confirmDialog = inject(ConfirmDialogService);
  private readonly authService = inject(AuthService);

  private ragStatusSub: Subscription | null = null;
  private previewSub: Subscription | null = null;

  courseId = '';
  courses: Course[] = [];
  course: Course | null = null;
  loading = true;
  error: string | null = null;
  ragStatus: RagStatus | null = null;
  isDragging = false;

  // Trạng thái đọc & xóa file trực tiếp tại Server
  isServerFilesCollapsed = false;
  previewingFile: string | null = null;
  previewLoading = false;
  previewError: string | null = null;
  previewContent = '';
  previewTotalChars = 0;
  previewPdfUrl = '';
  previewPdfAvailable = false;
  previewPdfCached = false;
  deletingFile: string | null = null;

  // Cấu hình RAG theo học phần
  embeddingProvider: EmbeddingProviderOption = 'local';
  chunkingStrategy: ChunkingStrategyOption = 'recursive';
  rerankerProvider: RerankerProviderOption = 'minilm';

  get ragCourseCode(): string {
    return (this.course?.code || this.courseId || '').trim().toUpperCase();
  }

  toggleServerFiles(): void {
    this.isServerFilesCollapsed = !this.isServerFilesCollapsed;
  }

  get googleAccessToken(): string | null {
    return this.drivePicker.accessToken;
  }

  get stagedFiles(): StagedUploadItem[] {
    return this.ragTaskManager.getStagedFiles(this.ragCourseCode);
  }

  get isUploadingLocal(): boolean {
    return this.ragTaskManager.isUploadingCourse(this.ragCourseCode);
  }

  get activeUploadPhase(): 'uploading' | 'processing' {
    return this.ragTaskManager.activeUploadPhase;
  }

  get activeUploadPercent(): number {
    return this.ragTaskManager.activeUploadPercent;
  }

  get uploadElapsedSeconds(): number {
    return this.ragTaskManager.uploadElapsedSeconds;
  }

  get uploadingProgressText(): string {
    return this.ragTaskManager.uploadingProgressText;
  }

  get isSyncing(): boolean {
    return (
      this.drivePicker.isSyncingFromDrive ||
      this.ragTaskManager.isSyncingCourse(this.ragCourseCode)
    );
  }

  get isCancellingSync(): boolean {
    return this.ragTaskManager.isCancellingSync;
  }

  get activeSyncJobId(): string | null {
    return this.ragTaskManager.isSyncingCourse(this.ragCourseCode)
      ? this.ragTaskManager.activeSyncJobId
      : null;
  }

  get syncPercent(): number {
    return this.ragTaskManager.syncPercent;
  }

  get syncMessage(): string {
    return this.ragTaskManager.syncMessage;
  }

  get syncElapsedSeconds(): number {
    return this.ragTaskManager.syncElapsedSeconds;
  }

  get pendingOrErrorCount(): number {
    return this.ragTaskManager.pendingOrErrorCount(this.ragCourseCode);
  }

  get hasLargeOrSlowModelNotice(): boolean {
    const hasLargeFile = this.stagedFiles.some(
      (i) =>
        (i.status === 'pending' ||
          i.status === 'uploading' ||
          i.status === 'uploaded' ||
          i.status === 'processing') &&
        i.file.size > 5 * 1024 * 1024,
    );
    return hasLargeFile || this.embeddingProvider === 'e5-small' || this.embeddingProvider === 'local';
  }

  get chunkingStrategyLabel(): string {
    const labels: Record<ChunkingStrategyOption, string> = {
      recursive: 'Recursive tiêu đề & câu',
      semantic: 'Semantic theo ngữ nghĩa',
      legacy: 'Boundary 600 ký tự (cách cũ)',
    };
    return labels[this.chunkingStrategy];
  }

  ngOnInit(): void {
    this.ragStatusSub = this.ragTaskManager.ragStatusChanged$.subscribe((ev) => {
      if (ev.courseCode === this.ragCourseCode) {
        this.loadRagStatus(true);
        if (ev.uploadedFilename && this.previewingFile === ev.uploadedFilename) {
          this.openFilePreview(ev.uploadedFilename);
        }
      }
    });

    this.route.paramMap.subscribe((params) => {
      this.courseId = params.get('courseId') || '';
      this.closeFilePreview();
      this.loadCourseInfoAndRag();
    });
  }

  ngOnDestroy(): void {
    // Chỉ hủy lắng nghe của component; KHÔNG dừng tiến trình upload hoặc polling RAG nền
    this.ragStatusSub?.unsubscribe();
    this.ragStatusSub = null;
    this.previewSub?.unsubscribe();
    this.previewSub = null;
  }

  onCourseSelect(courseCode: string): void {
    if (this.isUploadingLocal) return;
    const trimmed = (courseCode || '').trim();
    if (!trimmed) {
      this.router.navigate(['/instructor/documents']);
      return;
    }
    this.router.navigate(['/instructor/courses', trimmed, 'documents']);
  }

  loadCourseInfoAndRag(): void {
    this.loading = true;
    this.error = null;
    const isAdmin = this.authService.getRole() === 'admin';
    this.practiceApi.getCourses(!isAdmin).subscribe({
      next: (courses) => {
        this.courses = courses || [];
        if (!this.courseId) {
          this.course = null;
          this.ragStatus = null;
          this.loading = false;
          return;
        }
        const paramLower = this.courseId.trim().toLowerCase();
        this.course =
          this.courses.find(
            (c) => c.id.toLowerCase() === paramLower || c.code.toLowerCase() === paramLower,
          ) || null;

        this.loadRagStatus(false, true);
      },
      error: () => {
        if (!this.courseId) {
          this.courses = [];
          this.course = null;
          this.ragStatus = null;
          this.loading = false;
        } else {
          this.loadRagStatus(false, true);
        }
      },
    });
  }

  onEmbeddingProviderChange(provider?: EmbeddingProviderOption): void {
    if (this.isUploadingLocal || this.isSyncing) return;
    if (provider) {
      this.embeddingProvider = provider;
    }
    if (this.ragCourseCode) {
      this.aiRagService
        .updateCourseRagConfig(this.ragCourseCode, { embeddingProvider: this.embeddingProvider })
        .subscribe({
          next: (cfg) => {
            this.toast.info(
              `Đã lưu lựa chọn Embedding "${cfg.embeddingModel}". Hãy đồng bộ chỉ mục để áp dụng.`,
            );
            this.loadRagStatus(true, false);
            this.checkActiveSyncJob();
          },
          error: () => {
            this.loadRagStatus(true, false);
            this.checkActiveSyncJob();
          },
        });
    }
  }

  onChunkingStrategyChange(): void {
    if (this.isUploadingLocal || this.isSyncing) return;
    const labels: Record<ChunkingStrategyOption, string> = {
      recursive: 'Recursive theo tiêu đề & câu (Mặc định)',
      semantic: 'Semantic theo ngữ nghĩa (Embedding)',
      legacy: 'Boundary 600 ký tự (Cách cũ)',
    };
    if (this.ragCourseCode) {
      this.aiRagService
        .updateCourseRagConfig(this.ragCourseCode, { chunkingStrategy: this.chunkingStrategy })
        .subscribe({ error: () => {} });
    }
    this.toast.info(
      `Đã chọn chiến lược cắt đoạn: ${labels[this.chunkingStrategy]}. Bấm "Đồng bộ chỉ mục Server" nếu muốn lập chỉ mục lại các file hiện có.`,
    );
  }

  onRerankerProviderChange(): void {
    if (this.isUploadingLocal || this.isSyncing) return;
    if (this.ragCourseCode) {
      this.aiRagService
        .updateCourseRagConfig(this.ragCourseCode, { rerankerProvider: this.rerankerProvider })
        .subscribe({
          next: (cfg) => {
            this.toast.info(
              `Đã áp dụng mô hình Rerank "${cfg.rerankerModel}" cho học phần ${this.ragCourseCode} (có hiệu lực ngay khi truy vấn & soạn câu hỏi).`,
            );
            this.loadRagStatus(true, false);
          },
          error: () => this.loadRagStatus(true, false),
        });
    }
  }

  loadRagStatus(silent = false, syncSavedSelection = false): void {
    if (!this.ragCourseCode) {
      this.ragStatus = null;
      this.loading = false;
      return;
    }
    if (!silent || !this.ragStatus) {
      this.loading = true;
    }
    this.error = null;
    const providerArg = syncSavedSelection ? undefined : this.embeddingProvider;
    this.aiRagService.getRagStatus(this.ragCourseCode, providerArg).subscribe({
      next: (status) => {
        this.ragStatus = status;
        if (syncSavedSelection) {
          const savedProvider = status.configuredEmbeddingProvider || status.embeddingProvider;
          const savedStrategy = status.configuredChunkingStrategy || status.chunkingStrategy;
          if (savedProvider) {
            this.embeddingProvider = savedProvider;
          }
          if (
            savedStrategy === 'recursive' ||
            savedStrategy === 'semantic' ||
            savedStrategy === 'legacy'
          ) {
            this.chunkingStrategy = savedStrategy;
          }
          if (status.rerankerProvider === 'minilm' || status.rerankerProvider === 'bge-m3') {
            this.rerankerProvider = status.rerankerProvider;
          }
        }
        this.loading = false;
        this.checkActiveSyncJob();
      },
      error: () => {
        this.error = 'Chưa kết nối được với AI Service.';
        this.loading = false;
      },
    });
  }

  connectGoogleDrive(): void {
    this.drivePicker.connect();
  }

  openGooglePicker(): void {
    this.drivePicker.openPicker(this.ragCourseCode, () => this.loadRagStatus());
  }

  hasDriveLink(fileName: string): boolean {
    return this.drivePicker.hasDriveLink(fileName);
  }

  getDriveLink(fileName: string): string {
    return this.drivePicker.getDriveLink(fileName);
  }

  onLocalFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    if (input.files && input.files.length > 0) {
      this.addFilesToStage(input.files);
    }
    input.value = '';
  }

  onDragOver(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    if (!this.isUploadingLocal) {
      this.isDragging = true;
    }
  }

  onDragLeave(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    this.isDragging = false;
  }

  onDrop(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    this.isDragging = false;
    if (this.isUploadingLocal) return;
    if (event.dataTransfer?.files && event.dataTransfer.files.length > 0) {
      this.addFilesToStage(event.dataTransfer.files);
    }
  }

  addFilesToStage(fileList: FileList | File[]): void {
    this.ragTaskManager.addFilesToStage(this.ragCourseCode, fileList);
  }

  removeStagedFile(index: number): void {
    this.ragTaskManager.removeStagedFile(this.ragCourseCode, index);
  }

  async clearStagedFiles(): Promise<void> {
    if (this.stagedFiles.length === 0) return;
    const confirmed = await this.confirmDialog.confirm({
      title: 'Xóa danh sách tệp chờ tải lên',
      message: `Bạn có chắc muốn bỏ ${this.stagedFiles.length} tệp đang nằm trong hàng chờ tải lên không?`,
      confirmLabel: 'Xóa hàng chờ',
      cancelLabel: 'Giữ lại',
      tone: 'warning',
      icon: 'delete_sweep',
    });
    if (!confirmed) return;
    this.ragTaskManager.clearStagedFiles(this.ragCourseCode);
  }

  formatElapsed(seconds: number): string {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
  }

  formatFileSize(bytes: number): string {
    if (!bytes || bytes < 1024) return `${bytes || 0} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  }

  async processStagedFiles(): Promise<void> {
    await this.ragTaskManager.processStagedFiles(
      this.ragCourseCode,
      this.embeddingProvider,
      this.chunkingStrategy,
    );
  }

  openDocument(event: MouseEvent, url: string): void {
    this.aiRagService.openDocument(event, url);
  }

  getServerFileUrl(fileName: string): string {
    return this.aiRagService.getServerDocumentUrl(this.ragCourseCode, fileName);
  }

  openFilePreview(fileName: string): void {
    this.previewSub?.unsubscribe();
    this.previewSub = null;
    this.previewingFile = fileName;
    this.previewError = null;
    this.previewContent = '';
    this.previewTotalChars = 0;

    if (isPdfSource(fileName)) {
      this.previewPdfUrl = this.aiRagService.getDocumentPdfPreviewUrl(this.ragCourseCode, fileName);
      this.previewPdfAvailable = true;
      this.previewPdfCached = true;
      this.previewLoading = false;
      return;
    }

    this.previewPdfUrl = '';
    this.previewPdfAvailable = false;
    this.previewPdfCached = false;
    this.fetchPreviewText(fileName);
  }

  requestPreviewText(): void {
    if (!this.previewingFile || this.previewLoading || this.previewContent) return;
    this.fetchPreviewText(this.previewingFile);
  }

  requestPreviewPdf(): void {
    if (!this.previewingFile || this.previewPdfUrl) return;
    this.previewPdfUrl = this.aiRagService.getDocumentPdfPreviewUrl(
      this.ragCourseCode,
      this.previewingFile,
    );
  }

  private fetchPreviewText(fileName: string): void {
    this.previewSub?.unsubscribe();
    this.previewLoading = true;
    this.previewError = null;

    this.previewSub = this.aiRagService.previewCourseDocument(this.ragCourseCode, fileName).subscribe({
      next: (res) => {
        if (this.previewingFile !== fileName) return;
        this.previewContent = res.content;
        this.previewTotalChars = res.totalChars;
        this.previewPdfAvailable = Boolean(res.pdfPreviewAvailable);
        this.previewPdfCached = Boolean(res.pdfPreviewCached);
        if (this.previewPdfCached && !this.previewPdfUrl) {
          this.previewPdfUrl = this.aiRagService.getDocumentPdfPreviewUrl(
            this.ragCourseCode,
            fileName,
          );
        }
        this.previewLoading = false;
        this.previewSub = null;
      },
      error: (err) => {
        if (this.previewingFile !== fileName) return;
        this.previewLoading = false;
        this.previewSub = null;
        const msg = err?.error?.detail || 'Không thể đọc nội dung văn bản tài liệu từ Server.';
        this.previewError = msg;
        this.toast.error(msg);
      },
    });
  }

  closeFilePreview(): void {
    this.previewSub?.unsubscribe();
    this.previewSub = null;
    this.previewingFile = null;
    this.previewLoading = false;
    this.previewError = null;
    this.previewContent = '';
    this.previewTotalChars = 0;
    this.previewPdfUrl = '';
    this.previewPdfAvailable = false;
    this.previewPdfCached = false;
  }

  async deleteDocument(fileName: string): Promise<void> {
    if (this.deletingFile) return;
    const confirmed = await this.confirmDialog.confirm({
      title: 'Xóa tài liệu khỏi Server & RAG',
      message: `Bạn có chắc chắn muốn xóa tài liệu "${fileName}"?`,
      detail: 'Tệp gốc và các vector đã lập chỉ mục trên kho RAG sẽ bị xóa vĩnh viễn và không thể hoàn tác.',
      confirmLabel: 'Xóa tài liệu',
      cancelLabel: 'Hủy bỏ',
      tone: 'danger',
      icon: 'delete_forever',
    });
    if (!confirmed) return;

    this.deletingFile = fileName;
    this.aiRagService.deleteCourseDocument(this.ragCourseCode, fileName).subscribe({
      next: () => {
        this.deletingFile = null;
        if (this.previewingFile === fileName) {
          this.closeFilePreview();
        }
        this.toast.success(`Đã xóa tài liệu "${fileName}" khỏi Server & RAG.`);
        this.loadRagStatus();
      },
      error: (err) => {
        this.deletingFile = null;
        this.toast.error(err?.error?.detail || 'Không thể xóa tài liệu.');
      },
    });
  }

  cancelSyncJob(): void {
    this.ragTaskManager.cancelSyncJob();
  }

  checkActiveSyncJob(): void {
    this.ragTaskManager.checkActiveSyncJob(this.ragCourseCode, this.embeddingProvider);
  }

  syncRagIndex(forceReindex = false): void {
    this.ragTaskManager.startSyncJob(
      this.ragCourseCode,
      forceReindex,
      this.embeddingProvider,
      this.chunkingStrategy,
    );
  }
}
