import { CommonModule } from '@angular/common';
import {
  AfterViewInit,
  Component,
  ElementRef,
  EventEmitter,
  HostListener,
  Input,
  OnChanges,
  OnDestroy,
  Output,
  SimpleChanges,
  ViewChild,
  inject,
} from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Subscription } from 'rxjs';
import * as pdfjsLib from 'pdfjs-dist';
import type {
  PDFDocumentLoadingTask,
  PDFDocumentProxy,
  PDFPageProxy,
  PDFWorker,
  RenderTask,
} from 'pdfjs-dist';
import type { OcrPageLayout } from '../../../../core/services/ai-rag.models';
import { AiRagService } from '../../../../core/services/ai-rag.service';
import {
  computeOcrHighlightBoxes,
  OcrMatchTier,
  PageTextIndex,
  PdfHighlightBox,
  PdfTextItemLike,
  buildPageTextIndex,
  computePdfHighlightBoxesFromIndex,
  findChunkRangesInPage,
} from '../../../../shared/utils/pdf-rag-highlight.util';

// zone.js thay thế Promise toàn cục bằng ZoneAwarePromise và có thể thiếu Promise.try / withResolvers
const globalPromise = Promise as unknown as {
  try?: <T, Args extends unknown[]>(fn: (...args: Args) => T | PromiseLike<T>, ...args: Args) => Promise<T>;
  withResolvers?: <T>() => {
    promise: Promise<T>;
    resolve: (value: T | PromiseLike<T>) => void;
    reject: (reason?: unknown) => void;
  };
};
if (typeof globalPromise.try !== 'function') {
  globalPromise.try = (fn, ...args) => new Promise((resolve) => resolve(fn(...args)));
}
if (typeof globalPromise.withResolvers !== 'function') {
  globalPromise.withResolvers = <T>() => {
    let resolve!: (value: T | PromiseLike<T>) => void;
    let reject!: (reason?: unknown) => void;
    const promise = new Promise<T>((res, rej) => {
      resolve = res;
      reject = rej;
    });
    return { promise, resolve, reject };
  };
}

const MAX_CANVAS_PIXELS = 12_000_000;
const MAX_CANVAS_DIM = 4096;
const PAGE_TEXT_CACHE_MAX = 20;
const RANGE_CHUNK_SIZE = 65_536;

@Component({
  selector: 'app-pdf-highlight-viewer',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './pdf-highlight-viewer.component.html',
  styleUrl: './pdf-highlight-viewer.component.css',
})
export class PdfHighlightViewerComponent implements AfterViewInit, OnChanges, OnDestroy {
  private readonly aiRagService = inject(AiRagService);

  @Input({ required: true }) pdfUrl = '';
  @Input() initialPage?: number | null = 1;
  @Input() hasVerifiedPageHint = true;
  @Input() textPositionRatio?: number | null = null;
  @Input() highlightKind: 'excerpt' | 'evidence' = 'excerpt';
  @Input() highlightExcerpt = '';
  @Input() highlightTerms: string[] = [];
  @Input() modalMode = false;
  @Input() isOfficeConversion = false;
  @Input() isFullscreen = false;
  @Input() useRangeStreaming = true;
  @Output() fullscreenToggle = new EventEmitter<void>();

  @ViewChild('pdfCanvas') pdfCanvasRef?: ElementRef<HTMLCanvasElement>;
  @ViewChild('scrollViewport') scrollViewportRef?: ElementRef<HTMLDivElement>;
  @ViewChild('firstHighlightEl') firstHighlightRef?: ElementRef<HTMLDivElement>;

  loadingDocument = false;
  renderingPage = false;
  loadError: string | null = null;
  loadErrorStatus: number | null = null;
  totalPages = 0;
  currentPage = 1;
  pageInput = 1;
  ragMatchedPage: number | null = null;
  scale = 1.25;
  fitWidthMode = false;
  highlightBoxes: PdfHighlightBox[] = [];
  excerptHighlightedOnPage = false;
  pageHasTextLayer = true;

