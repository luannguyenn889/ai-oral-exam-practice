import { Component, HostListener, inject, OnDestroy, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterModule } from '@angular/router';
import { PracticeApi } from '../../../data-access/api/practice.api';
import { Course, ExtractedQuestion, QuestionExtractResult } from '../../../shared/models';
import { ToastService } from '../../../core/services/toast.service';
import { ConfirmDialogService } from '../../../core/services/confirm-dialog.service';
import { AuthService } from '../../../core/auth/auth.service';
import { HasUnsavedChanges } from '../../../core/guards/unsaved-changes.guard';
import { cleanHtmlToPlainText } from '../../../shared/utils/text.util';
import { RagQuestionGeneratorPanelComponent } from './rag-question-generator-panel/rag-question-generator-panel.component';

interface QuestionImportDraft {
  courseId: string;
  fileName: string;
  questions: ExtractedQuestion[];
  savedAt: string;
}

@Component({
  selector: 'app-question-import',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterModule, RagQuestionGeneratorPanelComponent],
  templateUrl: './question-import.component.html',
  styleUrl: './question-import.component.css',
})
export class QuestionImportComponent implements OnInit, OnDestroy, HasUnsavedChanges {
  private route = inject(ActivatedRoute);
  private router = inject(Router);
  private practiceApi = inject(PracticeApi);
  private toastService = inject(ToastService);
  private confirmDialog = inject(ConfirmDialogService);
  private authService = inject(AuthService);

  courses: Course[] = [];
  selectedCourseId = '';
  hasCommitted = false;

  @HostListener('window:beforeunload', ['$event'])
  onBeforeUnload(event: BeforeUnloadEvent): void {
    if (this.hasUnsavedChanges()) {
      event.preventDefault();
      event.returnValue = '';
    }
  }

  hasUnsavedChanges(): boolean {
    return this.questions.length > 0 && !this.isSubmitting && !this.hasCommitted;
  }

  // Chế độ nhập: 'file' (bóc tách file Word/Excel) hoặc 'rag' (AI sinh bộ câu hỏi từ giáo trình RAG)
  importMode: 'file' | 'rag' = 'file';
  isGeneratingFromRag = false;

  // Lưu tạm phiên nhập hàng loạt (Draft / Auto-save)
  lastAutoSavedAt = '';
  pendingDraft: QuestionImportDraft | null = null;
  pendingDraftTime = '';
  private autoSaveTimer: ReturnType<typeof setTimeout> | null = null;

  private get draftStorageKey(): string {
    const uid = this.authService.getCurrentUser()?.id || 'anon';
    return `question_import_draft_${uid}`;
  }

  // Trạng thái xử lý file
  selectedFile: File | null = null;
  isDragging = false;
  isAnalyzing = false;
  isSubmitting = false;

  // Dữ liệu bóc tách được từ AI
  extractResult: QuestionExtractResult | null = null;
  questions: ExtractedQuestion[] = [];

  // Bộ lọc bảng preview: 'all' | 'issues' | 'valid'
  filterMode: 'all' | 'issues' | 'valid' = 'all';

  // Toggle mở chi tiết Rubric cho từng câu hỏi
  expandedRubrics = new Set<string>();

  // Toggle thu gọn / mở rộng thẻ câu hỏi
  collapsedCards = new Set<string>();

  // Lưu các cảnh báo nguồn từ server (bước parse) để không bị xóa khi re-validate trên client
  private parserWarningsByTempId = new Map<string, string[]>();

  get filteredQuestions(): ExtractedQuestion[] {
    if (this.filterMode === 'issues') {
      return this.questions.filter((q) => q.status === 'error' || q.status === 'warning');
    }
    if (this.filterMode === 'valid') {
      return this.questions.filter((q) => q.status === 'valid');
    }
    return this.questions;
  }

  get totalCount(): number {
    return this.questions.length;
  }

  get validCount(): number {
    return this.questions.filter((q) => q.status === 'valid').length;
  }

  get warningCount(): number {
    return this.questions.filter((q) => q.status === 'warning').length;
  }

  get errorCount(): number {
    return this.questions.filter((q) => q.status === 'error').length;
  }

  get hasBlockingErrors(): boolean {
    return this.errorCount > 0;
  }

  isAiGenerated(q: ExtractedQuestion): boolean {
    const tags = q.tags || [];
    return Boolean(
      q.aiGeneratedAnswer ||
        q.aiGeneratedRubric ||
        tags.includes('Đáp án do AI soạn') ||
        tags.includes('Rubric do AI đề xuất'),
    );
  }

