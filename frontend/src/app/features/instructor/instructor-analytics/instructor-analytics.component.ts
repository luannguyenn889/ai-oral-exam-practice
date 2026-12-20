import { Component, inject, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterModule } from '@angular/router';
import { catchError, forkJoin, of } from 'rxjs';
import { PracticeApi } from '../../../data-access/api/practice.api';
import { AuthService } from '../../../core/auth/auth.service';
import { Course, InstructorPracticeRecord, Question } from '../../../shared/models';
import { SkeletonComponent } from '../../../shared/components/skeleton/skeleton.component';
import { EmptyStateComponent } from '../../../shared/components/empty-state/empty-state.component';
import { ErrorStateComponent } from '../../../shared/components/error-state/error-state.component';
import {
  EchartsBoxComponent,
  EChartsOption,
} from '../../../shared/components/echarts-box/echarts-box.component';
import {
  AnalyticsRecordInput,
  buildClassTrendBuckets,
  buildClassTrendOption,
  buildScoreDistributionOption,
  buildTopicCriterionHeatmapData,
  buildTopicCriterionHeatmapOption,
  TopicCriterionHeatmapData,
} from '../../../shared/utils/analytics-charts.util';
import type { ECElementEvent } from 'echarts/core';

export type AnalyticsTimeRange = 'all' | '7d' | '30d' | '90d';
export type TopicSortKey = 'topic' | 'attempts' | 'avgScore' | 'lowCount' | 'missingCount';
export type AnalyticsVisualTab = 'heatmap' | 'trends' | 'both';
export type AnalyticsDetailTab = 'questions_criteria' | 'topics_missing' | 'all';

export interface QuestionGapStat {
  questionId: string;
  questionTitle: string;
  topic: string;
  courseCode: string;
  attempts: number;
  avgScore: number;
  lowCount: number;
  lowRate: number;
}

export interface CriterionGapStat {
  key: string;
  name: string;
  attempts: number;
  avgScore: number;
  avgMaxScore: number;
  avgPercent: number;
  below60Count: number;
}

export interface TopicGapStat {
  topic: string;
  attempts: number;
  avgScore: number;
  lowCount: number;
  missingCount: number;
}

export interface MissingPointStat {
  text: string;
  count: number;
  topics: string[];
  sampleQuestion: string;
}

export interface ScoreDistributionBucket {
  id: string;
  label: string;
  shortLabel: string;
  count: number;
  percent: number;
  colorTone: 'danger' | 'warning' | 'info' | 'success';
}

@Component({
  selector: 'app-instructor-analytics',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    RouterModule,
    SkeletonComponent,
    EmptyStateComponent,
    ErrorStateComponent,
    EchartsBoxComponent,
  ],
  templateUrl: './instructor-analytics.component.html',
  styleUrl: './instructor-analytics.component.css',
})
export class InstructorAnalyticsComponent implements OnInit {
  private practiceApi = inject(PracticeApi);
  private authService = inject(AuthService);

  courses: Course[] = [];
  records: InstructorPracticeRecord[] = [];
  questionMap = new Map<string, Question>();

  loading = true;
  isRefreshing = false;
  hasLoadedOnce = false;
  error: string | null = null;

  // Bộ lọc & trạng thái hiển thị gọn (ẩn/hiện từng khối)
  selectedCourseId = '';
  selectedTimeRange: AnalyticsTimeRange = 'all';
  minAttempts = 1;
  selectedTopicFilter = '';
  activeVisualTab: AnalyticsVisualTab = 'heatmap';
  activeDetailTab: AnalyticsDetailTab = 'questions_criteria';

  showInsights = false;
  showVisualSection = true;
  showDetailSection = true;
  showAllQuestions = false;
  showAllCriteria = false;
  showAllMissing = false;

  readonly defaultListLimit = 4;

  readonly timeRangeOptions: { value: AnalyticsTimeRange; label: string }[] = [
    { value: 'all', label: 'Tất cả' },
    { value: '7d', label: '7 ngày' },
    { value: '30d', label: '30 ngày' },
    { value: '90d', label: '90 ngày' },
  ];

  readonly minAttemptOptions: { value: number; label: string }[] = [
    { value: 1, label: '≥ 1 lượt' },
    { value: 2, label: '≥ 2 lượt' },
    { value: 3, label: '≥ 3 lượt' },
  ];

  // Sắp xếp bảng chủ đề
  topicSortKey: TopicSortKey = 'avgScore';
  topicSortDir: 'asc' | 'desc' = 'asc';

