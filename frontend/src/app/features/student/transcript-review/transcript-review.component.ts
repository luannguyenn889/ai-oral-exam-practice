import { ChangeDetectorRef, Component, DestroyRef, inject, OnDestroy, OnInit } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterModule } from '@angular/router';
import { map, Observable, Subscription, switchMap } from 'rxjs';
import {
  PracticeApi,
  PracticeEvaluationStage,
  PracticeEvaluationStreamEvent,
} from '../../../data-access/api/practice.api';
import { AiRagService, formatAiHttpError } from '../../../core/services/ai-rag.service';
import { ToastService } from '../../../core/services/toast.service';
import { PracticeSession, Question } from '../../../shared/models';
import { SkeletonComponent } from '../../../shared/components/skeleton/skeleton.component';
import { ErrorStateComponent } from '../../../shared/components/error-state/error-state.component';

@Component({
  selector: 'app-transcript-review',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterModule, SkeletonComponent, ErrorStateComponent],
  templateUrl: './transcript-review.component.html',
  styleUrl: './transcript-review.component.css',
})
export class TranscriptReviewComponent implements OnInit, OnDestroy {
  private route = inject(ActivatedRoute);
  private router = inject(Router);
  private practiceApi = inject(PracticeApi);
  private aiRagService = inject(AiRagService);
  private toast = inject(ToastService);
  private readonly changeDetector = inject(ChangeDetectorRef);
  private readonly destroyRef = inject(DestroyRef);

  sessionId = '';
  session: PracticeSession | null = null;
  question: Question | null = null;
  courseLabel = '';
  editedTranscript = '';
  showRawComparison = true;

  loading = true;
  error: string | null = null;
  correcting = false;
  grading = false;
  gradingStage: 'idle' | PracticeEvaluationStage = 'idle';
  gradingError: string | null = null;
  readonly gradingStages: { key: PracticeEvaluationStage; label: string }[] = [
    { key: 'retrieving_rag', label: 'Đang truy xuất giáo trình' },
    { key: 'grading_rubric', label: 'Đang chấm theo rubric' },
    { key: 'verifying_citations', label: 'Đang kiểm tra dẫn chứng' },
    { key: 'saving_result', label: 'Đang lưu kết quả' },
  ];
  private activeGradingSub: Subscription | null = null;

  get evaluateButtonLabel(): string {
    if (this.grading) {
      const active = this.gradingStages.find((s) => s.key === this.gradingStage);
      return active ? `${active.label}…` : 'Đang chuẩn bị chấm điểm…';
    }
    if (this.gradingError) {
      return 'Thử chấm lại';
    }
    return 'Xác nhận nội dung & Chấm điểm với Hybrid RAG (Bước 3)';
  }

  gradingStageState(stageKey: PracticeEvaluationStage): 'done' | 'active' | 'pending' {
    const order: PracticeEvaluationStage[] = [
      'retrieving_rag',
      'grading_rubric',
      'verifying_citations',
      'saving_result',
    ];
    const currentIdx = order.indexOf(
      this.gradingStage === 'idle' ? 'retrieving_rag' : this.gradingStage,
    );
    const targetIdx = order.indexOf(stageKey);
    if (targetIdx < currentIdx) return 'done';
    if (targetIdx === currentIdx) return 'active';
    return 'pending';
  }

  ngOnInit(): void {
    this.sessionId = this.route.snapshot.paramMap.get('sessionId') || '';
    this.loadSession();
  }

  ngOnDestroy(): void {
    this.activeGradingSub?.unsubscribe();
    this.activeGradingSub = null;
  }

  loadSession(): void {
    this.loading = true;
    this.error = null;
    this.courseLabel = '';
    this.practiceApi.getPracticeSession(this.sessionId).subscribe({
      next: (s) => {
        this.session = s;
        this.editedTranscript = s.transcript || s.rawTranscript || '';
        this.practiceApi.getQuestion(s.questionId).subscribe({
          next: (q) => {
            this.question = q;
            this.loadCourseLabel(s, q.courseId);
            this.loading = false;
          },
          error: () => {
            this.loading = false;
          },
        });
      },
      error: () => {
        this.error = 'Không tìm thấy phiên luyện tập này.';
        this.loading = false;
      },
    });
  }

