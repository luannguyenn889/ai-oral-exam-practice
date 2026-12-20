import { CommonModule } from '@angular/common';
import { Component, ElementRef, HostListener, inject, OnDestroy, OnInit, ViewChild } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, forkJoin, of } from 'rxjs';
import { AuthService } from '../../../core/auth/auth.service';
import { ToastService } from '../../../core/services/toast.service';
import { PracticeApi } from '../../../data-access/api/practice.api';
import { EmptyStateComponent } from '../../../shared/components/empty-state/empty-state.component';
import { ErrorStateComponent } from '../../../shared/components/error-state/error-state.component';
import { SkeletonComponent } from '../../../shared/components/skeleton/skeleton.component';
import {
  Course,
  InstructorPracticeRecord,
  MaeStatistics,
  Question,
  RubricCriterion,
} from '../../../shared/models';
import { MaeChartsComponent } from './mae-charts/mae-charts.component';

export type ReviewQueueTab = 'flagged' | 'unreviewed' | 'reviewed' | 'all';

@Component({
  selector: 'app-cross-grading-mae',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    SkeletonComponent,
    EmptyStateComponent,
    ErrorStateComponent,
    MaeChartsComponent,
  ],
  templateUrl: './cross-grading-mae.component.html',
  styleUrl: './cross-grading-mae.component.css',
})
export class CrossGradingMaeComponent implements OnInit, OnDestroy {
  private practiceApi = inject(PracticeApi);
  private authService = inject(AuthService);
  private toast = inject(ToastService);

  courses: Course[] = [];
  records: InstructorPracticeRecord[] = [];
  maeStats: MaeStatistics | null = null;

  loading = true;
  error: string | null = null;
  selectedCourseId = '';
  activeTab: ReviewQueueTab = 'unreviewed';
  searchText = '';

  // Chế độ chấm mù (ẩn điểm AI trước khi giảng viên chấm xong)
  blindReviewMode = true;

  // Bài đang chọn ở panel bên phải
  selectedRecord: InstructorPracticeRecord | null = null;
  instructorScoreInput: number | null = null;
  instructorNotesInput = '';
  saving = false;

  // Audio playback
  @ViewChild('audioPlayer') audioPlayerRef?: ElementRef<HTMLAudioElement>;
  audioObjectUrl: string | null = null;
  audioLoading = false;
  audioPlaybackRate = 1;
  readonly playbackRates = [1, 1.25, 1.5];

  // Đề bài, đáp án mẫu & rubric đối chiếu
  selectedQuestion: Question | null = null;
  questionLoading = false;
  showReferencePanel = false;
  showTranscript = true;
  showAiDetails = false;
  showRagReferences = false;
  private questionCache = new Map<string, Question>();
  private attemptBadgeMap = new Map<string, string>();

  // Chấm điểm theo từng tiêu chí Rubric (tùy chọn, tự cộng tổng)
  showRubricScoring = false;
  criterionScores: Record<string, number | null> = {};

  // Gắn nhanh nguyên nhân sai lệch phục vụ thực nghiệm / NCKH
  readonly quickNoteTags: string[] = [
    'STT nghe nhầm thuật ngữ',
    'AI chấm quá chặt',
    'AI chấm quá lỏng',
    'RAG truy xuất chưa trúng',
    'SV trả lời đúng ý nhưng khác từ ngữ',
    'Điểm AI khớp tốt',
  ];

  get isAdmin(): boolean {
    return this.authService.getRole() === 'admin';
  }

  /** Các lượt trả lời của cùng sinh viên cho cùng câu hỏi (sắp xếp cũ -> mới). */
  get relatedAttempts(): InstructorPracticeRecord[] {
    const sel = this.selectedRecord;
    if (!sel) return [];
    return this.records
      .filter((r) => {
        if (r.studentId !== sel.studentId) return false;
        if (sel.questionId && r.questionId) {
          return r.questionId === sel.questionId;
        }
        return r.questionTitle === sel.questionTitle;
      })
      .sort((a, b) => new Date(a.createdAt).getTime() - new Date(b.createdAt).getTime());
  }