  // Thống kê tổng quan
  totalSessions = 0;
  scoredSessionsCount = 0;
  uniqueStudents = 0;
  averageScore = 0;
  passRate = 0;
  lowScoreCount = 0;
  needsReviewCount = 0;

  // Phân bố điểm & bảng lỗ hổng kiến thức
  scoreBuckets: ScoreDistributionBucket[] = [];
  weakestQuestions: QuestionGapStat[] = [];
  weakestCriteria: CriterionGapStat[] = [];
  topicGaps: TopicGapStat[] = [];
  commonMissingPoints: MissingPointStat[] = [];
  pedagogicalInsights: string[] = [];

  // ECharts options (phân bố điểm, xu hướng lớp, heatmap chủ đề × tiêu chí)
  scoreDistributionChartOption: EChartsOption | null = null;
  classTrendChartOption: EChartsOption | null = null;
  topicHeatmapData: TopicCriterionHeatmapData = { topics: [], criteria: [], cells: [] };
  topicHeatmapOption: EChartsOption | null = null;

  readonly skeletonKpiSlots = [1, 2, 3, 4];
  readonly skeletonPanelSlots = [1, 2, 3, 4];

  get isAdmin(): boolean {
    return this.authService.getRole() === 'admin';
  }

  get hasActiveFilters(): boolean {
    return Boolean(
      this.selectedCourseId ||
        this.selectedTimeRange !== 'all' ||
        this.minAttempts > 1 ||
        this.selectedTopicFilter,
    );
  }

  get courseAndTimeFilteredRecords(): InstructorPracticeRecord[] {
    const cutoffMs = this.getTimeRangeCutoffMs(this.selectedTimeRange);
    return this.records.filter((r) => {
      if (this.selectedCourseId && r.courseId !== this.selectedCourseId) {
        return false;
      }
      if (cutoffMs !== null) {
        const createdMs = Date.parse(r.createdAt || '');
        if (!Number.isFinite(createdMs) || createdMs < cutoffMs) {
          return false;
        }
      }
      return true;
    });
  }

  get filteredRecords(): InstructorPracticeRecord[] {
    const base = this.courseAndTimeFilteredRecords;
    if (!this.selectedTopicFilter) {
      return base;
    }
    const target = this.selectedTopicFilter.trim().toLowerCase();
    return base.filter((r) => this.getTopicForRecord(r).trim().toLowerCase() === target);
  }

  get sortedTopicGaps(): TopicGapStat[] {
    const dir = this.topicSortDir === 'asc' ? 1 : -1;
    return [...this.topicGaps].sort((a, b) => {
      if (this.topicSortKey === 'topic') {
        return a.topic.localeCompare(b.topic, 'vi') * dir;
      }
      const diff = a[this.topicSortKey] - b[this.topicSortKey];
      if (diff !== 0) return diff * dir;
      return a.avgScore - b.avgScore;
    });
  }

  get maxScoreBucketCount(): number {
    return Math.max(1, ...this.scoreBuckets.map((b) => b.count));
  }

  get topicHeatmapHeight(): string {
    const rows = Math.max(3, this.topicHeatmapData.topics.length);
    return `${Math.min(460, Math.max(240, rows * 44 + 96))}px`;
  }

  get visibleWeakestQuestions(): QuestionGapStat[] {
    return this.showAllQuestions
      ? this.weakestQuestions
      : this.weakestQuestions.slice(0, this.defaultListLimit);
  }

  get visibleWeakestCriteria(): CriterionGapStat[] {
    return this.showAllCriteria
      ? this.weakestCriteria
      : this.weakestCriteria.slice(0, this.defaultListLimit);
  }

  get visibleMissingPoints(): MissingPointStat[] {
    return this.showAllMissing
      ? this.commonMissingPoints
      : this.commonMissingPoints.slice(0, this.defaultListLimit);
  }

  get allSectionsCollapsed(): boolean {
    return !this.showInsights && !this.showVisualSection && !this.showDetailSection;
  }

  ngOnInit(): void {
    this.loadData();
  }

