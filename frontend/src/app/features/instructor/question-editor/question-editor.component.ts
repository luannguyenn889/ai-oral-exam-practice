import { Component, ElementRef, HostListener, inject, OnDestroy, OnInit, ViewChild } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterModule } from '@angular/router';
import { PracticeApi } from '../../../data-access/api/practice.api';
import { AiRagService } from '../../../core/services/ai-rag.service';
import { AiChatBridgeService } from '../../../core/services/ai-chat-bridge.service';
import { Subscription } from 'rxjs';
import { AnswerStyleOption, Course, Question, RagChunkResult } from '../../../shared/models';
import { ToastService } from '../../../core/services/toast.service';
import { AuthService } from '../../../core/auth/auth.service';
import { HasUnsavedChanges } from '../../../core/guards/unsaved-changes.guard';
import { cleanHtmlToPlainText } from '../../../shared/utils/text.util';
import { isPdfSource } from '../../../shared/utils/rag-highlight.util';
import { RagHighlightedTextComponent } from '../../../shared/components/rag-highlighted-text/rag-highlighted-text.component';
import { RagChunkPreviewModalComponent } from '../course-documents/rag-chunk-preview-modal/rag-chunk-preview-modal.component';

@Component({
  selector: 'app-question-editor',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    RouterModule,
    RagHighlightedTextComponent,
    RagChunkPreviewModalComponent,
  ],
  templateUrl: './question-editor.component.html',
  styleUrl: './question-editor.component.css',
})
export class QuestionEditorComponent implements OnInit, OnDestroy, HasUnsavedChanges {
  private route = inject(ActivatedRoute);
  private router = inject(Router);
  private practiceApi = inject(PracticeApi);
  private aiRagService = inject(AiRagService);
  private aiChatBridge = inject(AiChatBridgeService);
  private toastService = inject(ToastService);
  private chatBridgeSub: Subscription | null = null;
  private authService = inject(AuthService);

  @ViewChild('courseSelect') courseSelectRef?: ElementRef<HTMLSelectElement>;
  @ViewChild('questionTitleInput') questionTitleRef?: ElementRef<HTMLInputElement>;
  @ViewChild('questionContentInput') questionContentRef?: ElementRef<HTMLTextAreaElement>;

  isEditMode = false;
  questionId: string | null = null;
  loading = false;
  saving = false;
  formSubmitted = false;
  isDirty = false;
  courses: Course[] = [];

  // Form Model
  courseId = '';
  topic = '';
  title = '';
  content = '';
  sampleAnswer = '';
  difficulty: 'easy' | 'medium' | 'hard' = 'medium';
  timeLimitMinutes = 3;
  tagsString = '';

  // Human-in-the-loop (AI khởi tạo từ RAG -> Giảng viên chọn lọc, chỉnh sửa & duyệt)
  readonly answerStyleOptions: {
    value: AnswerStyleOption;
    label: string;
    icon: string;
    hint: string;
  }[] = [
    {
      value: 'short',
      label: 'Trả lời ngắn',
      icon: 'short_text',
      hint: 'Chốt ý cốt lõi, 3–5 gạch đầu dòng súc tích (dùng cho câu hỏi nhanh).',
    },
    {
      value: 'presentation',
      label: 'Trả lời trình bày',
      icon: 'record_voice_over',
      hint: 'Bố cục nói mạch lạc: Khái niệm → Cơ chế → Ví dụ ngắn (phù hợp SV trình bày miệng).',
    },
    {
      value: 'detailed',
      label: 'Trả lời dài',
      icon: 'subject',
      hint: 'Phân tích sâu, đầy đủ chi tiết lý thuyết, so sánh/ưu-nhược điểm và mở rộng.',
    },
  ];
  selectedAnswerStyle: AnswerStyleOption = 'presentation';
  draftsByStyle: Partial<Record<AnswerStyleOption, string>> = {};
  isSuggestingAnswer = false;
  aiElapsedSeconds = 0;
  private aiTimerId: ReturnType<typeof setInterval> | null = null;
  ragReferences: RagChunkResult[] = [];
  selectedRagChunkIds = new Set<string>();
  showRagReferences = true;
  inspectingChunk: RagChunkResult | null = null;
  ragSuggestModel = '';
  ragSuggestEmbeddingModel = '';
  ragSuggestRerankerModel = '';
  ragSuggestNotice = '';
  answerReviewStatus: 'manual' | 'ai_draft' | 'approved' = 'manual';
  approvedAt = '';