  pageWidth = 0;
  pageHeight = 0;

  private pdfDoc: PDFDocumentProxy | null = null;
  private pdfWorker: PDFWorker | null = null;
  private rawWorker: Worker | null = null;
  private loadingTask: PDFDocumentLoadingTask | null = null;
  private renderTask: RenderTask | null = null;
  private fetchSub: Subscription | null = null;
  private loadSequence = 0;
  private renderSequence = 0;
  private ocrSub: Subscription | null = null;
  private locateSub: Subscription | null = null;
  private currentOcrLayout: OcrPageLayout | null = null;
  private readonly pageTextCache = new Map<number, PageTextIndex>();
  private readonly rangeMatchCache = new Map<string, Array<{ start: number; end: number }>>();
  private prefetchHandle: number | null = null;
  private prefetchUsesIdle = false;
  private resizeObserver: ResizeObserver | null = null;
  private resizeTimer: ReturnType<typeof setTimeout> | null = null;
  private lastUnscaledWidth = 0;

  ocrLoading = false;
  ocrError: string | null = null;
  highlightSource: 'none' | 'native' | 'ocr' = 'none';
  ocrMatchTier: OcrMatchTier = 'none';

  @HostListener('document:keydown', ['$event'])
  onKeydown(event: KeyboardEvent): void {
    if (this.loadingDocument || !this.pdfDoc) return;
    const target = event.target as HTMLElement | null;
    if (
      target &&
      (target.tagName === 'INPUT' ||
        target.tagName === 'TEXTAREA' ||
        target.tagName === 'SELECT' ||
        target.isContentEditable)
    ) {
      return;
    }
    if (event.ctrlKey || event.metaKey || event.altKey) return;

    if (event.key === 'ArrowLeft') {
      event.preventDefault();
      this.prevPage();
    } else if (event.key === 'ArrowRight') {
      event.preventDefault();
      this.nextPage();
    } else if (event.key === '+' || event.key === '=') {
      event.preventDefault();
      this.zoomIn();
    } else if (event.key === '-') {
      event.preventDefault();
      this.zoomOut();
    } else if (event.key === '0') {
      event.preventDefault();
      this.toggleFitWidth();
    }
  }

  ngAfterViewInit(): void {
    if (typeof ResizeObserver !== 'undefined' && this.scrollViewportRef?.nativeElement) {
      this.resizeObserver = new ResizeObserver(() => {
        if (!this.fitWidthMode || !this.pdfDoc || this.loadingDocument) return;
        if (this.resizeTimer) clearTimeout(this.resizeTimer);
        this.resizeTimer = setTimeout(() => {
          this.resizeTimer = null;
          if (this.fitWidthMode && this.lastUnscaledWidth > 0) {
            const nextScale = this.computeFitWidthScale(this.lastUnscaledWidth);
            if (Math.abs(nextScale - this.scale) >= 0.03) {
              this.scale = nextScale;
              void this.renderCurrentPage(false);
            }
          }
        }, 120);
      });
      this.resizeObserver.observe(this.scrollViewportRef.nativeElement);
    }
  }

  private resetHighlights(): number {
    this.ocrSub?.unsubscribe();
    this.ocrSub = null;
    this.ocrLoading = false;
    this.ocrError = null;
    this.ocrMatchTier = 'none';
    this.highlightSource = 'none';
    this.highlightBoxes = [];
    this.excerptHighlightedOnPage = false;
    return ++this.renderSequence;
  }

  private cancelPrefetch(): void {
    if (this.prefetchHandle === null) return;
    if (this.prefetchUsesIdle && typeof cancelIdleCallback === 'function') {
      cancelIdleCallback(this.prefetchHandle);
    } else {
      clearTimeout(this.prefetchHandle);
    }
    this.prefetchHandle = null;
    this.prefetchUsesIdle = false;
  }

