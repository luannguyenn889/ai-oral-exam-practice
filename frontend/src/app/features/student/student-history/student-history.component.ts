import { Component, ElementRef, inject, OnInit, ViewChild } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterModule } from '@angular/router';
import { catchError, forkJoin, of } from 'rxjs';
import type { ECElementEvent } from 'echarts/core';
import { PracticeApi } from '../../../data-access/api/practice.api';
import { Course, PracticeSession, Question } from '../../../shared/models';
import { SkeletonComponent } from '../../../shared/components/skeleton/skeleton.component';
import { EmptyStateComponent } from '../../../shared/components/empty-state/empty-state.component';
import { ErrorStateComponent } from '../../../shared/components/error-state/error-state.component';
import { PaginationComponent } from '../../../shared/components/pagination/pagination.component';
import {
  EchartsBoxComponent,
  EChartsOption,
} from '../../../shared/components/echarts-box/echarts-box.component';
import {
  AnalyticsRecordInput,
  buildStudentCriterionProgressOption,
  buildStudentCriterionRadarOption,
  buildTopicCriterionHeatmapData,
  buildTopicCriterionHeatmapOption,
  TopicCriterionHeatmapData,
} from '../../../shared/utils/analytics-charts.util';

type StudentHistoryFilter = 'all' | 'low_score' | 'reviewed' | 'ai_only';
type StudentChartTab = 'progress' | 'heatmap' | 'radar';
type StudentHistorySort = 'newest' | 'lowest' | 'highest';
type ScoreTone = 'danger' | 'warning' | 'info' | 'success' | 'neutral';

export interface WeakestTopicSummary {
  topic: string;
  avgScore: number;
  attempts: number;
  sampleQuestionId?: string;
  courseId?: string;
}

@Component({
  selector: 'app-student-history',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    RouterModule,
    SkeletonComponent,
    EmptyStateComponent,
    ErrorStateComponent,
    PaginationComponent,
    EchartsBoxComponent,
  ],
  templateUrl: './student-history.component.html',
  styleUrl: './student-history.component.css',
})
export class StudentHistoryComponent implements OnInit {
  private practiceApi = inject(PracticeApi);

  @ViewChild('historyTop') historyTopRef?: ElementRef<HTMLElement>;

  loading = true;
  error: string | null = null;
  courses: Course[] = [];
  sessions: PracticeSession[] = [];
  questionMap = new Map<string, Question>();

  // Biểu đồ tiến bộ & heatmap (tabbed + ẩn/hiện)
  showAnalyticsPanel = true;
  activeChartTab: StudentChartTab = 'progress';
  progressChartOption: EChartsOption | null = null;
  radarChartOption: EChartsOption | null = null;
  heatmapData: TopicCriterionHeatmapData = { topics: [], criteria: [], cells: [] };
  heatmapChartOption: EChartsOption | null = null;
  weakestTopic: WeakestTopicSummary | null = null;
  scoreTrendDelta: number | null = null;

  // Bộ lọc, sắp xếp & phân trang
  searchQuery = '';
  selectedCourseFilter = '';
  selectedTopicFilter = '';
  statusFilter: StudentHistoryFilter = 'all';
  sortBy: StudentHistorySort = 'newest';
  currentPage = 1;
  pageSize = 8;

  get filteredSessions(): PracticeSession[] {
    const q = this.searchQuery.trim().toLowerCase();
    const targetTopicKey = this.normalizeTopicKey(this.selectedTopicFilter);

    const list = this.sessions.filter((s) => {
      if (this.selectedCourseFilter) {
        const matchCourse =
          s.courseId === this.selectedCourseFilter ||
          (s.courseCode && s.courseCode.toUpperCase() === this.selectedCourseFilter.toUpperCase());
        if (!matchCourse) return false;
      }
      if (targetTopicKey && this.normalizeTopicKey(this.getTopicForSession(s)) !== targetTopicKey) {
        return false;
      }
      if (this.statusFilter === 'low_score') {
        const score = this.getEffectiveScore(s);
        if (score === null || score >= 5.0) return false;
      } else if (this.statusFilter === 'reviewed' && !s.reviewedByInstructor) {
        return false;
      } else if (this.statusFilter === 'ai_only' && s.reviewedByInstructor) {
        return false;
      }
      if (!q) return true;
      const hay = `${s.questionTitle || ''} ${s.transcript || ''} ${s.courseCode || ''} ${s.courseName || ''} ${s.instructorNotes || ''} ${this.getTopicForSession(s)}`.toLowerCase();
      return hay.includes(q);
    });

    if (this.sortBy === 'newest') {
      return [...list].sort(
        (a, b) => Date.parse(b.createdAt || '') - Date.parse(a.createdAt || ''),
      );
    }
    const dir = this.sortBy === 'lowest' ? 1 : -1;
    return [...list].sort((a, b) => {
      const sa = this.getEffectiveScore(a);
      const sb = this.getEffectiveScore(b);
      if (sa === null && sb === null) return 0;
      if (sa === null) return 1;
      if (sb === null) return -1;
      return (sa - sb) * dir;
    });
  }