  loadData(): void {
    const isInitial = !this.hasLoadedOnce;
    if (isInitial) {
      this.loading = true;
    } else {
      this.isRefreshing = true;
    }
    this.error = null;

    forkJoin({
      courses: this.practiceApi.getCourses(!this.isAdmin).pipe(catchError(() => of([]))),
      questions: this.practiceApi.getQuestions().pipe(catchError(() => of([]))),
      records: this.practiceApi.getInstructorPracticeRecords(),
    }).subscribe({
      next: ({ courses, questions, records }) => {
        this.courses = courses || [];
        this.questionMap = new Map((questions || []).map((q) => [String(q.id), q]));
        this.records = records || [];
        this.hasLoadedOnce = true;
        this.recomputeAnalytics();
        this.loading = false;
        this.isRefreshing = false;
      },
      error: (err) => {
        this.error =
          err?.message || 'Không thể tải dữ liệu thống kê luyện tập của sinh viên.';
        this.loading = false;
        this.isRefreshing = false;
      },
    });
  }

  onFilterChange(): void {
    this.recomputeAnalytics();
  }

  onCourseChange(): void {
    this.selectedTopicFilter = '';
    this.recomputeAnalytics();
  }

  setTimeRange(range: AnalyticsTimeRange): void {
    if (this.selectedTimeRange === range) return;
    this.selectedTimeRange = range;
    this.recomputeAnalytics();
  }

  setMinAttempts(value: number): void {
    if (this.minAttempts === value) return;
    this.minAttempts = value;
    this.recomputeAnalytics();
  }

  setVisualTab(tab: AnalyticsVisualTab): void {
    this.activeVisualTab = tab;
    this.showVisualSection = true;
  }

  setDetailTab(tab: AnalyticsDetailTab): void {
    this.activeDetailTab = tab;
    this.showDetailSection = true;
  }

  toggleAllSections(): void {
    const expand = this.allSectionsCollapsed;
    this.showInsights = expand;
    this.showVisualSection = expand;
    this.showDetailSection = expand;
  }

  toggleTopicFilter(topic: string): void {
    this.selectedTopicFilter = this.selectedTopicFilter === topic ? '' : topic;
    this.recomputeAnalytics();
  }

  onTopicHeatmapClick(event: ECElementEvent): void {
    const val = event?.value;
    if (!Array.isArray(val) || val.length < 2) return;
    const topicIdx = Number(val[1]);
    const topic = this.topicHeatmapData.topics[topicIdx];
    if (topic) {
      this.toggleTopicFilter(topic);
    }
  }

  resetFilters(): void {
    this.selectedCourseId = '';
    this.selectedTimeRange = 'all';
    this.minAttempts = 1;
    this.selectedTopicFilter = '';
    this.recomputeAnalytics();
  }

  sortTopicsBy(key: TopicSortKey): void {
    if (this.topicSortKey === key) {
      this.topicSortDir = this.topicSortDir === 'asc' ? 'desc' : 'asc';
    } else {
      this.topicSortKey = key;
      this.topicSortDir = key === 'avgScore' || key === 'topic' ? 'asc' : 'desc';
    }
  }

  getTopicAriaSort(key: TopicSortKey): 'ascending' | 'descending' | 'none' {
    if (this.topicSortKey !== key) return 'none';
    return this.topicSortDir === 'asc' ? 'ascending' : 'descending';
  }

  getEffectiveScore(record: InstructorPracticeRecord): number | null {
    if (
      record.reviewedByInstructor &&
      record.instructorScore !== null &&
      record.instructorScore !== undefined
    ) {
      return Number(record.instructorScore);
    }
    if (record.totalScore !== null && record.totalScore !== undefined) {
      return Number(record.totalScore);
    }
    return null;
  }

  private getTimeRangeCutoffMs(range: AnalyticsTimeRange): number | null {
    if (range === 'all') return null;
    const daysMap: Record<Exclude<AnalyticsTimeRange, 'all'>, number> = {
      '7d': 7,
      '30d': 30,
      '90d': 90,
    };
    return Date.now() - daysMap[range] * 24 * 60 * 60 * 1000;
  }

  private getTopicForRecord(record: InstructorPracticeRecord): string {
    const q = record.questionId ? this.questionMap.get(String(record.questionId)) : undefined;
    const topic = (q?.topic || '').trim();
    return topic || 'Chủ đề chung';
  }

  private getCriterionDisplayName(
    record: InstructorPracticeRecord,
    criterionId: string,
  ): string {
    const q = record.questionId ? this.questionMap.get(String(record.questionId)) : undefined;
    const matched = q?.rubric?.criteria?.find((c) => c.id === criterionId);
    if (matched?.name?.trim()) {
      return matched.name.trim();
    }
    return criterionId || 'Tiêu chí chưa đặt tên';
  }