  private scheduleNextPagePrefetch(seq: number, pageNum: number): void {
    this.cancelPrefetch();
    const nextPage = pageNum + 1;
    if (!this.pdfDoc || nextPage > this.totalPages) return;

    const runPrefetch = () => {
      this.prefetchHandle = null;
      this.prefetchUsesIdle = false;
      if (seq !== this.loadSequence || !this.pdfDoc) return;
      void this.pdfDoc.getPage(nextPage).catch(() => {
        // Bỏ qua lỗi prefetch nền
      });
    };

    if (typeof requestIdleCallback === 'function') {
      this.prefetchUsesIdle = true;
      this.prefetchHandle = requestIdleCallback(runPrefetch, { timeout: 600 });
    } else {
      this.prefetchUsesIdle = false;
      this.prefetchHandle = window.setTimeout(runPrefetch, 250);
    }
  }

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['pdfUrl']) {
      void this.loadPdfDocument();
      return;
    }
    if (
      (changes['initialPage'] || changes['highlightExcerpt'] || changes['highlightTerms'] || changes['highlightKind']) &&
      this.pdfDoc
    ) {
      if (changes['highlightExcerpt']) {
        this.rangeMatchCache.clear();
      }
      void this.jumpToRagPageAndRender();
    }
    if (changes['isFullscreen'] && this.fitWidthMode && this.pdfDoc && this.lastUnscaledWidth > 0) {
      setTimeout(() => {
        if (!this.fitWidthMode || !this.pdfDoc) return;
        const nextScale = this.computeFitWidthScale(this.lastUnscaledWidth);
        if (Math.abs(nextScale - this.scale) >= 0.03) {
          this.scale = nextScale;
          void this.renderCurrentPage(false);
        }
      }, 60);
    }
  }

  ngOnDestroy(): void {
    this.loadSequence += 1;
    this.cancelPrefetch();
    if (this.resizeTimer) {
      clearTimeout(this.resizeTimer);
      this.resizeTimer = null;
    }
    this.resizeObserver?.disconnect();
    this.resizeObserver = null;
    this.cleanupDocumentResources();
    this.terminatePdfWorker();
  }

  retryLoad(): void {
    void this.loadPdfDocument();
  }

  prevPage(): void {
    if (this.currentPage <= 1 || this.loadingDocument) return;
    void this.goToPage(this.currentPage - 1);
  }

  nextPage(): void {
    if (this.currentPage >= this.totalPages || this.loadingDocument) return;
    void this.goToPage(this.currentPage + 1);
  }

  jumpToPageInput(): void {
    const target = Math.max(1, Math.min(this.totalPages || 1, Math.floor(Number(this.pageInput) || 1)));
    void this.goToPage(target);
  }

  jumpToRagTarget(): void {
    const target = this.ragMatchedPage || this.clampPage(this.initialPage || 1);
    void this.goToPage(target, true);
  }

  zoomIn(): void {
    this.fitWidthMode = false;
    const next = Math.min(2.4, Math.round((this.scale + 0.15) * 100) / 100);
    if (next !== this.scale) {
      this.scale = next;
      void this.renderCurrentPage(false);
    }
  }

  zoomOut(): void {
    this.fitWidthMode = false;
    const next = Math.max(0.7, Math.round((this.scale - 0.15) * 100) / 100);
    if (next !== this.scale) {
      this.scale = next;
      void this.renderCurrentPage(false);
    }
  }

  toggleFitWidth(): void {
    this.fitWidthMode = !this.fitWidthMode;
    if (this.fitWidthMode && this.lastUnscaledWidth > 0) {
      const next = this.computeFitWidthScale(this.lastUnscaledWidth);
      if (Math.abs(next - this.scale) >= 0.02) {
        this.scale = next;
        void this.renderCurrentPage(false);
      }
    } else if (!this.fitWidthMode && Math.abs(this.scale - 1.25) >= 0.02) {
      this.scale = 1.25;
      void this.renderCurrentPage(false);
    }
  }

  get zoomPercent(): number {
    return Math.round(this.scale * 100);
  }

  get hasHighlightQuery(): boolean {
    return this.highlightExcerpt.trim().length > 0;
  }

  private computeFitWidthScale(unscaledWidth: number): number {
    const viewportEl = this.scrollViewportRef?.nativeElement;
    if (!viewportEl || unscaledWidth <= 0) return this.scale;
    const available = Math.max(240, viewportEl.clientWidth - 40);
    const computed = Math.round((available / unscaledWidth) * 100) / 100;
    return Math.max(0.7, Math.min(2.4, computed));
  }

  private clampPage(page: number): number {
    if (!this.totalPages) return Math.max(1, Math.floor(page || 1));
    return Math.max(1, Math.min(this.totalPages, Math.floor(page || 1)));
  }

  private stripHash(url: string): string {
    const idx = url.indexOf('#');
    return idx === -1 ? url : url.slice(0, idx);
  }

  private cleanupDocumentResources(): void {
    this.cancelPrefetch();
    this.resetHighlights();
    this.currentOcrLayout = null;
    this.pageTextCache.clear();
    this.rangeMatchCache.clear();
    this.lastUnscaledWidth = 0;
    if (this.fetchSub) {
      this.fetchSub.unsubscribe();
      this.fetchSub = null;
    }
    if (this.locateSub) {
      this.locateSub.unsubscribe();
      this.locateSub = null;
    }
    if (this.renderTask) {
      try {
        this.renderTask.cancel();
      } catch {
        // ignore cancel error
      }
      this.renderTask = null;
    }
    if (this.loadingTask) {
      try {
        void this.loadingTask.destroy();
      } catch {
        // ignore destroy error
      }
      this.loadingTask = null;
    }
    if (this.pdfDoc) {
      try {
        void this.pdfDoc.cleanup();
      } catch {
        // ignore cleanup error
      }
      this.pdfDoc = null;
    }
  }

  private terminatePdfWorker(): void {
    if (this.pdfWorker) {
      try {
        this.pdfWorker.destroy();
      } catch {
        // ignore worker destroy error
      }
      this.pdfWorker = null;
    }
    if (this.rawWorker) {
      try {
        this.rawWorker.terminate();
      } catch {
        // ignore terminate error
      }
      this.rawWorker = null;
    }
  }

  private getOrCreatePdfWorker(): PDFWorker | undefined {
    if (typeof Worker === 'undefined') {
      return undefined;
    }
    if (this.pdfWorker && !this.pdfWorker.destroyed) {
      return this.pdfWorker;
    }
    this.terminatePdfWorker();
    const rawWorker = new Worker(new URL('./pdf.worker', import.meta.url), {
      type: 'module',
    });
    this.rawWorker = rawWorker;
    const worker = new pdfjsLib.PDFWorker({
      port: rawWorker as unknown as null,
    });
    this.pdfWorker = worker;
    return worker;
  }

  private extractErrorStatus(err: unknown): number | null {
    if (!err || typeof err !== 'object') return null;
    const rec = err as { status?: unknown; code?: unknown };
    if (typeof rec.status === 'number') return rec.status;
    if (typeof rec.code === 'number') return rec.code;
    return null;
  }

  private formatLoadError(err: unknown, status: number | null): string {
    if (status === 503) {
      return 'Máy chủ đang chuyển đổi một tài liệu khác sang PDF. Vui lòng thử lại sau vài giây hoặc chuyển sang tab Văn bản.';
    }
    if (status === 501) {
      return 'Máy chủ chưa cài LibreOffice để dựng bản gốc PDF. Vui lòng xem ở chế độ Văn bản.';
    }
    if (status === 401) {
      return 'Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.';
    }
    if (status === 403) {
      return 'Bạn không có quyền xem tài liệu này.';
    }
    if (status === 404) {
      return 'Không tìm thấy tài liệu trên máy chủ.';
    }
    const rec = err as { error?: { detail?: string }; message?: string } | null;
    return (
      rec?.error?.detail ||
      rec?.message ||
      'Không thể tải hoặc giải mã tệp PDF từ AI Service.'
    );
  }

  protected createPdfDocumentTask(
    params: Parameters<typeof pdfjsLib.getDocument>[0],
  ): PDFDocumentLoadingTask {
    return pdfjsLib.getDocument(params);
  }

  private async openPdfViaRangeUrl(cleanUrl: string, pdfAssetBase: string): Promise<PDFDocumentProxy> {
    const worker = this.getOrCreatePdfWorker();
    const httpHeaders = this.aiRagService.getAuthHeaders();
    const task = this.createPdfDocumentTask({
      url: cleanUrl,
      ...(Object.keys(httpHeaders).length > 0 ? { httpHeaders } : {}),
      rangeChunkSize: RANGE_CHUNK_SIZE,
      disableAutoFetch: true,
      disableStream: false,
      wasmUrl: `${pdfAssetBase}wasm/`,
      cMapUrl: `${pdfAssetBase}cmaps/`,
      cMapPacked: true,
      standardFontDataUrl: `${pdfAssetBase}standard_fonts/`,
      ...(worker ? { worker } : {}),
    });
    this.loadingTask = task;
    return await task.promise;
  }

  private async openPdfViaBinary(cleanUrl: string, pdfAssetBase: string, seq: number): Promise<PDFDocumentProxy | null> {
    const pdfBuffer = await new Promise<ArrayBuffer>((resolve, reject) => {
      this.fetchSub = this.aiRagService.fetchPdfBinary(cleanUrl).subscribe({
        next: (buf) => resolve(buf),
        error: (err) => reject(err),
      });
    });
    this.fetchSub = null;
    if (seq !== this.loadSequence) return null;

    const worker = this.getOrCreatePdfWorker();
    // Không cần .slice(0) vì không giữ bản sao ArrayBuffer trong pdfBinaryCache
    const task = this.createPdfDocumentTask({
      data: new Uint8Array(pdfBuffer),
      wasmUrl: `${pdfAssetBase}wasm/`,
      cMapUrl: `${pdfAssetBase}cmaps/`,
      cMapPacked: true,
      standardFontDataUrl: `${pdfAssetBase}standard_fonts/`,
      ...(worker ? { worker } : {}),
    });
    this.loadingTask = task;
    return await task.promise;
  }

  private async loadPdfDocument(): Promise<void> {
    const seq = ++this.loadSequence;
    this.cleanupDocumentResources();

    const cleanUrl = this.stripHash((this.pdfUrl || '').trim());
    if (!cleanUrl) {
      this.loadingDocument = false;
      this.loadError = 'Không có đường dẫn tài liệu PDF hợp lệ.';
      this.loadErrorStatus = null;
      return;
    }

    this.loadingDocument = true;
    this.loadError = null;
    this.loadErrorStatus = null;
    this.totalPages = 0;
    this.highlightBoxes = [];
    this.excerptHighlightedOnPage = false;
    this.ragMatchedPage = null;

    const baseUri = typeof document !== 'undefined' ? document.baseURI : '';
    const pdfAssetBase = baseUri ? new URL('assets/pdfjs/', baseUri).toString() : '/assets/pdfjs/';

    try {
      let doc: PDFDocumentProxy | null = null;
      const canTryRange = this.useRangeStreaming && typeof fetch === 'function';

      if (canTryRange) {
        try {
          doc = await this.openPdfViaRangeUrl(cleanUrl, pdfAssetBase);
        } catch (rangeErr: unknown) {
          if (seq !== this.loadSequence) return;
          const status = this.extractErrorStatus(rangeErr);
          if (status !== null && [401, 403, 404, 501, 503].includes(status)) {
            throw rangeErr;
          }
          // Fallback an toàn về tải binary 1 lần nếu môi trường/proxy không hỗ trợ Range Request
          if (this.loadingTask) {
            try {
              void this.loadingTask.destroy();
            } catch {
              // ignore
            }
            this.loadingTask = null;
          }
          doc = await this.openPdfViaBinary(cleanUrl, pdfAssetBase, seq);
        }
      } else {
        doc = await this.openPdfViaBinary(cleanUrl, pdfAssetBase, seq);
      }

      if (!doc || seq !== this.loadSequence) {
        if (doc) void doc.cleanup();
        return;
      }

      this.pdfDoc = doc;
      this.totalPages = doc.numPages;
      this.loadingDocument = false;
      await this.jumpToRagPageAndRender(seq);
    } catch (err: unknown) {
      if (seq !== this.loadSequence) return;
      this.loadingDocument = false;
      const status = this.extractErrorStatus(err);
      this.loadErrorStatus = status;
      this.loadError = this.formatLoadError(err, status);
    }
  }

  private async getOrBuildPageTextIndex(
    pageNum: number,
    page?: PDFPageProxy,
  ): Promise<PageTextIndex | null> {
    const cached = this.pageTextCache.get(pageNum);
    if (cached) {
      this.pageTextCache.delete(pageNum);
      this.pageTextCache.set(pageNum, cached);
      return cached;
    }
    if (!this.pdfDoc) return null;
    const targetPage = page ?? (await this.pdfDoc.getPage(pageNum));
    const content = await targetPage.getTextContent();
    const index = buildPageTextIndex(content.items as PdfTextItemLike[]);
    this.pageTextCache.set(pageNum, index);
    if (this.pageTextCache.size > PAGE_TEXT_CACHE_MAX) {
      const oldest = this.pageTextCache.keys().next().value;
      if (oldest !== undefined) this.pageTextCache.delete(oldest);
    }
    return index;
  }

  private getOrFindChunkRanges(pageNum: number, pageText: string): Array<{ start: number; end: number }> {
    const key = `${pageNum}::${this.highlightExcerpt}`;
    const cached = this.rangeMatchCache.get(key);
    if (cached) return cached;
    const ranges = findChunkRangesInPage(pageText, this.highlightExcerpt);
    this.rangeMatchCache.set(key, ranges);
    return ranges;
  }

  private async locatePageOnServer(seq: number): Promise<number | null> {
    const locateUrl = this.aiRagService.deriveLocatePdfPageUrl(this.pdfUrl);
    if (!locateUrl || !this.hasHighlightQuery) return null;
    this.locateSub?.unsubscribe();
    this.locateSub = null;
    try {
      const res = await new Promise<{ found: boolean; page: number | null }>((resolve, reject) => {
        this.locateSub = this.aiRagService
          .locatePdfPage(locateUrl, this.highlightExcerpt, this.textPositionRatio)
          .subscribe({
            next: (r) => resolve(r),
            error: (e) => reject(e),
          });
      });
      this.locateSub = null;
      if (seq !== this.loadSequence) return null;
      if (res.found && res.page && res.page >= 1) {
        return this.clampPage(res.page);
      }
    } catch {
      this.locateSub = null;
    }
    return null;
  }

  private async jumpToRagPageAndRender(seq = this.loadSequence): Promise<void> {
    if (!this.pdfDoc) return;
    const jump = this.resetHighlights();
    this.ragMatchedPage = null;
    let basePage = this.clampPage(this.initialPage || 1);
    let targetPage = basePage;

    if (this.hasHighlightQuery) {
      // Nếu tài liệu (như DOCX) không có số trang cố định trước khi convert, dò nhanh đúng trang trên bản PDF cache ở server
      if (!this.hasVerifiedPageHint) {
        const located = await this.locatePageOnServer(seq);
        if (seq !== this.loadSequence || jump !== this.renderSequence || !this.pdfDoc) return;
        if (located !== null) {
          basePage = located;
          targetPage = located;
          this.ragMatchedPage = located;
        } else if (
          this.textPositionRatio !== null &&
          this.textPositionRatio !== undefined &&
          this.totalPages > 1
        ) {
          basePage = this.clampPage(Math.round(this.textPositionRatio * this.totalPages) || 1);
          targetPage = basePage;
        }
      }

      if (this.ragMatchedPage === null) {
        const candidates = [basePage, basePage + 1, basePage - 1, basePage + 2, basePage - 2]
          .filter((p, idx, arr) => p >= 1 && p <= this.totalPages && arr.indexOf(p) === idx);

        for (const candidatePage of candidates) {
          if (seq !== this.loadSequence || !this.pdfDoc) return;
          try {
            const index = await this.getOrBuildPageTextIndex(candidatePage);
            if (jump !== this.renderSequence || !index) return;
            if (candidatePage === basePage && !index.hasText) break;
            const ranges = this.getOrFindChunkRanges(candidatePage, index.pageText);
            if (ranges.length > 0) {
              targetPage = candidatePage;
              this.ragMatchedPage = candidatePage;
              break;
            }
          } catch {
            // Bỏ qua nếu không đọc được text trang ứng viên
          }
        }
      }
    }

    if (jump !== this.renderSequence) return;
    if (this.ragMatchedPage === null && this.hasHighlightQuery && this.hasVerifiedPageHint) {
      this.ragMatchedPage = targetPage;
    }
    await this.goToPage(targetPage, true, seq);
  }

  private async goToPage(
    pageNum: number,
    scrollToHighlight = false,
    seq = this.loadSequence,
  ): Promise<void> {
    if (!this.pdfDoc || seq !== this.loadSequence) return;
    this.currentPage = this.clampPage(pageNum);
    this.pageInput = this.currentPage;
    await this.renderCurrentPage(scrollToHighlight, seq);
  }

  private computeSafeCanvasDpr(viewportWidth: number, viewportHeight: number): number {
    const rawDpr = Math.min(window.devicePixelRatio || 1, 2);
    const areaScale = Math.sqrt(MAX_CANVAS_PIXELS / Math.max(1, viewportWidth * viewportHeight));
    const dimScale = MAX_CANVAS_DIM / Math.max(1, viewportWidth, viewportHeight);
    return Math.max(0.75, Math.min(rawDpr, areaScale, dimScale));
  }

  private async renderCurrentPage(
    scrollToHighlight: boolean,
    seq = this.loadSequence,
  ): Promise<void> {
    if (!this.pdfDoc || seq !== this.loadSequence) return;
    this.cancelPrefetch();
    const render = this.resetHighlights();
    if (this.currentOcrLayout?.page !== this.currentPage) this.currentOcrLayout = null;
    this.renderingPage = true;

    if (this.renderTask) {
      const prevTask = this.renderTask;
      this.renderTask = null;
      try {
        prevTask.cancel();
        await prevTask.promise;
      } catch {
        // Bỏ qua RenderingCancelledException trước khi vẽ tiếp lên cùng canvas
      }
      if (render !== this.renderSequence || seq !== this.loadSequence || !this.pdfDoc) return;
    }

    try {
      const page = await this.pdfDoc.getPage(this.currentPage);
      if (render !== this.renderSequence) return;

      const unscaledViewport = page.getViewport({ scale: 1 });
      this.lastUnscaledWidth = unscaledViewport.width;
      if (this.fitWidthMode) {
        this.scale = this.computeFitWidthScale(unscaledViewport.width);
      }

      const viewport = page.getViewport({ scale: this.scale });
      this.pageWidth = Math.round(viewport.width);
      this.pageHeight = Math.round(viewport.height);

      // Chờ 1 tick để Angular cập nhật kích thước canvas wrapper nếu mới mount
      await new Promise((resolve) => setTimeout(resolve, 0));
      if (render !== this.renderSequence) return;

      const canvas = this.pdfCanvasRef?.nativeElement;
      if (!canvas) {
        this.renderingPage = false;
        return;
      }

      const dpr = this.computeSafeCanvasDpr(viewport.width, viewport.height);
      canvas.width = Math.floor(viewport.width * dpr);
      canvas.height = Math.floor(viewport.height * dpr);
      canvas.style.width = `${this.pageWidth}px`;
      canvas.style.height = `${this.pageHeight}px`;

      const ctx = canvas.getContext('2d');
      if (!ctx) {
        this.renderingPage = false;
        return;
      }

      const task = page.render({
        canvas,
        canvasContext: ctx,
        viewport,
        transform: dpr !== 1 ? [dpr, 0, 0, dpr, 0, 0] : undefined,
      });
      this.renderTask = task;

      const needHighlight = this.hasHighlightQuery;
      let textIndex: PageTextIndex | null = null;
      if (needHighlight) {
        const [resolvedIndex] = await Promise.all([
          this.getOrBuildPageTextIndex(this.currentPage, page),
          task.promise,
        ]);
        textIndex = resolvedIndex;
      } else {
        await task.promise;
      }

      if (render !== this.renderSequence) return;
      this.renderTask = null;

      if (needHighlight && textIndex) {
        this.pageHasTextLayer = textIndex.hasText;
        if (textIndex.hasText) {
          const cachedRanges = this.getOrFindChunkRanges(this.currentPage, textIndex.pageText);
          const res = computePdfHighlightBoxesFromIndex(
            textIndex,
            viewport,
            (m1, m2) => pdfjsLib.Util.transform(m1, m2),
            this.highlightExcerpt,
            this.highlightTerms,
            cachedRanges,
          );
          this.highlightSource = 'native';
          this.highlightBoxes = res.boxes.map((box) =>
            box.kind === 'excerpt' ? { ...box, kind: this.highlightKind } : box,
          );
          this.excerptHighlightedOnPage = res.excerptFound;
          if (res.excerptFound && this.ragMatchedPage === null) {
            this.ragMatchedPage = this.currentPage;
          }
        }
      } else {
        this.pageHasTextLayer = true;
      }

      this.renderingPage = false;
      if (needHighlight && !this.pageHasTextLayer) {
        this.renderOcrHighlights(page.pageNumber, viewport, scrollToHighlight, render);
      } else {
        this.scrollAfterRender(scrollToHighlight, render);
      }
      this.scheduleNextPagePrefetch(seq, this.currentPage);
    } catch (err: any) {
      if (err?.name === 'RenderingCancelledException' || render !== this.renderSequence) {
        return;
      }
      this.renderingPage = false;
    }
  }

  private renderOcrHighlights(
    page: number,
    viewport: { width: number; height: number; rotation: number },
    scroll: boolean,
    render: number,
  ): void {
    this.highlightSource = 'ocr';
    this.scrollAfterRender(false, render);
    const apply = (layout: OcrPageLayout) => {
      if (render !== this.renderSequence || layout.page !== this.currentPage) return;
      this.currentOcrLayout = layout;
      this.ocrLoading = false;
      const result = computeOcrHighlightBoxes(
        layout,
        viewport,
        this.highlightExcerpt,
        this.highlightTerms,
        this.highlightKind,
      );
      this.highlightBoxes = result.boxes;
      this.ocrMatchTier = result.matchTier;
      this.excerptHighlightedOnPage = result.boxes.some((box) => box.kind !== 'term');
      if (scroll && result.boxes.length) this.scrollAfterRender(true, render);
    };
    if (this.currentOcrLayout) return apply(this.currentOcrLayout);
    const url = this.aiRagService.deriveOcrLayoutUrl(this.pdfUrl);
    if (!url) return;
    this.ocrLoading = true;
    this.ocrSub = this.aiRagService.getDocumentOcrLayout(url, page).subscribe({
      next: apply,
      error: () => {
        if (render !== this.renderSequence) return;
        this.ocrLoading = false;
        this.ocrError = 'Không thể đọc bản scan. Hãy thử xem văn bản thuần.';
      },
    });
  }

  private scrollAfterRender(scroll: boolean, render: number): void {
    if (scroll && this.highlightBoxes.length) {
      setTimeout(() => {
        if (render !== this.renderSequence) return;
        this.firstHighlightRef?.nativeElement.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }, 60);
    } else if (this.scrollViewportRef?.nativeElement) {
      this.scrollViewportRef.nativeElement.scrollTop = 0;
    }
  }
}