  get totalPages(): number {
    return Math.max(1, Math.ceil(this.filteredSessions.length / this.pageSize));
  }

  get safeCurrentPage(): number {
    return Math.min(Math.max(1, this.currentPage), this.totalPages);
  }

  get paginatedSessions(): PracticeSession[] {
    const start = (this.safeCurrentPage - 1) * this.pageSize;
    return this.filteredSessions.slice(start, start + this.pageSize);
  }

  get hasActiveFilter(): boolean {
    return Boolean(
      this.searchQuery.trim() ||
        this.selectedCourseFilter ||
        this.selectedTopicFilter ||
        this.statusFilter !== 'all',
    );
  }

  get heatmapHeight(): string {
    const rows = Math.max(3, this.heatmapData.topics.length);
    return `${Math.min(420, Math.max(230, rows * 44 + 96))}px`;
  }

  get reviewedCount(): number {
    return this.sessions.filter((s) => s.reviewedByInstructor).length;
  }

  get lowScoreCount(): number {
    return this.sessions.filter((s) => {
      const score = this.getEffectiveScore(s);
      return score !== null && score < 5.0;
    }).length;
  }

  get averageScoreDisplay(): string {
    const scores = this.sessions
      .map((s) => this.getEffectiveScore(s))
      .filter((v): v is number => v !== null);
    if (scores.length === 0) return '—';
    const avg = scores.reduce((a, b) => a + b, 0) / scores.length;
    return avg.toFixed(1);
  }

  get scoreTrendLabel(): string {
    if (this.scoreTrendDelta === null) return '';
    const abs = Math.abs(this.scoreTrendDelta).toFixed(1);
    if (this.scoreTrendDelta > 0) return `+${abs}đ gần đây`;
    if (this.scoreTrendDelta < 0) return `-${abs}đ gần đây`;
    return 'Ổn định';
  }

  get newPracticeLink(): string[] {
    if (this.selectedCourseFilter) {
      const matched = this.courses.find(
        (c) => c.id === this.selectedCourseFilter || c.code === this.selectedCourseFilter,
      );
      if (matched) {
        return ['/student/courses', matched.id, 'questions'];
      }
    }
    return ['/student/courses'];
  }

  get weakestTopicPracticeLink(): string[] {
    if (this.weakestTopic?.sampleQuestionId) {
      return ['/student/practice', this.weakestTopic.sampleQuestionId];
    }
    if (this.weakestTopic?.courseId) {
      return ['/student/courses', this.weakestTopic.courseId, 'questions'];
    }
    return this.newPracticeLink;
  }

  ngOnInit(): void {
    this.loadData();
  }

  loadData(): void {
    this.loading = true;
    this.error = null;
    forkJoin({
      courses: this.practiceApi.getCourses().pipe(catchError(() => of([]))),
      questions: this.practiceApi.getQuestions().pipe(catchError(() => of([]))),
      sessions: this.practiceApi.getPracticeHistory(),
    }).subscribe({
      next: ({ courses, questions, sessions }) => {
        this.courses = courses || [];
        this.questionMap = new Map((questions || []).map((q) => [String(q.id), q]));
        this.sessions = sessions || [];
        this.recomputeAnalytics();
        this.loading = false;
      },
      error: (err) => {
        this.error = err?.message || 'Không thể tải lịch sử luyện tập của bạn.';
        this.loading = false;
      },
    });
  }