  private recomputeAnalytics(): void {
    const list = this.filteredRecords;
    this.totalSessions = list.length;

    const studentIds = new Set(list.map((r) => r.studentId).filter(Boolean));
    this.uniqueStudents = studentIds.size;
    this.needsReviewCount = list.filter((r) => r.needsHumanReview).length;

    const scoredList = list
      .map((r) => ({ record: r, score: this.getEffectiveScore(r) }))
      .filter(
        (item): item is { record: InstructorPracticeRecord; score: number } =>
          item.score !== null,
      );

    this.scoredSessionsCount = scoredList.length;

    if (scoredList.length > 0) {
      const sum = scoredList.reduce((acc, item) => acc + item.score, 0);
      this.averageScore = Math.round((sum / scoredList.length) * 10) / 10;
      this.lowScoreCount = scoredList.filter((item) => item.score < 5.0).length;
      const passCount = scoredList.length - this.lowScoreCount;
      this.passRate = Math.round((passCount / scoredList.length) * 100);
    } else {
      this.averageScore = 0;
      this.lowScoreCount = 0;
      this.passRate = 0;
    }

    this.computeScoreDistribution(scoredList.map((i) => i.score));
    this.computeQuestionGaps(list);
    this.computeCriterionGaps(list);
    // Giữ bảng chủ đề theo course + thời gian để giảng viên chọn/bỏ chọn chủ đề trực tiếp
    this.computeTopicGaps(this.courseAndTimeFilteredRecords);
    this.computeCommonMissingPoints(list);
    this.computePedagogicalInsights();
    this.computeVisualCharts(list, this.courseAndTimeFilteredRecords);
  }

  private toAnalyticsRecords(list: InstructorPracticeRecord[]): AnalyticsRecordInput[] {
    return list.map((r) => ({
      id: r.id,
      createdAt: r.createdAt,
      score: this.getEffectiveScore(r),
      maxScore: Number(r.maxScore) || 10,
      topic: this.getTopicForRecord(r),
      questionTitle: r.questionTitle,
      criteria: (r.evaluation?.criteria || []).map((c) => ({
        name: this.getCriterionDisplayName(r, c.criterionId),
        score: Number(c.score) || 0,
        maxScore: Number(c.maxScore) || 0,
      })),
    }));
  }

  private computeVisualCharts(
    filtered: InstructorPracticeRecord[],
    courseTimeRecords: InstructorPracticeRecord[],
  ): void {
    this.scoreDistributionChartOption =
      this.scoredSessionsCount > 0 ? buildScoreDistributionOption(this.scoreBuckets) : null;

    const trendBuckets = buildClassTrendBuckets(this.toAnalyticsRecords(filtered));
    this.classTrendChartOption = buildClassTrendOption(trendBuckets);

    this.topicHeatmapData = buildTopicCriterionHeatmapData(
      this.toAnalyticsRecords(courseTimeRecords),
      10,
      6,
    );
    this.topicHeatmapOption =
      this.topicHeatmapData.cells.length > 0
        ? buildTopicCriterionHeatmapOption(this.topicHeatmapData)
        : null;
  }

  private computeScoreDistribution(scores: number[]): void {
    const defs: {
      id: string;
      label: string;
      shortLabel: string;
      colorTone: ScoreDistributionBucket['colorTone'];
      match: (s: number) => boolean;
    }[] = [
      {
        id: 'below-5',
        label: 'Dưới 5,0đ (Chưa đạt)',
        shortLabel: '< 5,0đ',
        colorTone: 'danger',
        match: (s) => s < 5.0,
      },
      {
        id: '5-to-6.9',
        label: '5,0 – 6,9đ (Trung bình)',
        shortLabel: '5,0 – 6,9đ',
        colorTone: 'warning',
        match: (s) => s >= 5.0 && s < 7.0,
      },
      {
        id: '7-to-8.4',
        label: '7,0 – 8,4đ (Khá)',
        shortLabel: '7,0 – 8,4đ',
        colorTone: 'info',
        match: (s) => s >= 7.0 && s < 8.5,
      },
      {
        id: '8.5-to-10',
        label: '8,5 – 10đ (Giỏi / Xuất sắc)',
        shortLabel: '≥ 8,5đ',
        colorTone: 'success',
        match: (s) => s >= 8.5,
      },
    ];

    const total = scores.length;
    this.scoreBuckets = defs.map((d) => {
      const count = scores.filter(d.match).length;
      const percent = total > 0 ? Math.round((count / total) * 100) : 0;
      return {
        id: d.id,
        label: d.label,
        shortLabel: d.shortLabel,
        count,
        percent,
        colorTone: d.colorTone,
      };
    });
  }

