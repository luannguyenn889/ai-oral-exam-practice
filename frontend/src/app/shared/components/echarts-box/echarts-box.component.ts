import { CommonModule } from '@angular/common';
import {
  AfterViewInit,
  Component,
  ElementRef,
  EventEmitter,
  Input,
  NgZone,
  OnChanges,
  OnDestroy,
  Output,
  SimpleChanges,
  ViewChild,
  inject,
} from '@angular/core';
import * as echarts from 'echarts/core';
import { BarChart, HeatmapChart, LineChart, RadarChart, ScatterChart } from 'echarts/charts';
import {
  DataZoomComponent,
  GridComponent,
  LegendComponent,
  MarkAreaComponent,
  MarkLineComponent,
  RadarComponent,
  TooltipComponent,
  VisualMapComponent,
} from 'echarts/components';
import { CanvasRenderer } from 'echarts/renderers';
import type { ECElementEvent, EChartsCoreOption } from 'echarts/core';

echarts.use([
  LineChart,
  BarChart,
  HeatmapChart,
  RadarChart,
  ScatterChart,
  GridComponent,
  TooltipComponent,
  LegendComponent,
  VisualMapComponent,
  RadarComponent,
  DataZoomComponent,
  MarkLineComponent,
  MarkAreaComponent,
  CanvasRenderer,
]);

export type EChartsOption = EChartsCoreOption;

@Component({
  selector: 'app-echarts-box',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div
      #chartHost
      class="echarts-box__canvas"
      [style.height]="height"
      role="img"
      [attr.aria-label]="ariaLabel"
    ></div>
  `,
  styles: [
    `
      :host {
        display: block;
        width: 100%;
        min-width: 0;
      }

      .echarts-box__canvas {
        width: 100%;
        min-height: 180px;
      }
    `,
  ],
})
export class EchartsBoxComponent implements AfterViewInit, OnChanges, OnDestroy {
  private ngZone = inject(NgZone);

  @ViewChild('chartHost', { static: true }) chartHostRef!: ElementRef<HTMLDivElement>;

  @Input() option: EChartsOption | null = null;
  @Input() height = '280px';
  @Input() ariaLabel = 'Biểu đồ phân tích dữ liệu';
  @Output() chartClick = new EventEmitter<ECElementEvent>();

  private chart: echarts.ECharts | null = null;
  private resizeObserver: ResizeObserver | null = null;

  ngAfterViewInit(): void {
    this.initChart();
  }

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['option'] && this.chart) {
      this.applyOption();
    }
    if (changes['height'] && this.chart) {
      queueMicrotask(() => this.chart?.resize());
    }
  }

  ngOnDestroy(): void {
    this.resizeObserver?.disconnect();
    this.resizeObserver = null;
    if (this.chart) {
      this.chart.dispose();
      this.chart = null;
    }
  }

  private initChart(): void {
    const el = this.chartHostRef?.nativeElement;
    if (!el || typeof window === 'undefined') return;

    this.ngZone.runOutsideAngular(() => {
      this.chart = echarts.init(el);
      this.chart.on('click', (params) => {
        this.ngZone.run(() => this.chartClick.emit(params as ECElementEvent));
      });
      this.applyOption();

      if (typeof ResizeObserver !== 'undefined') {
        this.resizeObserver = new ResizeObserver(() => {
          this.chart?.resize();
        });
        this.resizeObserver.observe(el);
      }
    });
  }

  private applyOption(): void {
    if (!this.chart || !this.option) return;
    this.chart.setOption(this.option, { notMerge: true, lazyUpdate: true });
  }
}