  get aiPendingReviewCount(): number {
    return this.questions.filter((q) => this.isAiGenerated(q) && !q.instructorApproved).length;
  }

  toggleQuestionApproval(q: ExtractedQuestion): void {
    q.instructorApproved = !q.instructorApproved;
    this.scheduleAutoSave();
  }

  approveAllAiQuestions(): void {
    let updated = 0;
    for (const q of this.questions) {
      if (this.isAiGenerated(q) && !q.instructorApproved) {
        q.instructorApproved = true;
        updated++;
      }
    }
    if (updated > 0) {
      this.scheduleAutoSave();
      this.toastService.success(`Đã đánh dấu duyệt ${updated} câu hỏi có nội dung AI gợi ý.`);
    }
  }

  ngOnInit(): void {
    const courseIdParam = this.route.snapshot.queryParamMap.get('courseId');
    if (courseIdParam) {
      this.selectedCourseId = courseIdParam;
    }
    this.loadCourses();
    this.checkExistingDraft();
  }

  ngOnDestroy(): void {
    if (this.autoSaveTimer !== null) {
      clearTimeout(this.autoSaveTimer);
      this.autoSaveTimer = null;
    }
  }

  loadCourses(): void {
    const isAdmin = this.authService.getRole() === 'admin';
    this.practiceApi.getCourses(!isAdmin).subscribe({
      next: (courses) => {
        this.courses = courses;
        if (!this.selectedCourseId && courses.length > 0) {
          this.selectedCourseId = courses[0].id;
        }
      },
      error: () => {
        this.toastService.error('Không thể tải danh sách môn học.');
      },
    });
  }

  get selectedCourseCode(): string {
    const found = this.courses.find((c) => c.id === this.selectedCourseId);
    return (found?.code || this.selectedCourseId || 'IT2030').trim().toUpperCase();
  }

  onRagQuestionsGenerated(result: QuestionExtractResult): void {
    this.hasCommitted = false;
    this.extractResult = result;
    this.questions = result.questions.map((q) => ({
      ...q,
      title: cleanHtmlToPlainText(q.title),
      content: cleanHtmlToPlainText(q.content),
      sampleAnswer: cleanHtmlToPlainText(q.sampleAnswer),
      criteria: (q.criteria || []).map((c) => ({
        ...c,
        name: cleanHtmlToPlainText(c.name),
        description: cleanHtmlToPlainText(c.description),
      })),
    }));
    this.validateAllQuestions();
    this.saveDraftNow();
    this.toastService.success(
      `AI đã sinh ${result.totalDetected} câu hỏi vấn đáp từ giáo trình RAG. Giảng viên vui lòng rà soát, chỉnh sửa và duyệt trước khi lưu.`,
    );
  }

  onDragOver(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    this.isDragging = true;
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
    const files = event.dataTransfer?.files;
    if (files && files.length > 0) {
      this.handleFileSelected(files[0]);
    }
  }

  onFileInputChange(event: Event): void {
    const target = event.target as HTMLInputElement;
    if (target.files && target.files.length > 0) {
      this.handleFileSelected(target.files[0]);
    }
  }

  handleFileSelected(file: File): void {
    const name = file.name.toLowerCase();
    if (name.endsWith('.xls')) {
      this.toastService.warning(
        'Định dạng Excel cũ (.xls) không được hỗ trợ. Vui lòng mở bằng Excel và lưu lại dưới dạng .xlsx.',
      );
      return;
    }
    if (!name.endsWith('.xlsx') && !name.endsWith('.docx') && !name.endsWith('.txt')) {
      this.toastService.warning('Chỉ hỗ trợ file Excel (.xlsx), Word (.docx) hoặc Text (.txt).');
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      this.toastService.warning('Dung lượng file vượt quá giới hạn tối đa 10 MB.');
      return;
    }
    this.selectedFile = file;
    this.startAnalysis();
  }

  private captureParserWarnings(questions: ExtractedQuestion[]): void {
    this.parserWarningsByTempId.clear();
    const clientComputedPrefixes = [
      'Chưa tìm thấy câu hỏi cha',
      'Không tìm thấy câu hỏi cha',
      'Tổng điểm Rubric là',
      'Mã câu hỏi ',
    ];
    for (const q of questions) {
      const kept = (q.warnings || []).filter(
        (w) => !clientComputedPrefixes.some((prefix) => w.startsWith(prefix)),
      );
      if (kept.length > 0) {
        this.parserWarningsByTempId.set(q.tempId, kept);
      }
    }
  }