  private computeQuestionGaps(list: InstructorPracticeRecord[]): void {
    const map = new Map<
      string,
      {
        questionId: string;
        questionTitle: string;
        topic: string;
        courseCode: string;
        scores: number[];
      }
    >();

    for (const r of list) {
      const score = this.getEffectiveScore(r);
      if (score === null) continue;
      const key = r.questionId ? String(r.questionId) : r.questionTitle;
      const entry = map.get(key) || {
        questionId: r.questionId ? String(r.questionId) : '',
        questionTitle: r.questionTitle || 'Câu hỏi chưa có tiêu đề',
        topic: this.getTopicForRecord(r),
        courseCode: r.courseCode || '—',
        scores: [],
      };
      entry.scores.push(score);
      map.set(key, entry);
    }

    const stats: QuestionGapStat[] = [];
    for (const entry of map.values()) {
      const attempts = entry.scores.length;
      if (attempts < this.minAttempts) continue;
      const avgScore =
        Math.round((entry.scores.reduce((a, b) => a + b, 0) / attempts) * 10) / 10;
      const lowCount = entry.scores.filter((s) => s < 5.0).length;
      stats.push({
        questionId: entry.questionId,
        questionTitle: entry.questionTitle,
        topic: entry.topic,
        courseCode: entry.courseCode,
        attempts,
        avgScore,
        lowCount,
        lowRate: Math.round((lowCount / attempts) * 100),
      });
    }

    this.weakestQuestions = stats.sort((a, b) => a.avgScore - b.avgScore).slice(0, 8);
  }

  private computeCriterionGaps(list: InstructorPracticeRecord[]): void {
    const map = new Map<
      string,
      {
        key: string;
        name: string;
        scores: number[];
        maxScores: number[];
        below60Count: number;
      }
    >();

    for (const r of list) {
      const criteria = r.evaluation?.criteria || [];
      for (const c of criteria) {
        const maxScore = Number(c.maxScore) || 0;
        const score = Number(c.score) || 0;
        if (maxScore <= 0) continue;

        const displayName = this.getCriterionDisplayName(r, c.criterionId);
        const key = displayName.toLowerCase();
        const entry = map.get(key) || {
          key,
          name: displayName,
          scores: [],
          maxScores: [],
          below60Count: 0,
        };
        entry.scores.push(score);
        entry.maxScores.push(maxScore);
        if (score / maxScore < 0.6) {
          entry.below60Count += 1;
        }
        map.set(key, entry);
      }
    }

    const stats: CriterionGapStat[] = [];
    for (const entry of map.values()) {
      const attempts = entry.scores.length;
      const sumScore = entry.scores.reduce((a, b) => a + b, 0);
      const sumMax = entry.maxScores.reduce((a, b) => a + b, 0);
      const avgScore = Math.round((sumScore / attempts) * 10) / 10;
      const avgMaxScore = Math.round((sumMax / attempts) * 10) / 10;
      const avgPercent = sumMax > 0 ? Math.round((sumScore / sumMax) * 100) : 0;
      stats.push({
        key: entry.key,
        name: entry.name,
        attempts,
        avgScore,
        avgMaxScore,
        avgPercent,
        below60Count: entry.below60Count,
      });
    }

    this.weakestCriteria = stats.sort((a, b) => a.avgPercent - b.avgPercent).slice(0, 8);
  }

  private computeTopicGaps(list: InstructorPracticeRecord[]): void {
    const map = new Map<
      string,
      { topic: string; scores: number[]; missingCount: number }
    >();

    for (const r of list) {
      const topic = this.getTopicForRecord(r);
      const entry = map.get(topic) || { topic, scores: [], missingCount: 0 };
      const score = this.getEffectiveScore(r);
      if (score !== null) {
        entry.scores.push(score);
      }
      const criteriaMissing = (r.evaluation?.criteria || []).reduce(
        (acc, c) => acc + (c.missingOrIncorrect?.length || 0),
        0,
      );
      entry.missingCount += criteriaMissing + (r.evaluation?.weaknesses?.length || 0);
      map.set(topic, entry);
    }

    const stats: TopicGapStat[] = [];
    for (const entry of map.values()) {
      const attempts = entry.scores.length;
      if (attempts === 0) continue;
      const avgScore =
        Math.round((entry.scores.reduce((a, b) => a + b, 0) / attempts) * 10) / 10;
      const lowCount = entry.scores.filter((s) => s < 5.0).length;
      stats.push({
        topic: entry.topic,
        attempts,
        avgScore,
        lowCount,
        missingCount: entry.missingCount,
      });
    }

    this.topicGaps = stats.sort((a, b) => a.avgScore - b.avgScore);
  }

