import { describe, expect, it } from 'vitest';
import {
  AnalyticsRecordInput,
  buildClassTrendBuckets,
  buildClassTrendOption,
  buildScoreDistributionOption,
  buildStudentCriterionProgressOption,
  buildStudentCriterionRadarOption,
  buildTopicCriterionHeatmapData,
  buildTopicCriterionHeatmapOption,
} from './analytics-charts.util';

const SAMPLE_RECORDS: AnalyticsRecordInput[] = [
  {
    id: 's1',
    createdAt: '2026-12-10T09:00:00Z',
    score: 4.0,
    maxScore: 10,
    topic: 'Kiểm thử hộp trắng',
    questionTitle: 'Trình bày kỹ thuật kiểm thử hộp trắng',
    criteria: [
      { name: 'Khái niệm cốt lõi', score: 2.0, maxScore: 4.0 },
      { name: 'Phân tích kỹ thuật', score: 1.0, maxScore: 4.0 },
      { name: 'Ví dụ minh họa', score: 1.0, maxScore: 2.0 },
    ],
  },
  {
    id: 's2',
    createdAt: '2026-12-12T10:00:00Z',
    score: 8.0,
    maxScore: 10,
    topic: 'Quy trình Scrum',
    questionTitle: 'Trình bày các chu kỳ Sprint trong Scrum',
    criteria: [
      { name: 'Khái niệm cốt lõi', score: 3.5, maxScore: 4.0 },
      { name: 'Phân tích kỹ thuật', score: 3.0, maxScore: 4.0 },
      { name: 'Ví dụ minh họa', score: 1.5, maxScore: 2.0 },
    ],
  },
  {
    id: 's3',
    createdAt: '2026-12-12T14:00:00Z',
    score: 6.0,
    maxScore: 10,
    topic: 'Kiểm thử hộp trắng',
    questionTitle: 'Đồ thị luồng điều khiển là gì?',
    criteria: [
      { name: 'Khái niệm cốt lõi', score: 3.0, maxScore: 4.0 },
      { name: 'Phân tích kỹ thuật', score: 2.0, maxScore: 4.0 },
      { name: 'Ví dụ minh họa', score: 1.0, maxScore: 2.0 },
    ],
  },
];

describe('analytics-charts.util', () => {
  it('builds topic × criterion heatmap ordered from weakest topic to strongest', () => {
    const data = buildTopicCriterionHeatmapData(SAMPLE_RECORDS);
    expect(data.topics).toEqual(['Kiểm thử hộp trắng', 'Quy trình Scrum']);
    expect(data.criteria.length).toBe(3);
    expect(data.cells.length).toBe(6);

    const opt = buildTopicCriterionHeatmapOption(data);
    expect(opt['series']).toBeDefined();
    expect(opt['visualMap']).toBeDefined();
    expect((opt['visualMap'] as Record<string, unknown>)['dimension']).toBe(2);
    expect((opt['yAxis'] as Record<string, unknown>)['inverse']).toBe(true);
  });

  it('deduplicates topics case-insensitively and switches to 4-metric fallback on sparse unique criteria', () => {
    const sparseRecords: AnalyticsRecordInput[] = [
      {
        id: 'a1',
        createdAt: '2026-12-10T09:00:00Z',
        score: 10,
        maxScore: 10,
        topic: 'PHẦN 3. AGILE VÀ SCRUM',
        criteria: [{ name: '[Định nghĩa Agile]', score: 5, maxScore: 5 }],
      },
      {
        id: 'a2',
        createdAt: '2026-12-11T09:00:00Z',
        score: 6,
        maxScore: 10,
        topic: 'Phần 3. Agile và Scrum',
        criteria: [{ name: '[Đặc điểm Scrum]', score: 3, maxScore: 5 }],
      },
      {
        id: 'b1',
        createdAt: '2026-12-12T09:00:00Z',
        score: 4,
        maxScore: 10,
        topic: 'PHẦN 2. CÁC MÔ HÌNH',
        criteria: [{ name: '[Mô hình thác nước]', score: 2, maxScore: 5 }],
      },
    ];

    const data = buildTopicCriterionHeatmapData(sparseRecords);
    // Deduplicated to 2 topics, weakest first, prefers mixed-case display name
    expect(data.topics).toEqual(['PHẦN 2. CÁC MÔ HÌNH', 'Phần 3. Agile và Scrum']);
    // Automatically switched to 4 dense metrics instead of leaving empty gray rows
    expect(data.criteria).toEqual([
      'Điểm TB (%)',
      'Tỷ lệ đạt (≥5đ)',
      'Tiêu chí yếu nhất',
      'Tiêu chí mạnh nhất',
    ]);
    expect(data.cells.length).toBe(8);
  });

  it('builds student multi-line progress and radar chart options', () => {
    const progressOpt = buildStudentCriterionProgressOption(SAMPLE_RECORDS);
    expect(progressOpt).not.toBeNull();
    const series = progressOpt?.['series'] as unknown[];
    // 1 overall series + 3 criteria series
    expect(series.length).toBe(4);

    const radarOpt = buildStudentCriterionRadarOption(SAMPLE_RECORDS);
    expect(radarOpt).not.toBeNull();
  });

  it('aggregates daily class trend buckets and score distribution option', () => {
    const buckets = buildClassTrendBuckets(SAMPLE_RECORDS);
    expect(buckets.length).toBe(2);
    expect(buckets[0].key).toBe('2026-12-10');
    expect(buckets[0].attempts).toBe(1);
    expect(buckets[0].avgScore).toBe(4);
    expect(buckets[1].key).toBe('2026-12-12');
    expect(buckets[1].attempts).toBe(2);
    expect(buckets[1].avgScore).toBe(7);
    expect(buckets[1].passRate).toBe(100);

    expect(buildClassTrendOption(buckets)).not.toBeNull();

    const distOpt = buildScoreDistributionOption([
      { shortLabel: '< 5,0đ', label: 'Dưới 5,0đ', count: 1, percent: 33, colorTone: 'danger' },
      { shortLabel: '≥ 8,5đ', label: '8,5–10đ', count: 2, percent: 67, colorTone: 'success' },
    ]);
    expect(distOpt['series']).toBeDefined();
  });
});