  startAnalysis(): void {
    if (!this.selectedFile) return;

    this.isAnalyzing = true;
    this.practiceApi.extractQuestionsFromFile(this.selectedFile, this.selectedCourseId).subscribe({
      next: (result) => {
        this.hasCommitted = false;
        this.isAnalyzing = false;
        this.extractResult = result;
        this.questions = result.questions.map((q) => ({
          ...q,
          title: cleanHtmlToPlainText(q.title),
          content: cleanHtmlToPlainText(q.content),
          sampleAnswer: cleanHtmlToPlainText(q.sampleAnswer),
          criteria: (q.criteria || []).map((c) => ({
            ...c,
            name: cleanHtmlToPlainText(c.name),
            description: cleanHtmlToPlainText(c.description),
          })),
        }));
        this.captureParserWarnings(this.questions);
        this.validateAllQuestions();
        this.saveDraftNow();
        this.toastService.success(
          `AI đã phân tích xong! Phát hiện ${result.totalDetected} câu hỏi và thang điểm Rubric.`,
        );
      },
      error: (err) => {
        this.isAnalyzing = false;
        const msg = err?.error?.detail || 'Có lỗi xảy ra khi phân tích tài liệu bằng AI.';
        this.toastService.error(msg);
      },
    });
  }

  validateAllQuestions(): void {
    const codes = new Set(this.questions.map((q) => q.code.trim().toUpperCase()).filter(Boolean));
    const seenCodes = new Set<string>();

    for (const q of this.questions) {
      q.errors = [];
      q.warnings = [...(this.parserWarningsByTempId.get(q.tempId) || [])];

      const codeClean = q.code.trim().toUpperCase();
      if (codeClean) {
        if (seenCodes.has(codeClean)) {
          q.warnings.push(`Mã câu hỏi '${q.code}' bị trùng lặp trong danh sách`);
        } else {
          seenCodes.add(codeClean);
        }
      }

      // Kiểm tra nội dung & đáp án
      if (!q.content.trim()) {
        q.errors.push('Thiếu nội dung câu hỏi phát vấn');
      }
      if (!q.sampleAnswer.trim()) {
        q.errors.push('Thiếu đáp án tham chiếu (Reference Answer)');
      }

      // Kiểm tra liên kết câu hỏi cha / con
      if (q.parentCode) {
        const pClean = q.parentCode.trim().toUpperCase();
        if (pClean === codeClean) {
          q.errors.push('Mã câu hỏi cha không được trùng với mã của chính câu này');
        } else if (!codes.has(pClean)) {
          q.warnings.push(`Chưa tìm thấy câu hỏi cha mang mã '${q.parentCode}'`);
        }
      }

      // Kiểm tra tổng điểm Rubric
      const sum = Math.round(q.criteria.reduce((acc, c) => acc + (Number(c.maxScore) || 0), 0) * 10) / 10;
      q.totalScore = sum;
      if (Math.abs(sum - 10.0) > 0.05) {
        q.warnings.push(`Tổng điểm Rubric là ${sum}đ (Cần đúng 10.0đ)`);
      }

      if (q.errors.length > 0) {
        q.status = 'error';
      } else if (q.warnings.length > 0) {
        q.status = 'warning';
      } else {
        q.status = 'valid';
      }
    }

    if (this.extractResult) {
      this.scheduleAutoSave();
    }
  }

  private scheduleAutoSave(): void {
    if (this.autoSaveTimer !== null) {
      clearTimeout(this.autoSaveTimer);
    }
    this.autoSaveTimer = setTimeout(() => {
      this.saveDraftNow();
    }, 700);
  }

  private saveDraftNow(): void {
    if (!this.extractResult || this.questions.length === 0) return;
    try {
      const now = new Date();
      const draft: QuestionImportDraft = {
        courseId: this.selectedCourseId,
        fileName: this.extractResult.fileName,
        questions: this.questions.map((q) => ({
          ...q,
          criteria: (q.criteria || []).map((c) => ({ ...c })),
        })),
        savedAt: now.toISOString(),
      };
      localStorage.setItem(this.draftStorageKey, JSON.stringify(draft));
      this.lastAutoSavedAt = this.formatTime(now);
      this.pendingDraft = null;
    } catch {
      // Bỏ qua nếu trình duyệt chặn hoặc đầy localStorage
    }
  }