  private loadCourseLabel(session: PracticeSession, courseId: string): void {
    const name = session.courseName?.trim();
    const code = session.courseCode?.trim();
    this.courseLabel = name || code || '';
    if ((name && name !== 'Học phần vấn đáp') || !courseId) return;

    this.practiceApi.getCourses().pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: (courses) => {
        if (this.session !== session) return;
        const course = courses.find(item => item.id === courseId || item.code === courseId);
        this.courseLabel = course?.name?.trim() || course?.code?.trim() || code || name || '';
        this.changeDetector.markForCheck();
      },
      error: () => {
        // Keep the label from the session if the course list is unavailable.
      },
    });
  }

  runAiSpellCorrectionAgain(): void {
    if (!this.editedTranscript.trim()) return;
    this.correcting = true;
    const rubricSummary = (this.question?.rubric?.criteria || [])
      .map((c) => `${c.name}: ${c.description}`)
      .join('; ');

    this.aiRagService
      .correctTranscript(
        this.editedTranscript,
        this.question?.content || this.session?.questionTitle || '',
        rubricSummary,
      )
      .subscribe({
        next: (res) => {
          this.correcting = false;
          this.editedTranscript = res.correctedTranscript;
          this.toast.success(
            'Đã nhận bản chép lời để kiểm tra lại chính tả và thuật ngữ theo ngữ cảnh câu hỏi.',
          );
        },
        error: (err) => {
          this.correcting = false;
          this.toast.error(
            formatAiHttpError(err, 'Không thể kết nối AI Service để hiệu đính chính tả.'),
          );
        },
      });
  }

  fillSampleAnswerForTesting(): void {
    if (this.question?.sampleAnswer) {
      this.editedTranscript = this.question.sampleAnswer;
      this.toast.info('Đã điền nội dung trả lời mẫu để bạn thử nghiệm chấm điểm với Hybrid RAG.');
    }
  }

  confirmAndEvaluate(): void {
    if (!this.session || !this.editedTranscript.trim() || this.grading) return;
    const sessionId = this.session.id;
    this.grading = true;
    this.gradingError = null;
    this.gradingStage = 'retrieving_rag';
    this.changeDetector.markForCheck();

    this.activeGradingSub?.unsubscribe();
    this.activeGradingSub = this.practiceApi
      .saveConfirmedTranscript(sessionId, this.editedTranscript)
      .pipe(
        switchMap((): Observable<PracticeEvaluationStreamEvent> => {
          if (this.practiceApi.requestEvaluationStream) {
            return this.practiceApi.requestEvaluationStream(sessionId);
          }
          return this.practiceApi.requestEvaluation(sessionId).pipe(
            map((res): PracticeEvaluationStreamEvent => ({
              type: 'result',
              status: res.status,
              jobId: res.jobId,
              sessionId: res.sessionId,
              persisted: res.persisted,
            })),
          );
        }),
        takeUntilDestroyed(this.destroyRef),
      )
      .subscribe({
        next: (event) => {
          if (event.type === 'stage') {
            this.gradingStage = event.stage;
            this.changeDetector.markForCheck();
            return;
          }

          this.grading = false;
          this.gradingStage = 'idle';
          this.activeGradingSub = null;
          if (event.persisted === false) {
            this.toast.warning(
              'AI đã chấm xong nhưng chưa đồng bộ được lịch sử lên máy chủ. Vui lòng kiểm tra kết nối Backend.',
            );
          } else {
            this.toast.success(
              'Đã hoàn tất đối chiếu giáo trình Hybrid RAG, chấm điểm Rubric và lưu lịch sử!',
            );
          }
          this.changeDetector.markForCheck();
          void this.router.navigate(['/student/sessions', event.sessionId || sessionId, 'result']);
        },
        error: (err: unknown) => {
          this.grading = false;
          this.gradingStage = 'idle';
          this.activeGradingSub = null;
          const message =
            err instanceof Error && err.message.trim()
              ? err.message
              : 'Có lỗi trong quá trình chấm điểm AI. Bản chép lời của bạn vẫn được giữ nguyên để thử lại.';
          this.gradingError = message;
          this.toast.error(message);
          this.changeDetector.markForCheck();
        },
      });
  }
}

