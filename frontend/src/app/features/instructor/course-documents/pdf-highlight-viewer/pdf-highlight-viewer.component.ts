import { CommonModule } from '@angular/common';
import {
  Component,
  ElementRef,
  Input,
  OnChanges,
  OnDestroy,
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
  PDFWorker,
  RenderTask,
} from 'pdfjs-dist';
import type { OcrPageLayout } from '../../../../core/services/ai-rag.models';
import { AiRagService } from '../../../../core/services/ai-rag.service';
import {
  computeOcrHighlightBoxes,
  OcrMatchTier,
  PdfHighlightBox,
  PdfTextItemLike,
  buildPageTextIndex,
  computePdfHighlightBoxes,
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

@Component({
  selector: 'app-pdf-highlight-viewer',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './pdf-highlight-viewer.component.html',
  styleUrl: './pdf-highlight-viewer.component.css',
})
export class PdfHighlightViewerComponent implements OnChanges, OnDestroy {
  private readonly aiRagService = inject(AiRagService);

  @Input({ required: true }) pdfUrl = '';
  @Input() initialPage?: number | null = 1;
  @Input() highlightKind: 'excerpt' | 'evidence' = 'excerpt';
  @Input() highlightExcerpt = '';
  @Input() highlightTerms: string[] = [];
  @Input() modalMode = false;

  @ViewChild('pdfCanvas') pdfCanvasRef?: ElementRef<HTMLCanvasElement>;
  @ViewChild('scrollViewport') scrollViewportRef?: ElementRef<HTMLDivElement>;
  @ViewChild('firstHighlightEl') firstHighlightRef?: ElementRef<HTMLDivElement>;

  loadingDocument = false;
  renderingPage = false;
  loadError: string | null = null;
  totalPages = 0;
  currentPage = 1;
  pageInput = 1;
  ragMatchedPage: number | null = null;
  scale = 1.25;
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
  private currentOcrLayout: OcrPageLayout | null = null;
  ocrLoading = false;
  ocrError: string | null = null;
  highlightSource: 'none' | 'native' | 'ocr' = 'none';
  ocrMatchTier: OcrMatchTier = 'none';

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

  private hasText(items: PdfTextItemLike[]): boolean {
    return items.reduce((sum, item) => sum + (item.str?.trim().length || 0), 0) >= 15;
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
      void this.jumpToRagPageAndRender();
    }
  }

  ngOnDestroy(): void {
    this.loadSequence += 1;
    this.cleanupPdfResources();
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
    const next = Math.min(2.4, Math.round((this.scale + 0.15) * 100) / 100);
    if (next !== this.scale) {
      this.scale = next;
      void this.renderCurrentPage(false);
    }
  }

  zoomOut(): void {
    const next = Math.max(0.7, Math.round((this.scale - 0.15) * 100) / 100);
    if (next !== this.scale) {
      this.scale = next;
      void this.renderCurrentPage(false);
    }
  }

  get zoomPercent(): number {
    return Math.round(this.scale * 100);
  }

  private clampPage(page: number): number {
    if (!this.totalPages) return Math.max(1, Math.floor(page || 1));
    return Math.max(1, Math.min(this.totalPages, Math.floor(page || 1)));
  }

  private stripHash(url: string): string {
    const idx = url.indexOf('#');
    return idx === -1 ? url : url.slice(0, idx);
  }

  private cleanupPdfResources(): void {
    this.resetHighlights();
    this.currentOcrLayout = null;
    if (this.fetchSub) {
      this.fetchSub.unsubscribe();
      this.fetchSub = null;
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

  private createPdfWorker(): PDFWorker | undefined {
    if (typeof Worker === 'undefined') {
      return undefined;
    }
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

  private async loadPdfDocument(): Promise<void> {
    const seq = ++this.loadSequence;
    this.cleanupPdfResources();

    const cleanUrl = this.stripHash((this.pdfUrl || '').trim());
    if (!cleanUrl) {
      this.loadingDocument = false;
      this.loadError = 'Không có đường dẫn tài liệu PDF hợp lệ.';
      return;
    }

    this.loadingDocument = true;
    this.loadError = null;
    this.totalPages = 0;
    this.highlightBoxes = [];
    this.excerptHighlightedOnPage = false;
    this.ragMatchedPage = null;

    try {
      const pdfBuffer = await new Promise<ArrayBuffer>((resolve, reject) => {
        this.fetchSub = this.aiRagService.fetchPdfBinary(cleanUrl).subscribe({
          next: (buf) => resolve(buf),
          error: (err) => reject(err),
        });
      });
      this.fetchSub = null;
      if (seq !== this.loadSequence) return;

      const baseUri = typeof document !== 'undefined' ? document.baseURI : '';
      const pdfAssetBase = baseUri ? new URL('assets/pdfjs/', baseUri).toString() : '/assets/pdfjs/';
      const worker = this.createPdfWorker();
      const task = pdfjsLib.getDocument({
        data: new Uint8Array(pdfBuffer.slice(0)),
        wasmUrl: `${pdfAssetBase}wasm/`,
        cMapUrl: `${pdfAssetBase}cmaps/`,
        cMapPacked: true,
        standardFontDataUrl: `${pdfAssetBase}standard_fonts/`,
        ...(worker ? { worker } : {}),
      });
      this.loadingTask = task;
      const doc = await task.promise;
      if (seq !== this.loadSequence) {
        void doc.cleanup();
        void task.destroy();
        return;
      }
      this.pdfDoc = doc;
      this.totalPages = doc.numPages;
      this.loadingDocument = false;
      await this.jumpToRagPageAndRender(seq);
    } catch (err: any) {
      if (seq !== this.loadSequence) return;
      this.loadingDocument = false;
      this.loadError =
        err?.error?.detail ||
        err?.message ||
        'Không thể tải hoặc giải mã tệp PDF từ AI Service.';
    }
  }

  private async jumpToRagPageAndRender(seq = this.loadSequence): Promise<void> {
    if (!this.pdfDoc) return;
    const jump = this.resetHighlights();
    const basePage = this.clampPage(this.initialPage || 1);
    let targetPage = basePage;

    if (this.highlightExcerpt.trim()) {
      const candidates = [basePage, basePage + 1, basePage - 1, basePage + 2, basePage - 2]
        .filter((p, idx, arr) => p >= 1 && p <= this.totalPages && arr.indexOf(p) === idx);

      for (const candidatePage of candidates) {
        if (seq !== this.loadSequence || !this.pdfDoc) return;
        try {
          const page = await this.pdfDoc.getPage(candidatePage);
          const content = await page.getTextContent();
          if (jump !== this.renderSequence) return;
          if (candidatePage === basePage && !this.hasText(content.items as PdfTextItemLike[])) break;
          const { pageText } = buildPageTextIndex(content.items as PdfTextItemLike[]);
          if (findChunkRangesInPage(pageText, this.highlightExcerpt).length > 0) {
            targetPage = candidatePage;
            this.ragMatchedPage = candidatePage;
            break;
          }
        } catch {
          // Bỏ qua nếu không đọc được text trang ứng viên
        }
      }
    }

    if (jump !== this.renderSequence) return;
    if (this.ragMatchedPage === null) {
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

  private async renderCurrentPage(
    scrollToHighlight: boolean,
    seq = this.loadSequence,
  ): Promise<void> {
    if (!this.pdfDoc || seq !== this.loadSequence) return;
    const render = this.resetHighlights();
    if (this.currentOcrLayout?.page !== this.currentPage) this.currentOcrLayout = null;
    this.renderingPage = true;

    if (this.renderTask) {
      try {
        this.renderTask.cancel();
      } catch {
        // ignore cancel error
      }
      this.renderTask = null;
    }

    try {
      const page = await this.pdfDoc.getPage(this.currentPage);
      if (render !== this.renderSequence) return;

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

      const dpr = Math.min(window.devicePixelRatio || 1, 2);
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

      const [textContent] = await Promise.all([page.getTextContent(), task.promise]);
      if (render !== this.renderSequence) return;
      this.renderTask = null;

      const textItems = textContent.items as PdfTextItemLike[];
      this.pageHasTextLayer = this.hasText(textItems);

      if (this.highlightExcerpt.trim() && this.pageHasTextLayer) {
        const res = computePdfHighlightBoxes(
          textItems,
          viewport,
          (m1, m2) => pdfjsLib.Util.transform(m1, m2),
          this.highlightExcerpt,
          this.highlightTerms,
        );
        this.highlightSource = 'native';
        this.highlightBoxes = res.boxes.map(box => box.kind === 'excerpt'
          ? { ...box, kind: this.highlightKind } : box);
        this.excerptHighlightedOnPage = res.excerptFound;
        if (res.excerptFound && this.ragMatchedPage === null) {
          this.ragMatchedPage = this.currentPage;
        }
      }
      this.renderingPage = false;
      if (!this.pageHasTextLayer && this.highlightExcerpt.trim()) {
        this.renderOcrHighlights(page.pageNumber, viewport, scrollToHighlight, render);
      } else {
        this.scrollAfterRender(scrollToHighlight, render);
      }
    } catch (err: any) {
      if (err?.name === 'RenderingCancelledException' || render !== this.renderSequence) {
        return;
      }
      this.renderingPage = false;
    }
  }

  private renderOcrHighlights(page: number, viewport: { width: number; height: number; rotation: number },
    scroll: boolean, render: number): void {
    this.highlightSource = 'ocr';
    this.scrollAfterRender(false, render);
    const apply = (layout: OcrPageLayout) => {
      if (render !== this.renderSequence || layout.page !== this.currentPage) return;
      this.currentOcrLayout = layout;
      this.ocrLoading = false;
      const result = computeOcrHighlightBoxes(layout, viewport, this.highlightExcerpt, this.highlightTerms, this.highlightKind);
      this.highlightBoxes = result.boxes;
      this.ocrMatchTier = result.matchTier;
      this.excerptHighlightedOnPage = result.boxes.some(box => box.kind !== 'term');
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