  @HostListener('window:beforeunload', ['$event'])
  onBeforeUnload(event: BeforeUnloadEvent): void {
    if (this.hasUnsavedChanges()) {
      event.preventDefault();
      event.returnValue = '';
    }
  }

  hasUnsavedChanges(): boolean {
    return this.isDirty && !this.saving;
  }

  markDirty(): void {
    if (!this.loading) {
      this.isDirty = true;
    }
  }

  get courseError(): string | null {
    if (!this.formSubmitted) return null;
    if (!this.courseId) return 'Vui lòng chọn môn học.';
    return null;
  }

  get titleError(): string | null {
    if (!this.formSubmitted) return null;
    if (!this.title.trim()) return 'Vui lòng nhập tiêu đề tóm tắt câu hỏi.';
    return null;
  }

  get contentError(): string | null {
    if (!this.formSubmitted) return null;
    if (!this.content.trim()) return 'Vui lòng nhập nội dung câu hỏi phát vấn.';
    return null;
  }

  get selectedAnswerStyleMeta() {
    return (
      this.answerStyleOptions.find((opt) => opt.value === this.selectedAnswerStyle) ||
      this.answerStyleOptions[1]
    );
  }

  hasDraftForStyle(style: AnswerStyleOption): boolean {
    return !!(this.draftsByStyle[style] && this.draftsByStyle[style]!.trim());
  }

  selectAnswerStyle(style: AnswerStyleOption): void {
    if (this.isSuggestingAnswer || this.selectedAnswerStyle === style) {
      return;
    }
    if (this.hasDraftForStyle(this.selectedAnswerStyle) && this.sampleAnswer.trim()) {
      this.draftsByStyle[this.selectedAnswerStyle] = this.sampleAnswer;
    }
    this.selectedAnswerStyle = style;
    const cachedDraft = this.draftsByStyle[style];
    if (cachedDraft && cachedDraft.trim()) {
      this.sampleAnswer = cachedDraft;
      if (this.answerReviewStatus === 'manual') {
        this.answerReviewStatus = 'ai_draft';
      }
      this.toastService.info(
        `Đã chuyển sang bản nháp "${this.selectedAnswerStyleMeta.label}" đã sinh trước đó.`,
      );
    }
  }

  get selectedCourseCode(): string {
    const found = this.courses.find((c) => c.id === this.courseId);
    return (found?.code || this.courseId || 'IT2030').trim().toUpperCase();
  }

  get selectedRagCount(): number {
    return this.ragReferences.filter((r) => this.selectedRagChunkIds.has(r.chunkId)).length;
  }

  toggleRagReferences(): void {
    this.showRagReferences = !this.showRagReferences;
  }

  isPdfChunk(chunk: RagChunkResult): boolean {
    return isPdfSource(chunk.source);
  }

  openDocument(event: MouseEvent, url: string): void {
    this.aiRagService.openDocument(event, url);
  }

  getChunkDocumentUrl(chunk: RagChunkResult): string {
    return this.aiRagService.getChunkDocumentUrl(this.selectedCourseCode, chunk);
  }

  openChunkPreview(chunk: RagChunkResult): void {
    this.inspectingChunk = chunk;
  }

  closeChunkPreview(): void {
    this.inspectingChunk = null;
  }

  get aiRunningStepText(): string {
    if (this.aiElapsedSeconds < 3) {
      return 'Đang truy xuất Hybrid RAG & chấm lại Cross-Encoder Rerank...';
    }
    return 'AI đang tổng hợp Đáp án mẫu chuẩn từ các đoạn giáo trình...';
  }

  formatAiElapsed(): string {
    const mins = Math.floor(this.aiElapsedSeconds / 60);
    const secs = this.aiElapsedSeconds % 60;
    return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
  }

  private startAiTimer(): void {
    this.stopAiTimer();
    this.aiElapsedSeconds = 0;
    this.aiTimerId = setInterval(() => {
      this.aiElapsedSeconds += 1;
    }, 1000);
  }

  private stopAiTimer(): void {
    if (this.aiTimerId !== null) {
      clearInterval(this.aiTimerId);
      this.aiTimerId = null;
    }
  }

  ngOnDestroy(): void {
    this.stopAiTimer();
    this.chatBridgeSub?.unsubscribe();
  }

