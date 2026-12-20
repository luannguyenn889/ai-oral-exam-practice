import { CommonModule } from '@angular/common';
import { Component, EventEmitter, Input, OnChanges, Output } from '@angular/core';
import type { ECElementEvent } from 'echarts/core';
import { MaeBucket, MaeScorePair } from '../../../../shared/models';
import {
  EchartsBoxComponent,
  EChartsOption,
} from '../../../../shared/components/echarts-box/echarts-box.component';

function escapeHtml(text: string): string {
  return String(text || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

@Component({
  selector: 'app-mae-charts',
  standalone: true,
  imports: [CommonModule, EchartsBoxComponent],
  template: `
    <div class="mae-charts-grid">
      <section class="mae-chart-card">
        <div class="mae-chart-card__head">
          <div>
            <h3>Tương quan điểm AI và Giảng viên</h3>
            <p>Đường nét đứt là chuẩn khớp tuyệt đối (y = x). Nhấp vào điểm để mở nhanh bài làm.</p>
          </div>
          <span class="mae-chart-badge">{{ pairs.length }} cặp điểm</span>
        </div>

        @if (pairs.length === 0 || !scatterOption) {
          <div class="mae-chart-empty">
            Chưa có bài chấm đối chiếu nào để vẽ biểu đồ tương quan.
          </div>
        } @else {
          <app-echarts-box
            [option]="scatterOption"
            height="255px"
            ariaLabel="Biểu đồ phân tán tương quan điểm AI và Giảng viên"
            (chartClick)="onScatterClick($event)"
          />
          <div class="mae-scatter-legend">
            <span><i class="dot dot--ok"></i> Lệch ≤ 0,5đ</span>
            <span><i class="dot dot--good"></i> 0,5 – 1,0đ</span>
            <span><i class="dot dot--warn"></i> 1,0 – 2,0đ</span>
            <span><i class="dot dot--bad"></i> &gt; 2,0đ</span>
          </div>
        }
      </section>

      <section class="mae-chart-card">
        <div class="mae-chart-card__head">
          <div>
            <h3>Phân bố độ lệch tuyệt đối |AI − GV|</h3>
            <p>Số lượng và tỷ lệ bài rơi vào từng ngưỡng sai số điểm</p>
          </div>
        </div>

        @if (distribution.length === 0 || !distributionOption) {
          <div class="mae-chart-empty">Chưa có dữ liệu phân bố sai lệch.</div>
        } @else {
          <app-echarts-box
            [option]="distributionOption"
            height="255px"
            ariaLabel="Biểu đồ cột phân bố độ lệch tuyệt đối giữa điểm AI và Giảng viên"
          />
        }
      </section>
    </div>
  `,
  styles: [
    `
      .mae-charts-grid {
        display: grid;
        grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr);
        gap: 16px;
        margin-bottom: 16px;
      }
      @media (max-width: 960px) {
        .mae-charts-grid {
          grid-template-columns: 1fr;
        }
      }
      .mae-chart-card {
        background: var(--color-surface);
        border: 1px solid var(--color-border-subtle);
        border-radius: var(--radius-lg);
        padding: 14px 16px;
      }
      .mae-chart-card__head {
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        gap: 12px;
        margin-bottom: 10px;
      }
      .mae-chart-card__head h3 {
        margin: 0;
        font-size: 0.92rem;
        font-weight: 700;
        color: var(--color-text-strong);
      }
      .mae-chart-card__head p {
        margin: 2px 0 0;
        font-size: 0.76rem;
        color: var(--color-text-secondary);
      }
      .mae-chart-badge {
        flex-shrink: 0;
        font-size: 0.72rem;
        font-weight: 700;
        color: var(--color-primary-hover);
        background: var(--color-primary-subtle);
        border: 1px solid var(--color-primary-border-subtle);
        padding: 2px 9px;
        border-radius: var(--radius-full);
      }
      .mae-chart-empty {
        padding: 36px 16px;
        text-align: center;
        color: var(--color-text-muted);
        font-size: 0.85rem;
        background: var(--color-surface-subtle);
        border: 1px dashed var(--color-border-strong);
        border-radius: var(--radius-md);
      }
      .mae-scatter-legend {
        display: flex;
        flex-wrap: wrap;
        gap: 12px;
        margin-top: 6px;
        font-size: 0.74rem;
        color: var(--color-text-secondary);
      }
      .mae-scatter-legend span {
        display: inline-flex;
        align-items: center;
        gap: 5px;
      }
      .dot {
        display: inline-block;
        width: 9px;
        height: 9px;
        border-radius: 50%;
      }
      .dot--ok { background: #16a34a; }
      .dot--good { background: #2563eb; }
      .dot--warn { background: #d97706; }
      .dot--bad { background: #dc2626; }
    `,
  ],
})
export class MaeChartsComponent implements OnChanges {
  @Input() pairs: MaeScorePair[] = [];
  @Input() distribution: MaeBucket[] = [];
  @Output() selectPair = new EventEmitter<string>();

  scatterOption: EChartsOption | null = null;
  distributionOption: EChartsOption | null = null;

  ngOnChanges(): void {
    this.scatterOption = this.pairs.length > 0 ? this.buildScatterOption() : null;
    this.distributionOption = this.distribution.length > 0 ? this.buildDistributionOption() : null;
  }

  onScatterClick(event: ECElementEvent): void {
    const data = event?.data as { recordId?: string } | undefined;
    if (data?.recordId) {
      this.selectPair.emit(data.recordId);
    }
  }

  private getDotColor(absDiff: number): string {
    if (absDiff <= 0.5) return '#16a34a';
    if (absDiff <= 1.0) return '#2563eb';
    if (absDiff <= 2.0) return '#d97706';
    return '#dc2626';
  }

  private buildScatterOption(): EChartsOption {
    const points = this.pairs.map((p) => ({
      value: [p.instructorScore, p.aiScore],
      recordId: p.recordId,
      pair: p,
      itemStyle: {
        color: this.getDotColor(p.absDiff),
        borderColor: '#ffffff',
        borderWidth: 1.5,
      },
    }));

    return {
      tooltip: {
        trigger: 'item',
        confine: true,
        formatter: (params: unknown) => {
          const item = (params as { data?: { pair?: MaeScorePair } })?.data?.pair;
          if (!item) return '';
          return (
            `<div style="font-weight:700;margin-bottom:4px;">${escapeHtml(item.studentName)} (${escapeHtml(item.courseCode)})</div>` +
            `<div style="font-size:11px;color:#64748b;margin-bottom:4px;">${escapeHtml(item.questionTitle.slice(0, 60))}</div>` +
            `<div>Giảng viên: <strong>${item.instructorScore.toFixed(2)}đ</strong> · AI: <strong>${item.aiScore.toFixed(2)}đ</strong></div>` +
            `<div>Độ lệch |AI − GV|: <strong>${item.absDiff.toFixed(2)}đ</strong></div>`
          );
        },
      },
      grid: { top: 16, right: 18, bottom: 38, left: 44 },
      xAxis: {
        type: 'value',
        name: 'Điểm Giảng viên',
        nameLocation: 'middle',
        nameGap: 24,
        min: 0,
        max: 10,
        interval: 2,
        nameTextStyle: { fontSize: 11, color: '#475569', fontWeight: 600 },
        axisLabel: { fontSize: 11, color: '#64748b' },
        splitLine: { lineStyle: { color: '#e2e8f0', type: 'dashed' } },
      },
      yAxis: {
        type: 'value',
        name: 'Điểm AI',
        min: 0,
        max: 10,
        interval: 2,
        nameTextStyle: { fontSize: 11, color: '#475569', fontWeight: 600 },
        axisLabel: { fontSize: 11, color: '#64748b' },
        splitLine: { lineStyle: { color: '#e2e8f0', type: 'dashed' } },
      },
      series: [
        {
          name: 'Đường chuẩn y = x',
          type: 'line',
          symbol: 'none',
          silent: true,
          lineStyle: { color: '#94a3b8', width: 1.5, type: 'dashed' },
          data: [
            [0, 0],
            [10, 10],
          ],
        },
        {
          name: 'Biên đồng thuận +1đ',
          type: 'line',
          symbol: 'none',
          silent: true,
          lineStyle: { color: 'rgba(22, 163, 74, 0.35)', width: 1, type: 'dotted' },
          data: [
            [0, 1],
            [9, 10],
          ],
        },
        {
          name: 'Biên đồng thuận -1đ',
          type: 'line',
          symbol: 'none',
          silent: true,
          lineStyle: { color: 'rgba(22, 163, 74, 0.35)', width: 1, type: 'dotted' },
          data: [
            [1, 0],
            [10, 9],
          ],
        },
        {
          name: 'Cặp điểm AI - GV',
          type: 'scatter',
          symbolSize: 11,
          cursor: 'pointer',
          emphasis: { scale: 1.35 },
          data: points,
        },
      ],
    };
  }

  private buildDistributionOption(): EChartsOption {
    const colors = ['#16a34a', '#2563eb', '#d97706', '#dc2626'];
    return {
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        confine: true,
        formatter: (params: unknown) => {
          const first = Array.isArray(params) ? (params[0] as { dataIndex?: number }) : undefined;
          const b = first?.dataIndex !== undefined ? this.distribution[first.dataIndex] : undefined;
          if (!b) return '';
          return (
            `<div style="font-weight:700;margin-bottom:4px;">${escapeHtml(b.label)}</div>` +
            `<div>Số bài: <strong>${b.count} bài</strong> (${b.percent}%)</div>`
          );
        },
      },
      grid: { top: 24, right: 16, bottom: 32, left: 36 },
      xAxis: {
        type: 'category',
        data: this.distribution.map((b) => b.label),
        axisLabel: { fontSize: 11, color: '#475569', interval: 0 },
      },
      yAxis: {
        type: 'value',
        minInterval: 1,
        axisLabel: { fontSize: 11, color: '#64748b' },
        splitLine: { lineStyle: { color: '#e2e8f0', type: 'dashed' } },
      },
      series: [
        {
          name: 'Số bài',
          type: 'bar',
          barMaxWidth: 42,
          label: {
            show: true,
            position: 'top',
            fontSize: 11,
            fontWeight: 600,
            color: '#334155',
            formatter: (params: unknown) => {
              const p = params as { dataIndex?: number };
              const b = p?.dataIndex !== undefined ? this.distribution[p.dataIndex] : undefined;
              return b ? `${b.count} (${b.percent}%)` : '';
            },
          },
          data: this.distribution.map((b, idx) => ({
            value: b.count,
            itemStyle: {
              color: colors[idx % colors.length],
              borderRadius: [6, 6, 0, 0],
            },
          })),
        },
      ],
    };
  }
}