  private computeCommonMissingPoints(list: InstructorPracticeRecord[]): void {
    const map = new Map<
      string,
      { text: string; count: number; topics: Set<string>; sampleQuestion: string }
    >();

    for (const r of list) {
      const topic = this.getTopicForRecord(r);
      const rawPoints: string[] = [];
      for (const c of r.evaluation?.criteria || []) {
        for (const item of c.missingOrIncorrect || []) {
          rawPoints.push(item);
        }
      }
      for (const w of r.evaluation?.weaknesses || []) {
        rawPoints.push(w);
      }

      for (const raw of rawPoints) {
        const cleaned = (raw || '').replace(/\s+/g, ' ').trim();
        if (cleaned.length < 4) continue;
        const normKey = cleaned.toLowerCase().replace(/[.,;:!?]+$/, '');
        const existing = map.get(normKey);
        if (existing) {
          existing.count += 1;
          existing.topics.add(topic);
        } else {
          map.set(normKey, {
            text: cleaned,
            count: 1,
            topics: new Set([topic]),
            sampleQuestion: r.questionTitle || '',
          });
        }
      }
    }

    this.commonMissingPoints = Array.from(map.values())
      .map((item) => ({
        text: item.text,
        count: item.count,
        topics: Array.from(item.topics),
        sampleQuestion: item.sampleQuestion,
      }))
      .sort((a, b) => b.count - a.count)
      .slice(0, 10);
  }

  private computePedagogicalInsights(): void {
    const insights: string[] = [];
    if (this.weakestQuestions.length > 0) {
      const wq = this.weakestQuestions[0];
      insights.push(
        `Câu hỏi "${wq.questionTitle}" đang có điểm trung bình thấp nhất (${this.formatScore(wq.avgScore)}/10 qua ${wq.attempts} lượt, ${wq.lowRate}% dưới 5,0đ). Nên ôn tập lại trọng tâm hoặc rà soát lại độ khó Rubric.`,
      );
    }
    if (this.weakestCriteria.length > 0) {
      const wc = this.weakestCriteria[0];
      insights.push(
        `Tiêu chí "${wc.name}" có tỷ lệ đạt thấp nhất (${wc.avgPercent}% — trung bình ${this.formatScore(wc.avgScore)}/${this.formatScore(wc.avgMaxScore)}đ). Sinh viên thường mất điểm ở phần này khi trả lời vấn đáp.`,
      );
    }
    const meaningfulTopic = this.topicGaps.find((t) => t.topic !== 'Chủ đề chung');
    if (meaningfulTopic) {
      insights.push(
        `Chủ đề "${meaningfulTopic.topic}" ghi nhận điểm trung bình ${this.formatScore(meaningfulTopic.avgScore)}/10 với ${meaningfulTopic.missingCount} lượt ý kiến thức bị AI đánh giá thiếu/chưa chuẩn — đề xuất dành thêm thời gian giảng lại trên lớp.`,
      );
    }
    this.pedagogicalInsights = insights;
  }

  formatScore(value: number): string {
    return Number(value.toFixed(1)).toLocaleString('vi-VN', {
      minimumFractionDigits: 0,
      maximumFractionDigits: 1,
    });
  }

  getBarColorClass(percent: number): string {
    if (percent < 50) return 'bar-fill--danger';
    if (percent < 70) return 'bar-fill--warning';
    return 'bar-fill--success';
  }

  getCriterionLevelLabel(percent: number): string {
    if (percent < 50) return 'Yếu';
    if (percent < 70) return 'Trung bình';
    return 'Tốt';
  }

  getCriterionBadgeClass(percent: number): string {
    if (percent < 50) return 'level-badge--danger';
    if (percent < 70) return 'level-badge--warning';
    return 'level-badge--success';
  }

  getBucketBarWidthPercent(count: number): number {
    if (count <= 0) return 0;
    return Math.max(4, Math.round((count / this.maxScoreBucketCount) * 100));
  }
}