  ngOnInit(): void {
    this.chatBridgeSub = this.aiChatBridge.apply$.subscribe((payload) => {
      const cleaned = cleanHtmlToPlainText(payload.text);
      if (!cleaned) return;
      if (payload.target === 'content') {
        this.content = cleaned;
        this.markDirty();
        this.toastService.success('Đã chèn nội dung từ Trợ lý AI vào Câu hỏi phát vấn.');
      } else {
        this.sampleAnswer = cleaned;
        this.answerReviewStatus = 'ai_draft';
        this.approvedAt = '';
        this.markDirty();
        this.toastService.success('Đã áp dụng nội dung từ Trợ lý AI vào Đáp án mẫu. Giảng viên vui lòng rà soát và duyệt.');
      }
    });

    this.questionId = this.route.snapshot.paramMap.get('questionId');
    this.isEditMode = !!this.questionId;

    const queryCourseId = this.route.snapshot.queryParamMap.get('courseId');
    if (queryCourseId) {
      this.courseId = queryCourseId;
    }

    this.loadCourses();

    if (this.isEditMode && this.questionId) {
      this.loadQuestion(this.questionId);
    }
  }

  loadCourses(): void {
    const isAdmin = this.authService.getRole() === 'admin';
    this.practiceApi.getCourses(!isAdmin).subscribe({
      next: (data) => {
        this.courses = data;
        if (!this.courseId && this.courses.length > 0) {
          this.courseId = this.courses[0].id;
        }
      },
      error: () => {
        this.toastService.error('Không thể tải danh sách môn học.');
      },
    });
  }

  loadQuestion(id: string): void {
    this.loading = true;
    this.practiceApi.getQuestion(id).subscribe({
      next: (q) => {
        this.courseId = q.courseId;
        this.topic = q.topic || '';
        this.title = cleanHtmlToPlainText(q.title);
        this.content = cleanHtmlToPlainText(q.content);
        this.sampleAnswer = cleanHtmlToPlainText(q.sampleAnswer);
        this.difficulty = q.difficulty || 'medium';
        this.timeLimitMinutes = q.timeLimitSeconds ? Math.round(q.timeLimitSeconds / 60) : 3;
        this.tagsString = q.tags ? q.tags.join(', ') : '';
        this.loading = false;
      },
      error: () => {
        this.toastService.error('Không thể tải thông tin câu hỏi.');
        this.loading = false;
      },
    });
  }

  setDifficulty(diff: 'easy' | 'medium' | 'hard'): void {
    if (this.difficulty !== diff) {
      this.difficulty = diff;
      this.markDirty();
    }
  }

  generateAiAnswerFromRag(useSelectedChunksOnly = false): void {
    const queryQuestion = this.content.trim() || this.title.trim();
    if (!queryQuestion) {
      this.toastService.warning(
        'Vui lòng nhập tiêu đề hoặc nội dung câu hỏi trước khi gọi AI gợi ý đáp án.',
      );
      return;
    }
    if (!this.courseId) {
      this.toastService.warning('Vui lòng chọn môn học để truy xuất đúng giáo trình RAG.');
      return;
    }
    if (useSelectedChunksOnly && this.selectedRagCount === 0) {
      this.toastService.warning('Vui lòng chọn ít nhất 1 đoạn trích giáo trình RAG làm căn cứ.');
      return;
    }

    const targetStyle = this.selectedAnswerStyle;
    this.isSuggestingAnswer = true;
    this.startAiTimer();
    this.aiRagService
      .suggestReferenceAnswer({
        courseId: this.selectedCourseCode,
        question: queryQuestion,
        topic: this.topic.trim() || undefined,
        answerStyle: targetStyle,
        topK: 4,
        searchMode: 'hybrid',
        includeRubric: false,
        selectedChunkIds: useSelectedChunksOnly
          ? Array.from(this.selectedRagChunkIds)
          : undefined,
      })
      .subscribe({
        next: (res) => {
          this.isSuggestingAnswer = false;
          this.stopAiTimer();
          const cleaned = cleanHtmlToPlainText(res.sampleAnswer);
          this.sampleAnswer = cleaned;
          this.markDirty();
          const resolvedStyle = res.answerStyle || targetStyle;
          this.selectedAnswerStyle = resolvedStyle;
          this.draftsByStyle[resolvedStyle] = cleaned;
          this.ragReferences = res.ragReferences || [];
          this.selectedRagChunkIds = new Set(
            res.usedChunkIds && res.usedChunkIds.length > 0
              ? res.usedChunkIds
              : this.ragReferences.map((r) => r.chunkId),
          );
          this.ragSuggestModel = res.llmModel;
          this.ragSuggestEmbeddingModel = res.embeddingModel || '';
          this.ragSuggestRerankerModel = res.rerankerModel || '';
          this.ragSuggestNotice = res.notice;
          this.answerReviewStatus = 'ai_draft';
          this.approvedAt = '';
          const styleLabel = this.selectedAnswerStyleMeta.label;
          if (res.warnings && res.warnings.length > 0) {
            this.toastService.warning(res.warnings.join(' | '));
          } else {
            this.toastService.info(
              this.ragReferences.length > 0
                ? `AI đã khởi tạo bản nháp "${styleLabel}" từ ${this.selectedRagCount} đoạn giáo trình RAG. Giảng viên vui lòng rà soát và duyệt.`
                : `AI đã khởi tạo bản nháp "${styleLabel}" (chưa có giáo trình RAG cho môn này). Giảng viên vui lòng rà soát và duyệt.`,
            );
          }
        },
        error: () => {
          this.isSuggestingAnswer = false;
          this.stopAiTimer();
          this.toastService.error(
            'Không thể kết nối AI Service để gợi ý đáp án. Hãy kiểm tra AI Service đang chạy.',
          );
        },
      });
  }

