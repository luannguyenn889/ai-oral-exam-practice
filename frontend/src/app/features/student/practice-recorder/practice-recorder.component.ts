import {
  afterNextRender,
  ChangeDetectorRef,
  Component,
  DestroyRef,
  ElementRef,
  inject,
  Injector,
  NgZone,
  OnDestroy,
  OnInit,
  ViewChild,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { CommonModule } from '@angular/common';
import { ActivatedRoute, Router, RouterModule } from '@angular/router';
import { map, Observable, of, Subscription, switchMap, tap } from 'rxjs';
import {
  PracticeApi,
  PracticeTranscriptionStreamEvent,
} from '../../../data-access/api/practice.api';
import { ToastService } from '../../../core/services/toast.service';
import { Question } from '../../../shared/models';
import { SkeletonComponent } from '../../../shared/components/skeleton/skeleton.component';
import { ErrorStateComponent } from '../../../shared/components/error-state/error-state.component';
import { StudentHintBoxComponent } from './student-hint-box/student-hint-box.component';

@Component({
  selector: 'app-practice-recorder',
  standalone: true,
  imports: [
    CommonModule,
    RouterModule,
    SkeletonComponent,
    ErrorStateComponent,
    StudentHintBoxComponent,
  ],
  templateUrl: './practice-recorder.component.html',
  styleUrl: './practice-recorder.component.css',
})
export class PracticeRecorderComponent implements OnInit, OnDestroy {
  private route = inject(ActivatedRoute);
  private router = inject(Router);
  private practiceApi = inject(PracticeApi);
  private toast = inject(ToastService);
  private readonly zone = inject(NgZone);
  private readonly changeDetector = inject(ChangeDetectorRef);
  private readonly injector = inject(Injector);
  private readonly destroyRef = inject(DestroyRef);

  @ViewChild('audioReady') private audioReady?: ElementRef<HTMLElement>;

  questionId = '';
  question: Question | null = null;
  courseCode = '';
  courseName = '';
  loading = true;
  error: string | null = null;

  // Audio recording state
  isRecording = false;
  isPaused = false;
  startingRecording = false;
  finishingRecording = false;
  recordingSeconds = 0;
  private timerInterval: ReturnType<typeof setInterval> | null = null;
  private recordingStartedAt: number | null = null;
  private recordedMilliseconds = 0;
  private mediaRecorder: MediaRecorder | null = null;
  private destroyed = false;

  recordedBlob: Blob | null = null;
  audioPreviewUrl: string | null = null;
  selectedFileName: string | null = null;

  submitting = false;
  submissionError: string | null = null;
  transcriptionStage: 'idle' | 'uploading' | 'transcribing' | 'correcting' = 'idle';
  readonly transcriptionStages = [
    { key: 'uploading' as const, label: 'Đang gửi bản ghi' },
    { key: 'transcribing' as const, label: 'Đang nhận dạng' },
    { key: 'correcting' as const, label: 'Đang hiệu đính' },
  ];
  private sessionId: string | null = null;
  private audioUploaded = false;
  private overLimitNotified = false;
  private activeSubmissionSub: Subscription | null = null;

  get submitLabel(): string {
    if (this.submitting) {
      if (this.transcriptionStage === 'correcting') return 'Đang hiệu đính bản chép lời…';
      if (this.transcriptionStage === 'transcribing' || this.audioUploaded) {
        return 'Đang nhận dạng giọng nói…';
      }
      return 'Đang gửi bản ghi…';
    }
    if (this.submissionError) {
      return this.audioUploaded ? 'Thử lại nhận dạng' : 'Thử gửi lại';
    }
    return 'Nộp âm thanh & Chuyển thành văn bản (Bước 2)';
  }

  stageState(stageKey: 'uploading' | 'transcribing' | 'correcting'): 'done' | 'active' | 'pending' {
    const order = ['uploading', 'transcribing', 'correcting'] as const;
    const currentIdx = order.indexOf(
      this.transcriptionStage === 'idle' ? 'uploading' : this.transcriptionStage,
    );
    const targetIdx = order.indexOf(stageKey);
    if (targetIdx < currentIdx) return 'done';
    if (targetIdx === currentIdx) return 'active';
    return 'pending';
  }

  get timeLimitSeconds(): number {
    return this.question?.timeLimitSeconds || 180;
  }

  get timeProgressPercent(): number {
    if (this.timeLimitSeconds <= 0) return 0;
    return Math.min(100, Math.round((this.recordingSeconds / this.timeLimitSeconds) * 100));
  }

  get isNearTimeLimit(): boolean {
    return (
      this.recordingSeconds >= Math.floor(this.timeLimitSeconds * 0.8) &&
      this.recordingSeconds <= this.timeLimitSeconds
    );
  }

  get isOverTimeLimit(): boolean {
    return this.recordingSeconds > this.timeLimitSeconds;
  }

  get remainingSeconds(): number {
    return Math.max(0, this.timeLimitSeconds - this.recordingSeconds);
  }

  ngOnInit(): void {
    this.questionId = this.route.snapshot.paramMap.get('questionId') || '';
    this.loadQuestion();
  }

  ngOnDestroy(): void {
    this.destroyed = true;
    this.activeSubmissionSub?.unsubscribe();
    this.activeSubmissionSub = null;
    this.releaseRecorder();
    this.revokePreview();
  }

  private releaseRecorder(): void {
    this.stopTimer();
    const recorder = this.mediaRecorder;
    if (recorder) {
      recorder.onstop = null;
      recorder.ondataavailable = null;
      if (recorder.state !== 'inactive') recorder.stop();
      recorder.stream.getTracks().forEach(track => track.stop());
      this.mediaRecorder = null;
    }
  }

  get displayCourseCode(): string {
    return this.courseCode || this.question?.courseId || '';
  }

  loadQuestion(): void {
    this.loading = true;
    this.error = null;
    this.practiceApi.getQuestion(this.questionId).subscribe({
      next: (q) => {
        this.question = q;
        this.loading = false;
        this.resolveCourseLabel(q.courseId);
      },
      error: () => {
        this.error = 'Không tìm thấy câu hỏi yêu cầu. Vui lòng quay lại ngân hàng câu hỏi.';
        this.loading = false;
      },
    });
  }

  private resolveCourseLabel(courseId: string): void {
    if (!courseId) return;
    this.practiceApi.getCourses().subscribe({
      next: (courses) => {
        const matched = courses.find((c) => c.id === courseId || c.code === courseId);
        if (matched) {
          this.courseCode = matched.code;
          this.courseName = matched.name;
        }
      },
      error: () => {
        // Giữ fallback courseId nếu không tải được danh sách môn học
      },
    });
  }

  formatDuration(sec: number): string {
    const mins = Math.floor(sec / 60);
    const secs = sec % 60;
    return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
  }

  async startRecording(): Promise<void> {
    if (this.startingRecording || this.mediaRecorder || this.submitting) return;
    this.startingRecording = true;
    let stream: MediaStream | undefined;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (this.destroyed) {
        stream.getTracks().forEach(track => track.stop());
        return;
      }
      const audioChunks: Blob[] = [];
      const recorder = new MediaRecorder(stream);

      recorder.ondataavailable = (e) => {
        if (e.data && e.data.size > 0) {
          audioChunks.push(e.data);
        }
      };

      recorder.onstop = () => this.zone.run(() => {
        recorder.stream.getTracks().forEach(track => track.stop());
        this.mediaRecorder = null;
        this.isRecording = false;
        this.isPaused = false;
        this.finishingRecording = false;
        this.stopTimer();
        this.changeDetector.markForCheck();
        const blob = new Blob(audioChunks, { type: 'audio/webm' });
        if (!blob.size) {
          this.toast.error('Bản ghi không có dữ liệu âm thanh. Vui lòng thu lại.');
          return;
        }
        this.setAudioBlob(blob, 'Ban_ghi_am_truc_tiep.webm');
        afterNextRender({
          write: () => this.audioReady?.nativeElement.scrollIntoView({
            behavior: 'smooth',
            block: 'nearest',
          }),
        }, { injector: this.injector });
      });

      recorder.start();
      this.mediaRecorder = recorder;
      this.clearAudio();
      this.isRecording = true;
      this.startTimer();
    } catch {
      stream?.getTracks().forEach(track => track.stop());
      if (this.destroyed) return;
      this.toast.error(
        'Không thể truy cập microphone. Bạn vẫn có thể tải file âm thanh để luyện tập.',
      );
    } finally {
      this.startingRecording = false;
      if (!this.destroyed) this.changeDetector.markForCheck();
    }
  }

  stopRecording(): void {
    if (this.mediaRecorder && this.mediaRecorder.state !== 'inactive') {
      this.finishingRecording = true;
      this.mediaRecorder.stop();
    }
    this.isRecording = false;
    this.isPaused = false;
    this.stopTimer();
  }

  togglePause(): void {
    const recorder = this.mediaRecorder;
    if (recorder?.state === 'recording') {
      recorder.pause();
      this.isPaused = true;
      this.stopTimer();
    } else if (recorder?.state === 'paused') {
      recorder.resume();
      this.isPaused = false;
      this.startTimer();
    }
  }

  cancelRecording(): void {
    if (!this.isRecording) return;
    this.releaseRecorder();
    this.isRecording = false;
    this.isPaused = false;
    this.clearAudio();
  }

  onAudioFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    if (!input.files || input.files.length === 0) return;
    const file = input.files[0];
    input.value = '';
    this.clearAudio();
    this.setAudioBlob(file, file.name);
  }

  private revokePreview(): void {
    if (this.audioPreviewUrl) {
      URL.revokeObjectURL(this.audioPreviewUrl);
      this.audioPreviewUrl = null;
    }
  }

  private clearAudio(): void {
    this.activeSubmissionSub?.unsubscribe();
    this.activeSubmissionSub = null;
    this.revokePreview();
    this.recordedBlob = null;
    this.selectedFileName = null;
    this.recordingSeconds = 0;
    this.recordedMilliseconds = 0;
    this.overLimitNotified = false;
    this.sessionId = null;
    this.audioUploaded = false;
    this.submissionError = null;
    this.transcriptionStage = 'idle';
  }

  private setAudioBlob(blob: Blob, filename: string): void {
    this.revokePreview();
    this.recordedBlob = blob;
    this.selectedFileName = filename;
    if (blob.size > 100) {
      this.audioPreviewUrl = URL.createObjectURL(blob);
    } else {
      this.audioPreviewUrl = null;
    }
  }

  submitAudioAndTranscribe(): void {
    if (!this.question || !this.recordedBlob || this.submitting ||
        this.startingRecording || this.isRecording || this.finishingRecording) return;
    const audio = this.recordedBlob;
    this.submitting = true;
    this.submissionError = null;
    this.transcriptionStage = this.audioUploaded ? 'transcribing' : 'uploading';
    const sessionId$ = this.sessionId
      ? of(this.sessionId)
      : this.practiceApi.createPracticeSession(this.question.id).pipe(
        map(session => session.id),
      );

    this.activeSubmissionSub?.unsubscribe();
    this.activeSubmissionSub = sessionId$.pipe(
      switchMap(sessionId => {
        this.sessionId = sessionId;
        const upload$: Observable<unknown> = this.audioUploaded
          ? of(null)
          : this.practiceApi.uploadAudio(sessionId, audio).pipe(
            tap(() => {
              this.audioUploaded = true;
              this.transcriptionStage = 'transcribing';
              this.changeDetector.markForCheck();
            }),
          );
        return upload$.pipe(
          switchMap((): Observable<PracticeTranscriptionStreamEvent> => {
            this.transcriptionStage = 'transcribing';
            this.changeDetector.markForCheck();
            if (this.practiceApi.requestTranscriptionStream) {
              return this.practiceApi.requestTranscriptionStream(sessionId);
            }
            return this.practiceApi.requestTranscription(sessionId).pipe(
              map((res): PracticeTranscriptionStreamEvent => ({
                type: 'result',
                status: res.status,
                jobId: res.jobId,
              })),
            );
          }),
          tap((event) => {
            if (event.type === 'stage') {
              this.transcriptionStage = event.stage;
              this.changeDetector.markForCheck();
            } else if (event.type === 'result') {
              this.toast.success('Đã chuyển giọng nói thành văn bản. Bạn có thể kiểm tra bản chép lời.');
              void this.router.navigate(['/student/sessions', sessionId, 'transcript']);
            }
          }),
        );
      }),
      takeUntilDestroyed(this.destroyRef),
    ).subscribe({
      complete: () => {
        this.submitting = false;
        this.transcriptionStage = 'idle';
        this.activeSubmissionSub = null;
        this.changeDetector.markForCheck();
      },
      error: (err: unknown) => {
        this.submitting = false;
        this.transcriptionStage = 'idle';
        this.activeSubmissionSub = null;
        const errMessage = err instanceof Error ? err.message : '';
        if (this.audioUploaded && errMessage && errMessage.includes('Mất kết nối')) {
          this.submissionError = errMessage;
        } else if (this.audioUploaded) {
          this.submissionError = 'Nhận dạng giọng nói chưa thành công. Bạn có thể thử lại với bản ghi này.';
        } else if (this.sessionId) {
          this.submissionError = 'Chưa tải được bản ghi âm. Bạn có thể thử gửi lại.';
        } else {
          this.submissionError = 'Chưa tạo được phiên luyện tập. Bạn có thể thử gửi lại.';
        }
        this.changeDetector.markForCheck();
      },
    });
  }

  private startTimer(): void {
    this.recordingStartedAt = performance.now();
    this.timerInterval = setInterval(() => {
      this.updateRecordingSeconds();
      if (!this.overLimitNotified && this.recordingSeconds > this.timeLimitSeconds) {
        this.overLimitNotified = true;
        this.toast.warning(
          `Bạn đã vượt quá thời gian gợi ý (${this.formatDuration(this.timeLimitSeconds)}). Bạn có thể tóm ý kết thúc và bấm Dừng thu âm.`,
        );
      }
    }, 250);
  }

  private stopTimer(): void {
    if (this.timerInterval !== null) {
      clearInterval(this.timerInterval);
      this.timerInterval = null;
    }
    if (this.recordingStartedAt !== null) {
      this.recordedMilliseconds += performance.now() - this.recordingStartedAt;
      this.recordingStartedAt = null;
      this.updateRecordingSeconds();
    }
  }

  private updateRecordingSeconds(): void {
    const activeMilliseconds = this.recordingStartedAt === null ? 0 : performance.now() - this.recordingStartedAt;
    this.recordingSeconds = Math.floor((this.recordedMilliseconds + activeMilliseconds) / 1000);
  }
}

