import { Component, inject, NgZone, OnDestroy, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterModule } from '@angular/router';
import { Subscription } from 'rxjs';
import { PracticeApi } from '../../../data-access/api/practice.api';
import {
  AiRagService,
  TtsVoiceOption,
  extractAiHttpStatus,
  formatAiHttpError,
} from '../../../core/services/ai-rag.service';
import { ToastService } from '../../../core/services/toast.service';
import { CriterionEvaluation, Evaluation, PracticeSession, Question } from '../../../shared/models';
import { SkeletonComponent } from '../../../shared/components/skeleton/skeleton.component';
import { ErrorStateComponent } from '../../../shared/components/error-state/error-state.component';
import { ErrorCitationListComponent } from './error-citation-list/error-citation-list.component';
import { cleanHtmlToPlainText } from '../../../shared/utils/text.util';

@Component({
  selector: 'app-session-result',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    RouterModule,
    SkeletonComponent,
    ErrorStateComponent,
    ErrorCitationListComponent,
  ],
  templateUrl: './session-result.component.html',
  styleUrl: './session-result.component.css',
})
export class SessionResultComponent implements OnInit, OnDestroy {
  private route = inject(ActivatedRoute);
  private practiceApi = inject(PracticeApi);
  private aiRagService = inject(AiRagService);
  private toast = inject(ToastService);
  private ngZone = inject(NgZone);

  sessionId = '';
  session: PracticeSession | null = null;
  question: Question | null = null;
  evaluation: Evaluation | null = null;

  loading = true;
  error: string | null = null;
  isSpeaking = false;
  isLoadingTts = false;
  selectedTtsVoice = 'vi-VN-HoaiMyNeural';
  ttsVoices: TtsVoiceOption[] = [
    {
      id: 'vi-VN-HoaiMyNeural',
      label: 'Hoài My (Nữ · Tiếng Việt)',
      gender: 'Female',
      locale: 'vi-VN',
    },
    {
      id: 'vi-VN-NamMinhNeural',
      label: 'Nam Minh (Nam · Tiếng Việt)',
      gender: 'Male',
      locale: 'vi-VN',
    },
  ];
  audioPlaybackUrl: string | null = null;
  private ownedAudioObjectUrl: string | null = null;
  private ttsAudioElement: HTMLAudioElement | null = null;
  private ttsSubscription: Subscription | null = null;
  private readonly ttsObjectUrlCache = new Map<string, string>();

  get hasInstructorReview(): boolean {
    return Boolean(this.session?.reviewedByInstructor);
  }

  get effectiveScore(): number {
    if (
      this.session?.reviewedByInstructor &&
      this.session.instructorScore !== null &&
      this.session.instructorScore !== undefined
    ) {
      return this.session.instructorScore;
    }
    return this.evaluation?.totalScore ?? 0;
  }

  get courseQuestionsLink(): string[] {
    const cid = this.question?.courseId || this.session?.courseId;
    return cid ? ['/student/courses', cid, 'questions'] : ['/student/courses'];
  }

  get courseLabel(): string {
    return this.session?.courseCode || this.session?.courseName || this.session?.courseId || 'Học phần';
  }

  ngOnInit(): void {
    this.sessionId = this.route.snapshot.paramMap.get('sessionId') || '';
    this.loadResult();
    this.loadTtsVoices();
  }

  ngOnDestroy(): void {
    this.stopSpeaking();
    this.revokeTtsCache();
    this.revokeAudioUrl();
  }

  private loadTtsVoices(): void {
    this.aiRagService.getTtsVoices().subscribe({
      next: (res) => {
        if (res.voices && res.voices.length > 0) {
          this.ttsVoices = res.voices;
          if (res.defaultVoice && res.voices.some((v) => v.id === res.defaultVoice)) {
            this.selectedTtsVoice = res.defaultVoice;
          }
        }
      },
      error: () => {
        // Giữ danh sách giọng mặc định nếu AI Service chưa sẵn sàng
      },
    });
  }

  private revokeTtsCache(): void {
    for (const url of this.ttsObjectUrlCache.values()) {
      URL.revokeObjectURL(url);
    }
    this.ttsObjectUrlCache.clear();
  }

