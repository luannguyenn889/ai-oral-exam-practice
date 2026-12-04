import { CommonModule } from '@angular/common';
import { Component, EventEmitter, Input, Output } from '@angular/core';
import { MaeBucket, MaeScorePair } from '../../../../shared/models';

@Component({
  selector: 'app-mae-charts',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="mae-charts-grid">
      <!-- Biểu đồ phân tán: Điểm AI vs Điểm Giảng viên -->
      <section class="mae-chart-card">
        <div class="mae-chart-card__head">
          <div>
            <h3>Tương quan Điểm AI vs Điểm Giảng viên</h3>
            <p>Đường chéo nét đứt là chuẩn tuyệt đối (y = x), vùng xanh là ngưỡng đồng thuận ±1.0đ</p>
          </div>
          <span class="mae-chart-badge">{{ pairs.length }} cặp điểm</span>
        </div>

        @if (pairs.length === 0) {
          <div class="mae-chart-empty">
            Chưa có bài chấm đối chiếu nào để vẽ biểu đồ tương quan.
          </div>
        } @else {
          <div class="mae-scatter-wrap">
            <svg viewBox="0 0 360 250" class="mae-scatter-svg" role="img" aria-label="Biểu đồ tương quan điểm AI và Giảng viên">
              <!-- Lưới tọa độ -->
              @for (tick of ticks; track tick) {
                <line
                  [attr.x1]="padL"
                  [attr.x2]="padL + plotW"
                  [attr.y1]="toY(tick)"
                  [attr.y2]="toY(tick)"
                  class="grid-line"
                />
                <line
                  [attr.x1]="toX(tick)"
                  [attr.x2]="toX(tick)"
                  [attr.y1]="padT"
                  [attr.y2]="padT + plotH"
                  class="grid-line"
                />
                <text [attr.x]="padL - 8" [attr.y]="toY(tick) + 4" class="axis-tick" text-anchor="end">
                  {{ tick }}
                </text>
                <text [attr.x]="toX(tick)" [attr.y]="padT + plotH + 16" class="axis-tick" text-anchor="middle">
                  {{ tick }}
                </text>
              }

              <!-- Dải đồng thuận ±1.0 điểm -->
              <polygon [attr.points]="toleranceBandPoints" class="tolerance-band" />

              <!-- Đường chuẩn y = x -->
              <line
                [attr.x1]="toX(0)"
                [attr.y1]="toY(0)"
                [attr.x2]="toX(10)"
                [attr.y2]="toY(10)"
                class="diagonal-line"
              />

              <!-- Trục X / Y -->
              <line [attr.x1]="padL" [attr.y1]="padT + plotH" [attr.x2]="padL + plotW" [attr.y2]="padT + plotH" class="axis-line" />
              <line [attr.x1]="padL" [attr.y1]="padT" [attr.x2]="padL" [attr.y2]="padT + plotH" class="axis-line" />

              <text [attr.x]="padL + plotW / 2" [attr.y]="245" class="axis-label" text-anchor="middle">
                Điểm Giảng viên (0 – 10)
              </text>
              <text
                x="14"
                [attr.y]="padT + plotH / 2"
                class="axis-label"
                text-anchor="middle"
                [attr.transform]="'rotate(-90, 14, ' + (padT + plotH / 2) + ')'"
              >
                Điểm AI (0 – 10)
              </text>

              <!-- Các điểm dữ liệu -->
              @for (p of pairs; track p.recordId) {
                <circle
                  [attr.cx]="toX(p.instructorScore)"
                  [attr.cy]="toY(p.aiScore)"
                  r="5.5"
                  [attr.class]="'scatter-dot ' + getDotClass(p.absDiff)"
                  (click)="selectPair.emit(p.recordId)"
                >
                  <title>{{ p.studentName }} ({{ p.courseCode }}) — GV: {{ p.instructorScore }} | AI: {{ p.aiScore }} | Lệch: {{ p.absDiff }}</title>
                </circle>
              }
            </svg>
          </div>
          <div class="mae-scatter-legend">
            <span><i class="dot dot--ok"></i> Lệch ≤ 0.5đ</span>
            <span><i class="dot dot--good"></i> 0.5 – 1.0đ</span>
            <span><i class="dot dot--warn"></i> 1.0 – 2.0đ</span>
            <span><i class="dot dot--bad"></i> &gt; 2.0đ (Click điểm để xem bài)</span>
          </div>
        }
      </section>

      <!-- Biểu đồ phân bố khoảng sai lệch -->
      <section class="mae-chart-card">
        <div class="mae-chart-card__head">
          <div>
            <h3>Phân bố độ lệch tuyệt đối |AI − GV|</h3>
            <p>Tỷ lệ số bài rơi vào từng ngưỡng sai số điểm</p>
          </div>
        </div>

        <div class="mae-dist-list">
          @for (b of distribution; track b.label; let idx = $index) {
            <div class="mae-dist-row">
              <div class="mae-dist-row__meta">
                <span class="mae-dist-label">{{ b.label }}</span>
                <span class="mae-dist-val">{{ b.count }} bài ({{ b.percent }}%)</span>
              </div>
              <div class="mae-dist-track">
                <div
                  class="mae-dist-fill"
                  [class.mae-dist-fill--0]="idx === 0"
                  [class.mae-dist-fill--1]="idx === 1"
                  [class.mae-dist-fill--2]="idx === 2"
                  [class.mae-dist-fill--3]="idx === 3"
                  [style.width.%]="b.percent"
                ></div>
              </div>
            </div>
          }
        </div>
      </section>
    </div>
  `,
  styles: [
    `
      .mae-charts-grid {
        display: grid;
        grid-template-columns: 1.25fr 1fr;
        gap: 16px;
        margin-bottom: 18px;
      }
      @media (max-width: 960px) {
        .mae-charts-grid {
          grid-template-columns: 1fr;
        }
      }
      .mae-chart-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 16px;
      }
      .mae-chart-card__head {
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        gap: 12px;
        margin-bottom: 12px;
      }
      .mae-chart-card__head h3 {
        margin: 0;
        font-size: 0.95rem;
        font-weight: 700;
        color: #0f172a;
      }
      .mae-chart-card__head p {
        margin: 2px 0 0;
        font-size: 0.78rem;
        color: #64748b;
      }
      .mae-chart-badge {
        flex-shrink: 0;
        font-size: 0.75rem;
        font-weight: 600;
        color: #1d4ed8;
        background: #eff6ff;
        border: 1px solid #bfdbfe;
        padding: 2px 9px;
        border-radius: 999px;
      }
      .mae-chart-empty {
        padding: 36px 16px;
        text-align: center;
        color: #64748b;
        font-size: 0.85rem;
        background: #f8fafc;
        border-radius: 8px;
      }
      .mae-scatter-wrap {
        width: 100%;
      }
      .mae-scatter-svg {
        width: 100%;
        height: auto;
        display: block;
      }
      .grid-line {
        stroke: #e2e8f0;
        stroke-width: 1;
      }
      .axis-line {
        stroke: #94a3b8;
        stroke-width: 1.5;
      }
      .diagonal-line {
        stroke: #2563eb;
        stroke-width: 1.4;
        stroke-dasharray: 5 4;
      }
      .tolerance-band {
        fill: rgba(34, 197, 94, 0.11);
      }
      .axis-tick {
        font-size: 10px;
        fill: #64748b;
      }
      .axis-label {
        font-size: 10.5px;
        font-weight: 600;
        fill: #334155;
      }
      .scatter-dot {
        cursor: pointer;
        stroke: #ffffff;
        stroke-width: 1.4;
        transition: r 120ms ease;
      }
      .scatter-dot:hover {
        r: 7.5;
      }
      .scatter-dot--ok {
        fill: #16a34a;
      }
      .scatter-dot--good {
        fill: #0284c7;
      }
      .scatter-dot--warn {
        fill: #d97706;
      }
      .scatter-dot--bad {
        fill: #dc2626;
      }
      .mae-scatter-legend {
        display: flex;
        flex-wrap: wrap;
        gap: 12px;
        margin-top: 8px;
        font-size: 0.74rem;
        color: #475569;
      }
      .mae-scatter-legend span {
        display: inline-flex;
        align-items: center;
        gap: 5px;
      }
      .dot {
        width: 9px;
        height: 9px;
        border-radius: 50%;
        display: inline-block;
      }
      .dot--ok {
        background: #16a34a;
      }
      .dot--good {
        background: #0284c7;
      }
      .dot--warn {
        background: #d97706;
      }
      .dot--bad {
        background: #dc2626;
      }
      .mae-dist-list {
        display: flex;
        flex-direction: column;
        gap: 14px;
        margin-top: 10px;
      }
      .mae-dist-row__meta {
        display: flex;
        justify-content: space-between;
        font-size: 0.82rem;
        margin-bottom: 5px;
      }
      .mae-dist-label {
        font-weight: 600;
        color: #1e293b;
      }
      .mae-dist-val {
        color: #475569;
        font-variant-numeric: tabular-nums;
      }
      .mae-dist-track {
        height: 11px;
        background: #f1f5f9;
        border-radius: 999px;
        overflow: hidden;
      }
      .mae-dist-fill {
        height: 100%;
        border-radius: 999px;
        transition: width 260ms ease;
      }
      .mae-dist-fill--0 {
        background: #16a34a;
      }
      .mae-dist-fill--1 {
        background: #0284c7;
      }
      .mae-dist-fill--2 {
        background: #f59e0b;
      }
      .mae-dist-fill--3 {
        background: #dc2626;
      }
    `,
  ],
})
export class MaeChartsComponent {
  @Input() pairs: MaeScorePair[] = [];
  @Input() distribution: MaeBucket[] = [];
  @Output() selectPair = new EventEmitter<string>();

  readonly padL = 44;
  readonly padT = 16;
  readonly plotW = 296;
  readonly plotH = 190;
  readonly ticks = [0, 2, 4, 6, 8, 10];

  toX(score: number): number {
    const clamped = Math.max(0, Math.min(10, score));
    return this.padL + (clamped / 10) * this.plotW;
  }

  toY(score: number): number {
    const clamped = Math.max(0, Math.min(10, score));
    return this.padT + this.plotH - (clamped / 10) * this.plotH;
  }

  get toleranceBandPoints(): string {
    const pts: Array<[number, number]> = [
      [0, 1],
      [9, 10],
      [10, 10],
      [10, 9],
      [1, 0],
      [0, 0],
    ];
    return pts.map(([x, y]) => `${this.toX(x)},${this.toY(y)}`).join(' ');
  }

  getDotClass(absDiff: number): string {
    if (absDiff <= 0.5) return 'scatter-dot--ok';
    if (absDiff <= 1.0) return 'scatter-dot--good';
    if (absDiff <= 2.0) return 'scatter-dot--warn';
    return 'scatter-dot--bad';
  }
}