  getEffectiveScore(session: PracticeSession): number | null {
    if (
      session.reviewedByInstructor &&
      session.instructorScore !== null &&
      session.instructorScore !== undefined
    ) {
      return Number(session.instructorScore);
    }
    if (session.evaluation?.totalScore !== null && session.evaluation?.totalScore !== undefined) {
      return Number(session.evaluation.totalScore);
    }
    return null;
  }

  getMaxScore(session: PracticeSession): number {
    return session.evaluation?.maxScore || 10;
  }

  getScoreTone(session: PracticeSession): ScoreTone {
    const score = this.getEffectiveScore(session);
    if (score === null) return 'neutral';
    const ratio = score / Math.max(1, this.getMaxScore(session));
    if (ratio < 0.5) return 'danger';
    if (ratio < 0.7) return 'warning';
    if (ratio < 0.85) return 'info';
    return 'success';
  }

  getCourseLabel(session: PracticeSession): string {
    if (session.courseCode) return session.courseCode;
    const matched = this.courses.find((c) => c.id === session.courseId);
    if (matched) return matched.code;
    return session.courseName || 'Học phần';
  }

  getTopicBadgeLabel(session: PracticeSession): string {
    const q = session.questionId ? this.questionMap.get(String(session.questionId)) : undefined;
    return (q?.topic || '').trim();
  }

  setChartTab(tab: StudentChartTab): void {
    this.activeChartTab = tab;
    this.showAnalyticsPanel = true;
  }

  onFilterChange(): void {
    this.currentPage = 1;
    this.recomputeAnalytics();
  }

  setStatusFilter(filter: StudentHistoryFilter): void {
    this.statusFilter = filter;
    this.currentPage = 1;
    this.recomputeAnalytics();
  }

  toggleTopicFilter(topic: string): void {
    const same =
      this.normalizeTopicKey(this.selectedTopicFilter) === this.normalizeTopicKey(topic);
    this.selectedTopicFilter = same ? '' : topic;
    this.currentPage = 1;
    this.recomputeAnalytics();
  }

  onHeatmapClick(event: ECElementEvent): void {
    const val = event?.value;
    if (!Array.isArray(val) || val.length < 2) return;
    const topicIdx = Number(val[1]);
    const topic = this.heatmapData.topics[topicIdx];
    if (topic) {
      this.toggleTopicFilter(topic);
    }
  }

  resetFilters(): void {
    this.searchQuery = '';
    this.selectedCourseFilter = '';
    this.selectedTopicFilter = '';
    this.statusFilter = 'all';
    this.sortBy = 'newest';
    this.currentPage = 1;
    this.recomputeAnalytics();
  }