  private revokeAudioUrl(): void {
    if (this.ownedAudioObjectUrl) {
      URL.revokeObjectURL(this.ownedAudioObjectUrl);
      this.ownedAudioObjectUrl = null;
    }
    this.audioPlaybackUrl = null;
  }

  private loadAudioIfAvailable(audioUrl?: string): void {
    this.revokeAudioUrl();
    if (!audioUrl) return;
    if (audioUrl.startsWith('blob:') || audioUrl.startsWith('http://') || audioUrl.startsWith('https://')) {
      this.audioPlaybackUrl = audioUrl;
      return;
    }
    this.practiceApi.fetchProtectedAudioBlob(audioUrl).subscribe({
      next: (blob) => {
        if (blob && blob.size > 0) {
          this.ownedAudioObjectUrl = URL.createObjectURL(blob);
          this.audioPlaybackUrl = this.ownedAudioObjectUrl;
        }
      },
      error: () => {
        this.audioPlaybackUrl = null;
      },
    });
  }

  loadResult(): void {
    this.loading = true;
    this.error = null;
    this.practiceApi.getPracticeSession(this.sessionId).subscribe({
      next: (s) => {
        this.session = s;
        this.loadAudioIfAvailable(s.audioUrl);
        if (s.questionId) {
          this.practiceApi.getQuestion(s.questionId).subscribe({
            next: (q) => {
              this.question = {
                ...q,
                content: cleanHtmlToPlainText(q.content),
                sampleAnswer: cleanHtmlToPlainText(q.sampleAnswer),
              };
            },
            error: () => {
              // Keep null if question not found
            },
          });
        }

        if (s.evaluation) {
          this.evaluation = s.evaluation;
          this.loading = false;
        } else {
          // Tự động gọi AI Service chấm điểm nếu phiên luyện tập chưa có kết quả chấm
          this.practiceApi.requestEvaluation(this.sessionId).subscribe({
            next: () => {
              this.practiceApi.getPracticeSession(this.sessionId).subscribe({
                next: (updatedSession) => {
                  this.session = updatedSession;
                  this.evaluation = updatedSession.evaluation || null;
                  this.loading = false;
                },
                error: () => {
                  this.loading = false;
                },
              });
            },
            error: () => {
              this.error =
                'Không thể kết nối AI Service (http://localhost:8000/ai/evaluations) để chấm điểm.';
              this.loading = false;
            },
          });
        }
      },
      error: () => {
        this.error = 'Không thể tải kết quả đánh giá của phiên luyện tập này.';
        this.loading = false;
      },
    });
  }

  getCriterionName(criterionId: string, index: number): string {
    const found = this.question?.rubric?.criteria?.find((c) => c.id === criterionId);
    return found ? found.name : `Tiêu chí ${index + 1} (${criterionId})`;
  }

  getScorePercent(c: CriterionEvaluation): number {
    if (!c.maxScore) return 0;
    return Math.min(100, Math.round((c.score / c.maxScore) * 100));
  }

  getGradeLabel(score: number, maxScore: number): string {
    const ratio = maxScore > 0 ? score / maxScore : 0;
    if (ratio >= 0.85) return 'Xuất sắc / Giỏi';
    if (ratio >= 0.7) return 'Khá';
    if (ratio >= 0.5) return 'Đạt yêu cầu';
    return 'Cần ôn tập thêm';
  }

  private buildTtsFeedbackText(): string {
    if (!this.evaluation) return '';
    const parts: string[] = [
      `Kết quả đánh giá của bạn là ${this.evaluation.totalScore} trên ${this.evaluation.maxScore} điểm.`,
    ];
    if (this.evaluation.summary) {
      parts.push(`Nhận xét từ giảng viên AI: ${this.evaluation.summary}`);
    }
    if (this.evaluation.improvements && this.evaluation.improvements.length > 0) {
      parts.push(`Gợi ý cải thiện: ${this.evaluation.improvements.join('. ')}`);
    }
    return parts.join(' ').replace(/\s+/g, ' ').trim();
  }