  private checkExistingDraft(): void {
    try {
      const raw = localStorage.getItem(this.draftStorageKey);
      if (!raw) return;
      const draft = JSON.parse(raw) as QuestionImportDraft;
      if (!draft || !Array.isArray(draft.questions) || draft.questions.length === 0) {
        return;
      }
      this.pendingDraft = draft;
      this.pendingDraftTime = draft.savedAt ? this.formatTime(new Date(draft.savedAt)) : '';
    } catch {
      this.pendingDraft = null;
    }
  }

  restoreDraft(): void {
    if (!this.pendingDraft) return;
    const draft = this.pendingDraft;
    if (draft.courseId) {
      this.selectedCourseId = draft.courseId;
    }
    this.questions = draft.questions.map((q) => ({
      ...q,
      criteria: (q.criteria || []).map((c) => ({ ...c })),
    }));
    this.extractResult = {
      fileName: draft.fileName || 'Ban_nhap_nhap_hang_loat',
      totalDetected: this.questions.length,
      validCount: 0,
      errorCount: 0,
      warningCount: 0,
      questions: this.questions,
    };
    this.lastAutoSavedAt = this.pendingDraftTime;
    this.pendingDraft = null;
    this.captureParserWarnings(this.questions);
    this.validateAllQuestions();
    this.toastService.success(
      `Đã khôi phục phiên nhập hàng loạt (${this.questions.length} câu hỏi).`,
    );
  }

  async discardDraft(): Promise<void> {
    const confirmed = await this.confirmDialog.confirm({
      title: 'Bỏ bản nháp nhập hàng loạt',
      message: 'Bản nháp đã lưu tạm trên trình duyệt sẽ bị xóa vĩnh viễn.',
      confirmLabel: 'Bỏ bản nháp',
      cancelLabel: 'Giữ lại',
      tone: 'warning',
      icon: 'delete_sweep',
    });
    if (!confirmed) return;
    this.pendingDraft = null;
    this.clearDraft();
    this.toastService.info('Đã bỏ bản nháp nhập hàng loạt.');
  }

  private clearDraft(): void {
    if (this.autoSaveTimer !== null) {
      clearTimeout(this.autoSaveTimer);
      this.autoSaveTimer = null;
    }
    this.lastAutoSavedAt = '';
    try {
      localStorage.removeItem(this.draftStorageKey);
    } catch {
      // ignore
    }
  }

  private formatTime(date: Date): string {
    if (Number.isNaN(date.getTime())) return '';
    return date.toLocaleTimeString('vi-VN', {
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    });
  }

  toggleRubric(tempId: string): void {
    if (this.expandedRubrics.has(tempId)) {
      this.expandedRubrics.delete(tempId);
    } else {
      this.expandedRubrics.add(tempId);
    }
  }

  isRubricExpanded(tempId: string): boolean {
    return this.expandedRubrics.has(tempId);
  }

  toggleCardCollapse(tempId: string): void {
    if (this.collapsedCards.has(tempId)) {
      this.collapsedCards.delete(tempId);
    } else {
      this.collapsedCards.add(tempId);
    }
  }

  isCardCollapsed(tempId: string): boolean {
    return this.collapsedCards.has(tempId);
  }

  get areAllCollapsed(): boolean {
    return (
      this.filteredQuestions.length > 0 &&
      this.filteredQuestions.every((q) => this.collapsedCards.has(q.tempId))
    );
  }

  toggleAllCards(): void {
    if (this.areAllCollapsed) {
      for (const q of this.filteredQuestions) {
        this.collapsedCards.delete(q.tempId);
      }
    } else {
      for (const q of this.filteredQuestions) {
        this.collapsedCards.add(q.tempId);
      }
    }
  }

  balanceRubricTo10(question: ExtractedQuestion): void {
    if (question.criteria.length === 0) return;
    const diff = Math.round((10.0 - question.totalScore) * 10) / 10;
    // Cộng chênh lệch vào tiêu chí đầu tiên hoặc chia đều
    const first = question.criteria[0];
    first.maxScore = Math.max(0.5, Math.round((Number(first.maxScore) + diff) * 10) / 10);
    this.validateAllQuestions();
    this.toastService.info(`Đã tự động cân bằng tổng điểm Rubric câu ${question.code} về đúng 10.0đ.`);
  }

  removeQuestion(index: number): void {
    this.questions.splice(index, 1);
    this.validateAllQuestions();
  }