  get selectedAttemptIndex(): number {
    if (!this.selectedRecord) return -1;
    return this.relatedAttempts.findIndex((r) => r.id === this.selectedRecord?.id);
  }

  get transcriptWordCount(): number {
    const text = (this.selectedRecord?.transcript || '').trim();
    if (!text) return 0;
    return text.split(/\s+/).filter(Boolean).length;
  }

  get activeRubricCriteria(): RubricCriterion[] {
    return this.selectedQuestion?.rubric?.criteria || [];
  }

  getAttemptBadgeLabel(record: InstructorPracticeRecord): string | null {
    return this.attemptBadgeMap.get(record.id) || null;
  }

  get reviewProgressPercent(): number {
    const total = this.maeStats?.totalRecords ?? this.records.length;
    if (!total) return 0;
    const reviewed = this.maeStats?.reviewedCount ?? this.reviewedCount;
    return Math.min(100, Math.round((reviewed / total) * 100));
  }

  get selectedQueueIndex(): number {
    if (!this.selectedRecord) return -1;
    return this.filteredQueue.findIndex((r) => r.id === this.selectedRecord?.id);
  }

  get canSelectPrev(): boolean {
    return this.selectedQueueIndex > 0;
  }

  get canSelectNext(): boolean {
    const idx = this.selectedQueueIndex;
    return idx >= 0 && idx < this.filteredQueue.length - 1;
  }

  selectAdjacent(delta: -1 | 1): void {
    const idx = this.selectedQueueIndex;
    const target = this.filteredQueue[idx + delta];
    if (target) {
      this.selectRecord(target);
    }
  }

  adjustScore(delta: number): void {
    const maxScore = this.selectedRecord?.maxScore || 10;
    const base =
      this.instructorScoreInput === null || Number.isNaN(Number(this.instructorScoreInput))
        ? 0
        : Number(this.instructorScoreInput);
    const next = Math.min(maxScore, Math.max(0, Math.round((base + delta) * 100) / 100));
    this.instructorScoreInput = next;
  }