  isRagChunkSelected(chunkId: string): boolean {
    return this.selectedRagChunkIds.has(chunkId);
  }

  toggleRagChunk(chunkId: string): void {
    if (this.selectedRagChunkIds.has(chunkId)) {
      this.selectedRagChunkIds.delete(chunkId);
    } else {
      this.selectedRagChunkIds.add(chunkId);
    }
  }

  approveAnswer(): void {
    if (!this.sampleAnswer.trim()) {
      this.toastService.warning('Chưa có nội dung đáp án mẫu để duyệt.');
      return;
    }
    this.answerReviewStatus = 'approved';
    const now = new Date();
    this.approvedAt = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;
    this.toastService.success(
      'Giảng viên đã duyệt Đáp án mẫu. Đây sẽ là nguồn đối chiếu chính khi AI chấm bài.',
    );
  }

  onSampleAnswerChange(): void {
    this.markDirty();
    if (this.hasDraftForStyle(this.selectedAnswerStyle)) {
      this.draftsByStyle[this.selectedAnswerStyle] = this.sampleAnswer;
    }
    if (this.answerReviewStatus === 'approved') {
      const now = new Date();
      this.approvedAt = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;
    }
  }

  save(proceedToRubric = false): void {
    this.formSubmitted = true;
    if (!this.courseId) {
      this.courseSelectRef?.nativeElement.focus();
      this.toastService.warning('Vui lòng chọn môn học.');
      return;
    }
    if (!this.title.trim()) {
      this.questionTitleRef?.nativeElement.focus();
      this.toastService.warning('Vui lòng nhập tiêu đề câu hỏi.');
      return;
    }
    if (!this.content.trim()) {
      this.questionContentRef?.nativeElement.focus();
      this.toastService.warning('Vui lòng nhập nội dung câu hỏi phát vấn.');
      return;
    }

    const tags = this.tagsString
      .split(',')
      .map((t) => t.trim())
      .filter((t) => t.length > 0);

    const questionPayload: Partial<Question> = {
      id: this.questionId || undefined,
      courseId: this.courseId,
      topic: this.topic.trim(),
      title: this.title.trim(),
      content: this.content.trim(),
      sampleAnswer: this.sampleAnswer.trim(),
      difficulty: this.difficulty,
      timeLimitSeconds: (this.timeLimitMinutes || 3) * 60,
      tags: tags.length > 0 ? tags : ['CNPM'],
    };

    this.saving = true;
    this.practiceApi.saveQuestion(questionPayload).subscribe({
      next: (saved) => {
        this.saving = false;
        this.isDirty = false;
        this.formSubmitted = false;
        this.toastService.success(
          this.isEditMode ? 'Cập nhật câu hỏi thành công!' : 'Tạo mới câu hỏi thành công!',
        );

        if (proceedToRubric) {
          this.router.navigate(['/instructor/questions', saved.id, 'rubric']);
        } else {
          this.router.navigate(['/instructor/questions'], {
            queryParams: { courseId: this.courseId },
          });
        }
      },
      error: () => {
        this.saving = false;
        this.toastService.error('Có lỗi xảy ra khi lưu câu hỏi.');
      },
    });
  }
}