  onPageChange(page: number): void {
    this.currentPage = page;
    this.historyTopRef?.nativeElement.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  onPageSizeChange(size: number): void {
    this.pageSize = size;
    this.currentPage = 1;
  }

  private normalizeTopicKey(topic: string): string {
    return (topic || '')
      .trim()
      .replace(/^[\[\(]+/, '')
      .replace(/[\]\)]+$/, '')
      .replace(/\s+/g, ' ')
      .toLowerCase();
  }

  private getTopicForSession(session: PracticeSession): string {
    const q = session.questionId ? this.questionMap.get(String(session.questionId)) : undefined;
    const topic = (q?.topic || '').trim();
    return topic || session.courseCode || 'Chủ đề chung';
  }

  private getCriterionNameForSession(session: PracticeSession, criterionId: string): string {
    const q = session.questionId ? this.questionMap.get(String(session.questionId)) : undefined;
    const matched = q?.rubric?.criteria?.find((c) => c.id === criterionId);
    if (matched?.name?.trim()) {
      return matched.name.trim();
    }
    return criterionId || 'Tiêu chí';
  }

  private toAnalyticsRecords(list: PracticeSession[]): AnalyticsRecordInput[] {
    return list.map((s) => ({
      id: s.id,
      createdAt: s.createdAt,
      score: this.getEffectiveScore(s),
      maxScore: this.getMaxScore(s),
      topic: this.getTopicForSession(s),
      questionTitle: s.questionTitle,
      criteria: (s.evaluation?.criteria || []).map((c) => ({
        name: this.getCriterionNameForSession(s, c.criterionId),
        score: Number(c.score) || 0,
        maxScore: Number(c.maxScore) || 0,
      })),
    }));
  }

  private computeScoreTrendAndWeakestTopic(): void {
    const scoredChrono = [...this.sessions]
      .map((s) => ({ session: s, score: this.getEffectiveScore(s) }))
      .filter((x): x is { session: PracticeSession; score: number } => x.score !== null)
      .sort(
        (a, b) =>
          Date.parse(a.session.createdAt || '') - Date.parse(b.session.createdAt || ''),
      );

    if (scoredChrono.length >= 4) {
      const windowSize = Math.min(5, Math.floor(scoredChrono.length / 2));
      const recent = scoredChrono.slice(-windowSize);
      const prev = scoredChrono.slice(-windowSize * 2, -windowSize);
      const recentAvg = recent.reduce((acc, x) => acc + x.score, 0) / recent.length;
      const prevAvg = prev.reduce((acc, x) => acc + x.score, 0) / prev.length;
      this.scoreTrendDelta = Math.round((recentAvg - prevAvg) * 10) / 10;
    } else {
      this.scoreTrendDelta = null;
    }

    const topicMap = new Map<
      string,
      {
        topic: string;
        scores: number[];
        lowestScore: number;
        sampleQuestionId?: string;
        courseId?: string;
      }
    >();

    for (const { session, score } of scoredChrono) {
      const display = this.getTopicForSession(session);
      const key = this.normalizeTopicKey(display);
      const entry = topicMap.get(key) || {
        topic: display,
        scores: [],
        lowestScore: Infinity,
        sampleQuestionId: session.questionId,
        courseId: session.courseId,
      };
      // Prefer mixed-case over ALL CAPS
      const isAllCaps = (s: string) => s === s.toUpperCase() && s !== s.toLowerCase();
      if (isAllCaps(entry.topic) && !isAllCaps(display)) {
        entry.topic = display;
      }
      entry.scores.push(score);
      if (score <= entry.lowestScore) {
        entry.lowestScore = score;
        entry.sampleQuestionId = session.questionId;
        entry.courseId = session.courseId;
      }
      topicMap.set(key, entry);
    }

    const sortedTopics = Array.from(topicMap.values())
      .map((t) => ({
        topic: t.topic,
        avgScore: Math.round((t.scores.reduce((a, b) => a + b, 0) / t.scores.length) * 10) / 10,
        attempts: t.scores.length,
        sampleQuestionId: t.sampleQuestionId,
        courseId: t.courseId,
      }))
      .sort((a, b) => a.avgScore - b.avgScore);

    this.weakestTopic = sortedTopics.length > 0 ? sortedTopics[0] : null;
  }

  private recomputeAnalytics(): void {
    this.computeScoreTrendAndWeakestTopic();

    const inputs = this.toAnalyticsRecords(this.filteredSessions);
    this.progressChartOption = buildStudentCriterionProgressOption(inputs);
    this.radarChartOption = buildStudentCriterionRadarOption(inputs);

    // Giữ heatmap theo học phần (không khóa theo selectedTopicFilter) để SV nhấp đổi chủ đề trực tiếp
    const heatmapBase = this.sessions.filter((s) => {
      if (this.selectedCourseFilter) {
        const matchCourse =
          s.courseId === this.selectedCourseFilter ||
          (s.courseCode && s.courseCode.toUpperCase() === this.selectedCourseFilter.toUpperCase());
        if (!matchCourse) return false;
      }
      return true;
    });
    this.heatmapData = buildTopicCriterionHeatmapData(this.toAnalyticsRecords(heatmapBase), 8, 6);
    this.heatmapChartOption =
      this.heatmapData.cells.length > 0
        ? buildTopicCriterionHeatmapOption(this.heatmapData)
        : null;

    // Fallback tab nếu tab đang chọn không có dữ liệu
    if (this.activeChartTab === 'radar' && !this.radarChartOption) {
      this.activeChartTab = 'progress';
    } else if (this.activeChartTab === 'heatmap' && !this.heatmapChartOption) {
      this.activeChartTab = 'progress';
    }
  }
}