  @HostListener('window:keydown', ['$event'])
  onKeydown(event: KeyboardEvent): void {
    if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') {
      if (this.selectedRecord && !this.saving && this.instructorScoreInput !== null) {
        event.preventDefault();
        this.saveReview(true);
      }
    }
  }

  getCriterionLabel(criterionId: string, index: number): string {
    const match = this.activeRubricCriteria.find((c) => c.id === criterionId);
    if (match?.name) {
      return `Tiêu chí ${index + 1}: ${match.name}`;
    }
    return `Tiêu chí ${index + 1}`;
  }

  setAudioPlaybackRate(rate: number): void {
    this.audioPlaybackRate = rate;
    if (this.audioPlayerRef?.nativeElement) {
      this.audioPlayerRef.nativeElement.playbackRate = rate;
    }
  }

  onAudioLoadedMetadata(): void {
    if (this.audioPlayerRef?.nativeElement) {
      this.audioPlayerRef.nativeElement.playbackRate = this.audioPlaybackRate;
    }
  }

  onCriterionScoreChange(): void {
    const values = Object.values(this.criterionScores).filter(
      (v): v is number => v !== null && v !== undefined && !Number.isNaN(Number(v)),
    );
    if (values.length === 0) return;
    const maxScore = this.selectedRecord?.maxScore || 10;
    const sum = values.reduce((acc, v) => acc + Math.max(0, Number(v)), 0);
    this.instructorScoreInput = Math.min(maxScore, Math.round(sum * 100) / 100);
  }

  toggleQuickNoteTag(tag: string): void {
    const current = (this.instructorNotesInput || '').trim();
    if (!current) {
      this.instructorNotesInput = tag;
      return;
    }
    const parts = current
      .split(';')
      .map((p) => p.trim())
      .filter(Boolean);
    const existsIdx = parts.findIndex((p) => p.toLowerCase() === tag.toLowerCase());
    if (existsIdx >= 0) {
      parts.splice(existsIdx, 1);
    } else {
      parts.push(tag);
    }
    this.instructorNotesInput = parts.join('; ');
  }

  isQuickNoteTagActive(tag: string): boolean {
    return (this.instructorNotesInput || '').toLowerCase().includes(tag.toLowerCase());
  }

  get filteredQueue(): InstructorPracticeRecord[] {
    const q = this.searchText.trim().toLowerCase();
    return this.records.filter((r) => {
      if (this.activeTab === 'flagged' && !r.needsHumanReview) return false;
      if (this.activeTab === 'unreviewed' && r.reviewedByInstructor) return false;
      if (this.activeTab === 'reviewed' && !r.reviewedByInstructor) return false;
      if (q) {
        const hay = `${r.studentName} ${r.studentCode || ''} ${r.questionTitle} ${r.courseCode || ''}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }

  get flaggedCount(): number {
    return this.records.filter((r) => r.needsHumanReview).length;
  }

  get unreviewedCount(): number {
    return this.records.filter((r) => !r.reviewedByInstructor).length;
  }

  get reviewedCount(): number {
    return this.records.filter((r) => r.reviewedByInstructor).length;
  }

  get isSelectedAiHidden(): boolean {
    return Boolean(
      this.blindReviewMode && this.selectedRecord && !this.selectedRecord.reviewedByInstructor,
    );
  }

  ngOnInit(): void {
    this.loadAll();
  }

  ngOnDestroy(): void {
    this.revokeAudioUrl();
  }

  loadAll(): void {
    this.loading = true;
    this.error = null;
    const courseFilter = this.selectedCourseId || undefined;

    forkJoin({
      courses: this.practiceApi.getCourses(!this.isAdmin).pipe(catchError(() => of([]))),
      records: this.practiceApi.getInstructorPracticeRecords(courseFilter, false),
      maeStats: this.practiceApi.getInstructorMaeStats(courseFilter),
    }).subscribe({
      next: ({ courses, records, maeStats }) => {
        this.courses = courses || [];
        this.records = records || [];
        this.rebuildAttemptIndex();
        this.maeStats = maeStats;
        this.loading = false;

        // Tự động chọn tab có dữ liệu nếu tab hiện tại đang trống
        if (this.activeTab === 'unreviewed' && this.unreviewedCount === 0 && this.reviewedCount > 0) {
          this.activeTab = 'reviewed';
        }
        this.syncSelectionAfterLoad();
      },
      error: (err) => {
        this.error = err?.error?.message || err?.message || 'Không thể tải dữ liệu chấm đối chiếu & MAE.';
        this.loading = false;
      },
    });
  }

  onCourseFilterChange(): void {
    this.selectedRecord = null;
    this.loadAll();
  }

  setTab(tab: ReviewQueueTab): void {
    this.activeTab = tab;
    const queue = this.filteredQueue;
    if (queue.length > 0 && (!this.selectedRecord || !queue.some((r) => r.id === this.selectedRecord?.id))) {
      this.selectRecord(queue[0]);
    }
  }

  selectRecordById(recordId: string): void {
    const found = this.records.find((r) => r.id === recordId);
    if (!found) return;
    if (found.reviewedByInstructor) {
      this.activeTab = 'reviewed';
    }
    this.selectRecord(found);
  }

  selectRecord(record: InstructorPracticeRecord): void {
    if (this.selectedRecord?.id !== record.id) {
      this.showAiDetails = false;
    }
    this.selectedRecord = record;
    this.instructorScoreInput =
      record.reviewedByInstructor && typeof record.instructorScore === 'number'
        ? record.instructorScore
        : null;
    this.instructorNotesInput = record.instructorNotes || '';
    this.criterionScores = {};
    this.showRagReferences = false;
    this.loadAudioForRecord(record);
    this.loadQuestionForRecord(record);
  }

  saveReview(moveNext: boolean): void {
    if (!this.selectedRecord || this.saving) return;
    const maxScore = this.selectedRecord.maxScore || 10;
    const score = Number(this.instructorScoreInput);
    if (this.instructorScoreInput === null || Number.isNaN(score) || score < 0 || score > maxScore) {
      this.toast.error(`Vui lòng nhập điểm đối chiếu hợp lệ từ 0 đến ${maxScore}.`);
      return;
    }

    this.saving = true;
    const currentId = this.selectedRecord.id;
    const queueBefore = this.filteredQueue;
    const currentIdx = queueBefore.findIndex((r) => r.id === currentId);

    this.practiceApi
      .reviewPracticeRecord(currentId, score, this.instructorNotesInput.trim())
      .subscribe({
        next: (updated) => {
          this.saving = false;
          this.records = this.records.map((r) => (r.id === updated.id ? updated : r));
          this.rebuildAttemptIndex();
          this.selectedRecord = updated;
          this.toast.success('Đã lưu điểm đối chiếu & cập nhật thống kê MAE.');
          this.refreshMaeStatsOnly();

          if (moveNext) {
            const nextQueue = this.filteredQueue;
            const nextItem =
              nextQueue[currentIdx] || nextQueue.find((r) => r.id !== updated.id) || null;
            if (nextItem) {
              this.selectRecord(nextItem);
            }
          }
        },
        error: (err) => {
          this.saving = false;
          this.toast.error(err?.error?.message || err?.message || 'Lưu điểm đối chiếu thất bại.');
        },
      });
  }

  exportCsv(): void {
    const pairs = this.maeStats?.pairs || [];
    if (pairs.length === 0) {
      this.toast.info('Chưa có bài đã chấm đối chiếu để xuất CSV.');
      return;
    }
    const header = [
      'RecordID',
      'SinhVien',
      'MaHocPhan',
      'CauHoi',
      'DiemAI',
      'DiemGiangVien',
      'DoLech_AI_tru_GV',
      'DoLechTuyetDoi',
      'ThoiGianDuyet',
    ];
    const escapeCell = (v: unknown) => `"${String(v ?? '').replace(/"/g, '""')}"`;
    const rows = pairs.map((p) =>
      [
        p.recordId,
        p.studentName,
        p.courseCode,
        p.questionTitle,
        p.aiScore,
        p.instructorScore,
        p.diff,
        p.absDiff,
        p.reviewedAt || '',
      ]
        .map(escapeCell)
        .join(','),
    );
    const csvContent = '\uFEFF' + [header.join(','), ...rows].join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `mae_cross_grading_${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  getMaeSeverityClass(mae: number | null | undefined): string {
    if (mae === null || mae === undefined) return 'kpi--neutral';
    if (mae <= 0.8) return 'kpi--good';
    if (mae <= 1.5) return 'kpi--warn';
    return 'kpi--bad';
  }

  getMaeSeverityLabel(mae: number | null | undefined): string {
    if (mae === null || mae === undefined) return 'Chưa có mẫu';
    if (mae <= 0.8) return 'Độ chính xác cao';
    if (mae <= 1.5) return 'Chấp nhận được';
    return 'Cần hiệu chỉnh Rubric/RAG';
  }

  getBiasLabel(bias: number | null | undefined): string {
    if (bias === null || bias === undefined) return '—';
    if (Math.abs(bias) < 0.1) return 'Cân bằng';
    return bias > 0 ? `AI chấm lỏng (+${bias.toFixed(2)})` : `AI chấm gắt (${bias.toFixed(2)})`;
  }

  formatSignedScore(value: number | null | undefined): string {
    if (value === null || value === undefined) return '—';
    const prefix = value > 0 ? '+' : '';
    return `${prefix}${value.toFixed(2)} đ`;
  }

  getAbsDiff(record: InstructorPracticeRecord): number | null {
    if (!record.reviewedByInstructor || record.instructorScore === null || record.instructorScore === undefined) {
      return null;
    }
    return Math.round(Math.abs((record.totalScore ?? 0) - record.instructorScore) * 100) / 100;
  }

  private rebuildAttemptIndex(): void {
    const groups = new Map<string, InstructorPracticeRecord[]>();
    for (const r of this.records) {
      const qKey = r.questionId || r.questionTitle;
      const key = `${r.studentId}|||${qKey}`;
      const list = groups.get(key) || [];
      list.push(r);
      groups.set(key, list);
    }
    const nextMap = new Map<string, string>();
    for (const group of groups.values()) {
      if (group.length <= 1) continue;
      group.sort((a, b) => Date.parse(a.createdAt || '') - Date.parse(b.createdAt || ''));
      group.forEach((item, idx) => {
        nextMap.set(item.id, `Lần ${idx + 1}/${group.length}`);
      });
    }
    this.attemptBadgeMap = nextMap;
  }

  private refreshMaeStatsOnly(): void {
    const courseFilter = this.selectedCourseId || undefined;
    this.practiceApi.getInstructorMaeStats(courseFilter).subscribe({
      next: (stats) => {
        this.maeStats = stats;
      },
    });
  }

  private syncSelectionAfterLoad(): void {
    if (this.selectedRecord) {
      const match = this.records.find((r) => r.id === this.selectedRecord?.id);
      if (match) {
        this.selectRecord(match);
        return;
      }
    }
    const queue = this.filteredQueue;
    if (queue.length > 0) {
      this.selectRecord(queue[0]);
    } else {
      this.selectedRecord = null;
      this.revokeAudioUrl();
    }
  }

  private loadQuestionForRecord(record: InstructorPracticeRecord): void {
    const qId = record.questionId;
    if (!qId) {
      this.selectedQuestion = null;
      this.questionLoading = false;
      return;
    }
    const cached = this.questionCache.get(qId);
    if (cached) {
      this.selectedQuestion = cached;
      this.questionLoading = false;
      return;
    }
    this.selectedQuestion = null;
    this.questionLoading = true;
    this.practiceApi.getQuestion(qId).subscribe({
      next: (q) => {
        this.questionCache.set(qId, q);
        if (this.selectedRecord?.questionId === qId) {
          this.selectedQuestion = q;
        }
        this.questionLoading = false;
      },
      error: () => {
        if (this.selectedRecord?.questionId === qId) {
          this.selectedQuestion = null;
        }
        this.questionLoading = false;
      },
    });
  }

  private loadAudioForRecord(record: InstructorPracticeRecord): void {
    this.revokeAudioUrl();
    if (!record.audioUrl) return;
    if (
      record.audioUrl.startsWith('blob:') ||
      record.audioUrl.startsWith('data:') ||
      record.audioUrl.startsWith('http://') ||
      record.audioUrl.startsWith('https://')
    ) {
      this.audioObjectUrl = record.audioUrl;
      return;
    }
    this.audioLoading = true;
    this.practiceApi.fetchProtectedAudioBlob(record.audioUrl).subscribe({
      next: (blob) => {
        this.audioObjectUrl = URL.createObjectURL(blob);
        this.audioLoading = false;
      },
      error: () => {
        this.audioLoading = false;
      },
    });
  }

  private revokeAudioUrl(): void {
    if (this.audioObjectUrl && this.audioObjectUrl.startsWith('blob:')) {
      URL.revokeObjectURL(this.audioObjectUrl);
    }
    this.audioObjectUrl = null;
  }
}