  onTtsVoiceChange(): void {
    if (this.isSpeaking || this.isLoadingTts) {
      this.stopSpeaking();
    }
  }

  toggleTtsFeedback(): void {
    if (typeof window === 'undefined' || !this.evaluation) {
      return;
    }
    if (this.isSpeaking || this.isLoadingTts) {
      this.stopSpeaking();
      return;
    }

    const feedbackText = this.buildTtsFeedbackText();
    if (!feedbackText) return;

    const cacheKey = `${this.selectedTtsVoice}::${feedbackText}`;
    const cachedUrl = this.ttsObjectUrlCache.get(cacheKey);
    if (cachedUrl) {
      this.playTtsAudioUrl(cachedUrl, feedbackText);
      return;
    }

    this.isLoadingTts = true;
    this.ttsSubscription = this.aiRagService
      .synthesizeSpeech({
        text: feedbackText,
        voice: this.selectedTtsVoice,
      })
      .subscribe({
        next: (blob) => {
          this.ttsSubscription = null;
          this.isLoadingTts = false;
          if (!blob || blob.size === 0) {
            this.speakWithBrowserFallback(feedbackText);
            return;
          }
          const objectUrl = URL.createObjectURL(blob);
          this.ttsObjectUrlCache.set(cacheKey, objectUrl);
          this.playTtsAudioUrl(objectUrl, feedbackText);
        },
        error: (err) => {
          this.ttsSubscription = null;
          this.isLoadingTts = false;
          const status = extractAiHttpStatus(err);
          if (status === 401 || status === 403 || status === 429 || status === 503) {
            this.toast.error(
              formatAiHttpError(err, 'Không thể tổng hợp giọng nói từ máy chủ AI.'),
            );
            return;
          }
          this.speakWithBrowserFallback(feedbackText);
        },
      });
  }

  private playTtsAudioUrl(audioUrl: string, fallbackText: string): void {
    this.stopAudioElement();
    const audio = new Audio(audioUrl);
    this.ttsAudioElement = audio;
    this.isSpeaking = true;

    audio.onended = () => {
      this.ngZone.run(() => {
        if (this.ttsAudioElement === audio) {
          this.ttsAudioElement = null;
        }
        this.isSpeaking = false;
      });
    };

    audio.onerror = () => {
      this.ngZone.run(() => {
        if (this.ttsAudioElement === audio) {
          this.ttsAudioElement = null;
        }
        this.isSpeaking = false;
        this.speakWithBrowserFallback(fallbackText);
      });
    };

    audio.play().catch(() => {
      this.ngZone.run(() => {
        this.ttsAudioElement = null;
        this.isSpeaking = false;
        this.speakWithBrowserFallback(fallbackText);
      });
    });
  }

  private speakWithBrowserFallback(text: string): void {
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) {
      this.isSpeaking = false;
      return;
    }

    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = 'vi-VN';
    utterance.rate = 1.0;

    const voices = window.speechSynthesis.getVoices();
    const preferredVoice =
      voices.find(
        (v) => v.lang.toLowerCase().startsWith('vi') && /natural|hoaimy|namminh|google/i.test(v.name),
      ) || voices.find((v) => v.lang.toLowerCase().startsWith('vi'));
    if (preferredVoice) {
      utterance.voice = preferredVoice;
    }

    utterance.onend = () => {
      this.ngZone.run(() => {
        this.isSpeaking = false;
      });
    };
    utterance.onerror = () => {
      this.ngZone.run(() => {
        this.isSpeaking = false;
      });
    };

    this.isSpeaking = true;
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(utterance);
  }

  private stopAudioElement(): void {
    if (this.ttsAudioElement) {
      this.ttsAudioElement.pause();
      this.ttsAudioElement.currentTime = 0;
      this.ttsAudioElement.onended = null;
      this.ttsAudioElement.onerror = null;
      this.ttsAudioElement = null;
    }
  }

  stopSpeaking(): void {
    if (this.ttsSubscription) {
      this.ttsSubscription.unsubscribe();
      this.ttsSubscription = null;
    }
    this.isLoadingTts = false;
    this.stopAudioElement();
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    this.isSpeaking = false;
  }
}