  removeQuestionById(tempId: string): void {
    const index = this.questions.findIndex((q) => q.tempId === tempId);
    if (index === -1) return;
    const removed = this.questions[index];
    const wasCollapsed = this.collapsedCards.has(tempId);
    const wasExpandedRubric = this.expandedRubrics.has(tempId);

    this.questions = this.questions.filter((q) => q.tempId !== tempId);
    this.collapsedCards.delete(tempId);
    this.expandedRubrics.delete(tempId);
    this.validateAllQuestions();

    this.toastService.info(
      `Đã xóa câu hỏi "${removed.title || removed.code}" khỏi danh sách.`,
      6000,
      {
        label: 'Hoàn tác',
        callback: () => {
          const insertAt = Math.min(index, this.questions.length);
          this.questions.splice(insertAt, 0, removed);
          if (wasCollapsed) this.collapsedCards.add(tempId);
          if (wasExpandedRubric) this.expandedRubrics.add(tempId);
          this.validateAllQuestions();
        },
      },
    );
  }

  addNewQuestionRow(): void {
    this.hasCommitted = false;
    const nextNo = this.questions.length + 1;
    this.questions.push({
      tempId: `manual-${Date.now()}`,
      code: `Q${nextNo}`,
      topic: 'Chủ đề ôn tập',
      title: `Câu hỏi ${nextNo}`,
      content: '',
      sampleAnswer: '',
      difficulty: 'medium',
      timeLimitSeconds: 180,
      parentCode: null,
      isFollowup: false,
      tags: ['CNPM'],
      criteria: [
        { name: 'Kiến thức cốt lõi', description: 'Trình bày chính xác định nghĩa trọng tâm', maxScore: 4.0 },
        { name: 'Phân tích & Ví dụ', description: 'Lấy ví dụ cụ thể minh họa bản chất vấn đề', maxScore: 4.0 },
        { name: 'Kỹ năng phản xạ', description: 'Diễn đạt tự tin, đúng thuật ngữ', maxScore: 2.0 },
      ],
      totalScore: 10.0,
      status: 'error',
      errors: ['Thiếu nội dung câu hỏi phát vấn', 'Thiếu đáp án tham chiếu (Reference Answer)'],
      warnings: [],
    });
    this.validateAllQuestions();
  }

  async resetAll(): Promise<void> {
    if (this.questions.length > 0) {
      const confirmed = await this.confirmDialog.confirm({
        title: 'Đặt lại danh sách nhập câu hỏi',
        message: `Thao tác này sẽ xóa toàn bộ ${this.questions.length} câu hỏi đang biên soạn và tệp đã chọn.`,
        confirmLabel: 'Xóa và chọn lại',
        cancelLabel: 'Quay lại',
        tone: 'danger',
        icon: 'restart_alt',
      });
      if (!confirmed) return;
    }
    this.selectedFile = null;
    this.extractResult = null;
    this.questions = [];
    this.clearDraft();
  }

  downloadTemplate(): void {
    this.practiceApi.downloadExcelTemplate().subscribe({
      next: (blob) => {
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'Mau_Ngan_Hang_Cau_Hoi_Van_Dap.xlsx';
        a.click();
        window.URL.revokeObjectURL(url);
        this.toastService.success('Đã tải xuống file mẫu Excel thành công!');
      },
      error: () => {
        this.toastService.error('Không thể tải file mẫu. Vui lòng thử lại sau.');
      },
    });
  }

  submitBatch(): void {
    this.validateAllQuestions();
    if (this.questions.length === 0) {
      this.toastService.warning('Danh sách câu hỏi đang rỗng.');
      return;
    }
    if (this.hasBlockingErrors) {
      this.toastService.warning(
        `Còn ${this.errorCount} câu hỏi có lỗi (màu đỏ). Vui lòng điền đủ nội dung và đáp án trước khi lưu!`,
      );
      this.filterMode = 'issues';
      return;
    }

    this.isSubmitting = true;
    this.practiceApi.commitBatchQuestions(this.selectedCourseId, this.questions).subscribe({
      next: (res) => {
        this.isSubmitting = false;
        this.hasCommitted = true;
        this.clearDraft();
        this.toastService.success(res.message || `Đã nhập thành công ${res.importedCount} câu hỏi vào ngân hàng!`);
        this.router.navigate(['/instructor/questions'], {
          queryParams: { courseId: this.selectedCourseId },
        });
      },
      error: () => {
        this.isSubmitting = false;
        this.toastService.error('Có lỗi xảy ra khi lưu câu hỏi vào ngân hàng.');
      },
    });
  }
}

