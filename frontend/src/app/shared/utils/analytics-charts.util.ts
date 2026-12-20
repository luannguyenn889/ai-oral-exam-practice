import { EChartsOption } from '../components/echarts-box/echarts-box.component';

export interface AnalyticsCriterionPoint {
  name: string;
  score: number;
  maxScore: number;
}

export interface AnalyticsRecordInput {
  id: string;
  createdAt: string;
  score: number | null;
  maxScore: number;
  topic: string;
  questionTitle?: string;
  criteria: AnalyticsCriterionPoint[];
}

export interface TopicCriterionHeatmapData {
  topics: string[];
  criteria: string[];
  /** [criterionIdx, topicIdx, avgPercent, attempts, avgScore10] */
  cells: [number, number, number, number, number][];
}

export interface TrendBucket {
  key: string;
  label: string;
  attempts: number;
  avgScore: number;
  passRate: number;
}

const CHART_PALETTE = [
  '#2563eb',
  '#0d9488',
  '#d97706',
  '#7c3aed',
  '#e11d48',
  '#0284c7',
];

function escapeHtml(text: string): string {
  return String(text || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function cleanLabel(text: string): string {
  return (text || '')
    .trim()
    .replace(/^[\[\(]+/, '')
    .replace(/[\]\)]+$/, '')
    .replace(/\s+/g, ' ')
    .trim();
}

function normalizeKey(text: string): string {
  return cleanLabel(text).toLowerCase();
}

function pickBetterDisplayName(current: string, candidate: string): string {
  // Ưu tiên tên viết hoa bình thường thay vì ALL CAPS (VD: "Phần 3. Agile..." thay cho "PHẦN 3. AGILE...")
  const isAllCaps = (s: string) => s === s.toUpperCase() && s !== s.toLowerCase();
  if (isAllCaps(current) && !isAllCaps(candidate)) return candidate;
  return current;
}

function truncateLabel(text: string, maxLen = 22): string {
  const clean = cleanLabel(text);
  return clean.length > maxLen ? `${clean.slice(0, maxLen - 1)}…` : clean;
}

function formatShortDate(iso: string): string {
  const ts = Date.parse(iso || '');
  if (!Number.isFinite(ts)) return '—';
  const d = new Date(ts);
  const dd = String(d.getDate()).padStart(2, '0');
  const mm = String(d.getMonth() + 1).padStart(2, '0');
  return `${dd}/${mm}`;
}

function formatIsoDayKey(iso: string): string {
  const ts = Date.parse(iso || '');
  if (!Number.isFinite(ts)) return '';
  const d = new Date(ts);
  const yyyy = d.getFullYear();
  const mm = String(d.getMonth() + 1).padStart(2, '0');
  const dd = String(d.getDate()).padStart(2, '0');
  return `${yyyy}-${mm}-${dd}`;
}

/**
 * Xây dựng ma trận Heatmap theo Chủ đề (sắp xếp chủ đề yếu nhất lên trên cùng).
 * - Gộp chủ đề không phân biệt hoa/thường để tránh tách đôi hàng trùng nhau.
 * - Khi các chủ đề dùng chung tên tiêu chí Rubric: vẽ ma trận `Chủ đề × Tiêu chí`.
 * - Khi mỗi câu hỏi đặt tên tiêu chí riêng biệt (ma trận quá thưa < 30% ô có dữ liệu):
 *   tự động chuyển sang ma trận 4 chỉ số chuẩn hóa (`Điểm TB`, `Tỷ lệ đạt ≥5đ`, `Tiêu chí yếu nhất`, `Tiêu chí mạnh nhất`)
 *   để mọi hàng chủ đề đều đầy đủ, dễ so sánh và không có hàng xám trống.
 */
export function buildTopicCriterionHeatmapData(
  records: AnalyticsRecordInput[],
  maxTopics = 10,
  maxCriteria = 6,
): TopicCriterionHeatmapData {
  const topicMeta = new Map<
    string,
    {
      displayName: string;
      scores: number[];
      criterionPercents: number[];
    }
  >();
  const criterionCount = new Map<string, { name: string; count: number; topics: Set<string> }>();
  const cellMap = new Map<
    string,
    { sumScore: number; sumMax: number; count: number }
  >();

  for (const rec of records) {
    const rawTopic = cleanLabel(rec.topic || 'Chủ đề chung') || 'Chủ đề chung';
    const topicKey = normalizeKey(rawTopic);
    const tEntry = topicMeta.get(topicKey) || {
      displayName: rawTopic,
      scores: [],
      criterionPercents: [],
    };
    tEntry.displayName = pickBetterDisplayName(tEntry.displayName, rawTopic);

    if (rec.score !== null && Number.isFinite(rec.score)) {
      const maxS = rec.maxScore > 0 ? rec.maxScore : 10;
      tEntry.scores.push(Math.max(0, Math.min(10, (rec.score / maxS) * 10)));
    }

    for (const c of rec.criteria) {
      if (!c.maxScore || c.maxScore <= 0) continue;
      const cName = cleanLabel(c.name);
      if (!cName) continue;
      const cKey = normalizeKey(cName);
      const pct = Math.max(0, Math.min(100, Math.round((c.score / c.maxScore) * 100)));
      tEntry.criterionPercents.push(pct);

      const cEntry = criterionCount.get(cKey) || {
        name: cName,
        count: 0,
        topics: new Set<string>(),
      };
      cEntry.name = pickBetterDisplayName(cEntry.name, cName);
      cEntry.count += 1;
      cEntry.topics.add(topicKey);
      criterionCount.set(cKey, cEntry);

      const cellKey = `${topicKey}|||${cKey}`;
      const cell = cellMap.get(cellKey) || { sumScore: 0, sumMax: 0, count: 0 };
      cell.sumScore += Math.max(0, c.score);
      cell.sumMax += c.maxScore;
      cell.count += 1;
      cellMap.set(cellKey, cell);
    }

    topicMeta.set(topicKey, tEntry);
  }

  const allTopicEntries = Array.from(topicMeta.entries())
    .filter(([, meta]) => meta.scores.length > 0 || meta.criterionPercents.length > 0)
    .sort((a, b) => {
      const aAvg =
        a[1].scores.length > 0
          ? a[1].scores.reduce((s, v) => s + v, 0) / a[1].scores.length
          : 10;
      const bAvg =
        b[1].scores.length > 0
          ? b[1].scores.reduce((s, v) => s + v, 0) / b[1].scores.length
          : 10;
      return aAvg - bAvg;
    })
    .slice(0, maxTopics);

  if (allTopicEntries.length === 0) {
    return { topics: [], criteria: [], cells: [] };
  }

  // Ưu tiên các tiêu chí xuất hiện trên nhiều chủ đề nhất
  const topCriteria = Array.from(criterionCount.entries())
    .sort((a, b) => b[1].topics.size - a[1].topics.size || b[1].count - a[1].count)
    .slice(0, maxCriteria);

  const sharedCriteriaCount = topCriteria.filter(([, meta]) => meta.topics.size >= 2).length;
  const candidateCells: [number, number, number, number, number][] = [];

  if (topCriteria.length > 0) {
    allTopicEntries.forEach(([topicKey], tIdx) => {
      topCriteria.forEach(([cKey], cIdx) => {
        const cell = cellMap.get(`${topicKey}|||${cKey}`);
        if (!cell || cell.sumMax <= 0) return;
        const avgPercent = Math.round((cell.sumScore / cell.sumMax) * 100);
        const avgScore10 = Math.round((cell.sumScore / cell.sumMax) * 100) / 10;
        candidateCells.push([cIdx, tIdx, avgPercent, cell.count, avgScore10]);
      });
    });
  }

  const totalPossible = allTopicEntries.length * Math.max(1, topCriteria.length);
  const fillRatio = candidateCells.length / totalPossible;

  // Nếu có nhiều chủ đề nhưng không có tiêu chí chung giữa các chủ đề (hoặc ma trận quá thưa < 35%) -> dùng 4 chỉ số chuẩn hóa
  const shouldUseMetricFallback =
    allTopicEntries.length >= 2 &&
    (topCriteria.length === 0 || sharedCriteriaCount === 0 || fillRatio < 0.35);

  if (!shouldUseMetricFallback && candidateCells.length > 0) {
    return {
      topics: allTopicEntries.map(([, meta]) => meta.displayName),
      criteria: topCriteria.map(([, meta]) => meta.name),
      cells: candidateCells,
    };
  }

  const metricColumns = [
    'Điểm TB (%)',
    'Tỷ lệ đạt (≥5đ)',
    'Tiêu chí yếu nhất',
    'Tiêu chí mạnh nhất',
  ];
  const metricCells: [number, number, number, number, number][] = [];

  allTopicEntries.forEach(([, meta], tIdx) => {
    const attempts = meta.scores.length || meta.criterionPercents.length;
    if (meta.scores.length > 0) {
      const avg10 =
        Math.round((meta.scores.reduce((s, v) => s + v, 0) / meta.scores.length) * 10) / 10;
      const avgPct = Math.round(avg10 * 10);
      const passPct = Math.round(
        (meta.scores.filter((s) => s >= 5.0).length / meta.scores.length) * 100,
      );
      metricCells.push([0, tIdx, avgPct, meta.scores.length, avg10]);
      metricCells.push([1, tIdx, passPct, meta.scores.length, avg10]);
    }
    if (meta.criterionPercents.length > 0) {
      const minPct = Math.min(...meta.criterionPercents);
      const maxPct = Math.max(...meta.criterionPercents);
      metricCells.push([2, tIdx, minPct, attempts, Math.round(minPct) / 10]);
      metricCells.push([3, tIdx, maxPct, attempts, Math.round(maxPct) / 10]);
    }
  });

  return {
    topics: allTopicEntries.map(([, meta]) => meta.displayName),
    criteria: metricColumns,
    cells: metricCells,
  };
}

/**
 * Tạo ECharts option cho Heatmap Chủ đề × Tiêu chí.
 */
export function buildTopicCriterionHeatmapOption(
  data: TopicCriterionHeatmapData,
): EChartsOption {
  const needsRotate = data.criteria.length > 4;
  return {
    tooltip: {
      position: 'top',
      confine: true,
      formatter: (params: unknown) => {
        const p = params as { value?: number[] };
        const val = p?.value;
        if (!val || val.length < 4) return '';
        const [cIdx, tIdx, pct, count] = val;
        const topic = escapeHtml(data.topics[tIdx] || '');
        const criterion = escapeHtml(data.criteria[cIdx] || '');
        const level =
          pct < 50 ? 'Cần ôn gấp' : pct < 70 ? 'Trung bình' : 'Tốt';
        return (
          `<div style="font-weight:600;margin-bottom:4px;">${topic}</div>` +
          `<div>Chỉ số / Tiêu chí: <strong>${criterion}</strong></div>` +
          `<div>Mức đạt: <strong>${pct}%</strong> (${level}) · ${count} lượt</div>`
        );
      },
    },
    grid: {
      top: 42,
      right: 18,
      bottom: needsRotate ? 68 : 34,
      left: 175,
    },
    xAxis: {
      type: 'category',
      data: data.criteria.map((c) => truncateLabel(c, 22)),
      splitArea: { show: true, areaStyle: { color: ['#ffffff', '#f8fafc'] } },
      axisTick: { show: false },
      axisLine: { lineStyle: { color: '#cbd5e1' } },
      axisLabel: {
        interval: 0,
        rotate: needsRotate ? 14 : 0,
        margin: 10,
        fontSize: 11,
        fontWeight: 600,
        color: '#334155',
      },
    },
    yAxis: {
      type: 'category',
      inverse: true,
      data: data.topics.map((t) => truncateLabel(t, 26)),
      splitArea: { show: true, areaStyle: { color: ['#ffffff', '#f8fafc'] } },
      axisTick: { show: false },
      axisLine: { lineStyle: { color: '#cbd5e1' } },
      axisLabel: {
        fontSize: 11,
        fontWeight: 500,
        color: '#1e293b',
      },
    },
    visualMap: {
      dimension: 2,
      min: 0,
      max: 100,
      calculable: false,
      orient: 'horizontal',
      right: 16,
      top: 4,
      itemWidth: 12,
      itemHeight: 110,
      text: ['100% (Tốt)', '0% (Yếu)'],
      textStyle: { fontSize: 11, color: '#475569' },
      inRange: {
        color: ['#fee2e2', '#fca5a5', '#fde68a', '#86efac', '#16a34a'],
      },
    },
    series: [
      {
        name: 'Tỷ lệ đạt',
        type: 'heatmap',
        data: data.cells,
        itemStyle: {
          borderColor: '#ffffff',
          borderWidth: 3,
          borderRadius: 6,
        },
        label: {
          show: true,
          fontSize: 11,
          fontWeight: 700,
          formatter: (params: unknown) => {
            const p = params as { value?: number[] };
            return p?.value ? `${p.value[2]}%` : '';
          },
          color: '#0f172a',
        },
        emphasis: {
          itemStyle: {
            borderColor: '#1e40af',
            borderWidth: 2,
            shadowBlur: 8,
            shadowColor: 'rgba(15, 23, 42, 0.22)',
          },
        },
      },
    ],
  };
}

/**
 * Biểu đồ tiến bộ theo thời gian & theo từng tiêu chí cho Sinh viên (Student History).
 * Quy đổi về % (0–100%) để điểm tổng và từng tiêu chí có chung thang đo trực quan.
 */
export function buildStudentCriterionProgressOption(
  records: AnalyticsRecordInput[],
  maxCriteriaSeries = 4,
): EChartsOption | null {
  const ordered = [...records]
    .filter((r) => r.score !== null && Number.isFinite(r.score))
    .sort((a, b) => Date.parse(a.createdAt || '') - Date.parse(b.createdAt || ''))
    .slice(-20);

  if (ordered.length === 0) return null;

  const xLabels = ordered.map((r, idx) => `#${idx + 1} (${formatShortDate(r.createdAt)})`);
  const overallData = ordered.map((r) => {
    const maxS = r.maxScore > 0 ? r.maxScore : 10;
    return Math.round(((r.score || 0) / maxS) * 100);
  });

  // Chọn top tiêu chí xuất hiện nhiều nhất
  const critFreq = new Map<string, { name: string; count: number }>();
  for (const rec of ordered) {
    for (const c of rec.criteria) {
      if (!c.maxScore || c.maxScore <= 0) continue;
      const key = c.name.trim().toLowerCase();
      if (!key) continue;
      const entry = critFreq.get(key) || { name: c.name.trim(), count: 0 };
      entry.count += 1;
      critFreq.set(key, entry);
    }
  }

  const topCriteria = Array.from(critFreq.entries())
    .sort((a, b) => b[1].count - a[1].count)
    .slice(0, maxCriteriaSeries);

  const series: Record<string, unknown>[] = [
    {
      name: 'Điểm tổng (%)',
      type: 'line',
      smooth: 0.25,
      symbol: 'circle',
      symbolSize: 7,
      lineStyle: { width: 3, color: CHART_PALETTE[0] },
      itemStyle: { color: CHART_PALETTE[0] },
      areaStyle: {
        color: 'rgba(37, 99, 235, 0.10)',
      },
      data: overallData,
    },
  ];

  topCriteria.forEach(([key, meta], idx) => {
    const color = CHART_PALETTE[(idx + 1) % CHART_PALETTE.length];
    const data = ordered.map((rec) => {
      const matched = rec.criteria.find(
        (c) => c.name.trim().toLowerCase() === key && c.maxScore > 0,
      );
      if (!matched) return null;
      return Math.round((matched.score / matched.maxScore) * 100);
    });
    series.push({
      name: truncateLabel(meta.name, 26),
      type: 'line',
      smooth: 0.25,
      connectNulls: true,
      symbol: 'circle',
      symbolSize: 5,
      lineStyle: { width: 2, type: 'dashed', color },
      itemStyle: { color },
      data,
    });
  });

  return {
    tooltip: {
      trigger: 'axis',
      confine: true,
      formatter: (params: unknown) => {
        const list = Array.isArray(params) ? params : [];
        if (list.length === 0) return '';
        const idx = Number((list[0] as { dataIndex?: number }).dataIndex ?? 0);
        const rec = ordered[idx];
        const title = rec?.questionTitle ? truncateLabel(rec.questionTitle, 48) : '';
        const header =
          `<div style="font-weight:600;margin-bottom:4px;">Lần #${idx + 1} · ${formatShortDate(rec?.createdAt || '')}</div>` +
          (title
            ? `<div style="font-size:11px;color:#64748b;margin-bottom:4px;">${escapeHtml(title)}</div>`
            : '');
        const lines = list
          .map((item) => {
            const p = item as { marker?: string; seriesName?: string; value?: number | null };
            if (p.value === null || p.value === undefined) return '';
            return `<div>${p.marker || ''} ${escapeHtml(p.seriesName || '')}: <strong>${p.value}%</strong></div>`;
          })
          .filter(Boolean)
          .join('');
        return header + lines;
      },
    },
    legend: {
      bottom: 0,
      type: 'scroll',
      textStyle: { fontSize: 11, color: '#475569' },
    },
    grid: {
      top: 16,
      right: 16,
      bottom: 42,
      left: 44,
    },
    xAxis: {
      type: 'category',
      data: xLabels,
      axisLabel: { fontSize: 11, color: '#64748b' },
    },
    yAxis: {
      type: 'value',
      min: 0,
      max: 100,
      axisLabel: { formatter: '{value}%', fontSize: 11, color: '#64748b' },
      splitLine: { lineStyle: { color: '#e2e8f0', type: 'dashed' } },
    },
    series,
  };
}

/**
 * Biểu đồ Radar so sánh năng lực tiêu chí (toàn bộ lịch sử vs 5 lượt gần nhất).
 */
export function buildStudentCriterionRadarOption(
  records: AnalyticsRecordInput[],
  maxIndicators = 6,
): EChartsOption | null {
  const ordered = [...records].sort(
    (a, b) => Date.parse(a.createdAt || '') - Date.parse(b.createdAt || ''),
  );
  const allMap = new Map<string, { name: string; sum: number; max: number; count: number }>();

  for (const rec of ordered) {
    for (const c of rec.criteria) {
      if (!c.maxScore || c.maxScore <= 0) continue;
      const key = c.name.trim().toLowerCase();
      if (!key) continue;
      const entry = allMap.get(key) || { name: c.name.trim(), sum: 0, max: 0, count: 0 };
      entry.sum += c.score;
      entry.max += c.maxScore;
      entry.count += 1;
      allMap.set(key, entry);
    }
  }

  const top = Array.from(allMap.entries())
    .sort((a, b) => b[1].count - a[1].count)
    .slice(0, maxIndicators);

  if (top.length < 3) return null;

  const recentSlice = ordered.slice(-5);
  const recentMap = new Map<string, { sum: number; max: number }>();
  for (const rec of recentSlice) {
    for (const c of rec.criteria) {
      if (!c.maxScore || c.maxScore <= 0) continue;
      const key = c.name.trim().toLowerCase();
      const entry = recentMap.get(key) || { sum: 0, max: 0 };
      entry.sum += c.score;
      entry.max += c.maxScore;
      recentMap.set(key, entry);
    }
  }

  const indicators = top.map(([, meta]) => ({
    name: truncateLabel(meta.name, 16),
    max: 100,
  }));
  const overallValues = top.map(([, meta]) =>
    meta.max > 0 ? Math.round((meta.sum / meta.max) * 100) : 0,
  );
  const recentValues = top.map(([key], idx) => {
    const r = recentMap.get(key);
    return r && r.max > 0 ? Math.round((r.sum / r.max) * 100) : overallValues[idx];
  });

  return {
    tooltip: { trigger: 'item', confine: true },
    legend: {
      bottom: 0,
      textStyle: { fontSize: 11, color: '#475569' },
    },
    radar: {
      radius: '62%',
      center: ['50%', '46%'],
      indicator: indicators,
      axisName: { color: '#334155', fontSize: 11 },
      splitArea: { areaStyle: { color: ['#ffffff', '#f8fafc'] } },
    },
    series: [
      {
        type: 'radar',
        data: [
          {
            value: overallValues,
            name: 'Trung bình toàn bộ (%)',
            lineStyle: { color: '#94a3b8', width: 2, type: 'dashed' },
            itemStyle: { color: '#64748b' },
            areaStyle: { color: 'rgba(148, 163, 184, 0.16)' },
          },
          {
            value: recentValues,
            name: '5 lượt gần nhất (%)',
            lineStyle: { color: '#2563eb', width: 2.5 },
            itemStyle: { color: '#2563eb' },
            areaStyle: { color: 'rgba(37, 99, 235, 0.20)' },
          },
        ],
      },
    ],
  };
}

/**
 * Gom nhóm xu hướng luyện tập theo ngày (cho Instructor Analytics).
 */
export function buildClassTrendBuckets(records: AnalyticsRecordInput[]): TrendBucket[] {
  const dayMap = new Map<string, { scores: number[]; total: number }>();

  for (const rec of records) {
    const key = formatIsoDayKey(rec.createdAt);
    if (!key) continue;
    const entry = dayMap.get(key) || { scores: [], total: 0 };
    entry.total += 1;
    if (rec.score !== null && Number.isFinite(rec.score)) {
      entry.scores.push(rec.score);
    }
    dayMap.set(key, entry);
  }

  return Array.from(dayMap.entries())
    .sort((a, b) => a[0].localeCompare(b[0]))
    .slice(-14)
    .map(([key, entry]) => {
      const [, mm, dd] = key.split('-');
      const scored = entry.scores.length;
      const avgScore =
        scored > 0
          ? Math.round((entry.scores.reduce((s, v) => s + v, 0) / scored) * 10) / 10
          : 0;
      const passCount = entry.scores.filter((s) => s >= 5.0).length;
      const passRate = scored > 0 ? Math.round((passCount / scored) * 100) : 0;
      return {
        key,
        label: `${dd}/${mm}`,
        attempts: entry.total,
        avgScore,
        passRate,
      };
    });
}

/**
 * Biểu đồ kết hợp Cột (số lượt) + Đường (điểm trung bình lớp) theo thời gian.
 */
export function buildClassTrendOption(buckets: TrendBucket[]): EChartsOption | null {
  if (buckets.length === 0) return null;

  return {
    tooltip: {
      trigger: 'axis',
      confine: true,
    },
    legend: {
      bottom: 0,
      textStyle: { fontSize: 11, color: '#475569' },
    },
    grid: {
      top: 18,
      right: 46,
      bottom: 40,
      left: 42,
    },
    xAxis: {
      type: 'category',
      data: buckets.map((b) => b.label),
      axisLabel: { fontSize: 11, color: '#64748b' },
    },
    yAxis: [
      {
        type: 'value',
        name: 'Điểm TB',
        min: 0,
        max: 10,
        nameTextStyle: { fontSize: 11, color: '#64748b' },
        axisLabel: { fontSize: 11, color: '#64748b' },
        splitLine: { lineStyle: { color: '#e2e8f0', type: 'dashed' } },
      },
      {
        type: 'value',
        name: 'Số lượt',
        minInterval: 1,
        nameTextStyle: { fontSize: 11, color: '#64748b' },
        axisLabel: { fontSize: 11, color: '#64748b' },
        splitLine: { show: false },
      },
    ],
    series: [
      {
        name: 'Số lượt luyện tập',
        type: 'bar',
        yAxisIndex: 1,
        barMaxWidth: 28,
        itemStyle: {
          color: 'rgba(37, 99, 235, 0.22)',
          borderColor: '#3b82f6',
          borderWidth: 1,
          borderRadius: [4, 4, 0, 0],
        },
        data: buckets.map((b) => b.attempts),
      },
      {
        name: 'Điểm trung bình (/10)',
        type: 'line',
        yAxisIndex: 0,
        smooth: 0.25,
        symbol: 'circle',
        symbolSize: 7,
        lineStyle: { width: 2.5, color: '#0d9488' },
        itemStyle: { color: '#0d9488' },
        data: buckets.map((b) => b.avgScore),
      },
    ],
  };
}

/**
 * Biểu đồ cột phân bố dải điểm cho Instructor Analytics.
 */
export function buildScoreDistributionOption(
  buckets: { shortLabel: string; label: string; count: number; percent: number; colorTone: string }[],
): EChartsOption {
  const toneColors: Record<string, string> = {
    danger: '#ef4444',
    warning: '#f59e0b',
    info: '#3b82f6',
    success: '#16a34a',
  };

  return {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      confine: true,
      formatter: (params: unknown) => {
        const list = Array.isArray(params) ? params : [];
        const first = list[0] as { dataIndex?: number } | undefined;
        const b = first?.dataIndex !== undefined ? buckets[first.dataIndex] : undefined;
        if (!b) return '';
        return (
          `<div style="font-weight:600;margin-bottom:4px;">${escapeHtml(b.label)}</div>` +
          `<div>Số lượng: <strong>${b.count} lượt</strong> (${b.percent}%)</div>`
        );
      },
    },
    grid: {
      top: 22,
      right: 16,
      bottom: 30,
      left: 38,
    },
    xAxis: {
      type: 'category',
      data: buckets.map((b) => b.shortLabel),
      axisLabel: { fontSize: 11, color: '#475569' },
    },
    yAxis: {
      type: 'value',
      minInterval: 1,
      axisLabel: { fontSize: 11, color: '#64748b' },
      splitLine: { lineStyle: { color: '#e2e8f0', type: 'dashed' } },
    },
    series: [
      {
        name: 'Số lượt',
        type: 'bar',
        barMaxWidth: 44,
        label: {
          show: true,
          position: 'top',
          fontSize: 11,
          fontWeight: 600,
          color: '#334155',
          formatter: (params: unknown) => {
            const p = params as { dataIndex?: number };
            const b = p?.dataIndex !== undefined ? buckets[p.dataIndex] : undefined;
            return b ? `${b.count} (${b.percent}%)` : '';
          },
        },
        data: buckets.map((b) => ({
          value: b.count,
          itemStyle: {
            color: toneColors[b.colorTone] || '#2563eb',
            borderRadius: [6, 6, 0, 0],
          },
        })),
      },
    ],
  };
}
