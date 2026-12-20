import { CommonModule } from '@angular/common';
import {
  Component,
  ElementRef,
  EventEmitter,
  HostListener,
  Input,
  inject,
  OnChanges,
  OnDestroy,
  Output,
  SimpleChanges,
  ViewChild,
} from '@angular/core';
import {
  DocumentExcerptSegments,
  HighlightSegment,
  isOfficePreviewSource,
  isPdfSource,
  isPptxSource,
  locateChunkInDocument,
  splitRagHighlightSegments,
} from '../../../../shared/utils/rag-highlight.util';
import { restoreFocusElement, trapFocusInDialog } from '../../../../shared/utils/modal-a11y.util';
import { PdfHighlightViewerComponent } from '../pdf-highlight-viewer/pdf-highlight-viewer.component';
import { AiRagService } from '../../../../core/services/ai-rag.service';

@Component({
  selector: 'app-rag-document-preview',
  standalone: true,
  imports: [CommonModule, PdfHighlightViewerComponent],
  templateUrl: './rag-document-preview.component.html',
  styleUrl: './rag-document-preview.component.css',
})
export class RagDocumentPreviewComponent implements OnChanges, OnDestroy {
  private readonly aiRagService = inject(AiRagService);

  openDocument(event: MouseEvent, url: string): void {
    this.aiRagService.openDocument(event, url);
  }

  downloadDocument(event: MouseEvent, url: string): void {
    this.aiRagService.downloadDocument(event, url, this.fileName);
  }

  @Input({ required: true }) fileName = '';
  @Output() textRequested = new EventEmitter<void>();
  @Output() pdfRequested = new EventEmitter<void>();
  @Input() loading = false;
  @Input() textError: string | null = null;
  @Input() content = '';
  @Input() totalChars = 0;
  @Input() serverFileUrl = '';
  @Input() pdfPreviewUrl = '';
  @Input() pdfPreviewAvailable = false;
  @Input() pdfPreviewCached = false;
  @Input() highlightKind: 'excerpt' | 'evidence' = 'excerpt';
  @Input() highlightExcerpt = '';
  @Input() highlightTerms: string[] = [];
  @Input() pageStart?: number | null = null;
  @Input() pageEnd?: number | null = null;
  @Input() startOffset?: number | null = null;
  @Input() endOffset?: number | null = null;
  @Input() modalMode = false;
  @Output() closed = new EventEmitter<void>();

  @ViewChild('highlightTarget') highlightTarget?: ElementRef<HTMLElement>;
  @ViewChild('modalCloseBtn') modalCloseBtn?: ElementRef<HTMLButtonElement>;
  private lastFocusedElement: HTMLElement | null = null;

  viewMode: 'pdf' | 'text' = 'pdf';
  resolvedPdfUrl = '';
  isFullscreen = false;

  // Cửa sổ hiển thị văn bản cho tài liệu cực lớn (VD: 2 triệu ký tự) tránh đơ DOM
  private readonly textWindowStep = 24_000;
  private textWindowBeforeLimit = 18_000;
  private textWindowAfterLimit = 18_000;
  private fullTextLimit = 60_000;

  excerptSegments: DocumentExcerptSegments = {
    before: '',
    match: '',
    after: '',
    found: false,
  };
  matchedTermSegments: HighlightSegment[] = [];

  @HostListener('document:keydown.escape')
  onEscapeKey(): void {
    if (this.isFullscreen) {
      this.isFullscreen = false;
      return;
    }
    if (this.modalMode) {
      this.closePreview();
    }
  }

  onModalKeydown(event: KeyboardEvent): void {
    if (this.modalMode || this.isFullscreen) {
      trapFocusInDialog(event, event.currentTarget as HTMLElement | null);
    }
  }

  toggleFullscreen(): void {
    this.isFullscreen = !this.isFullscreen;
  }

  closePreview(): void {
    this.isFullscreen = false;
    const toRestore = this.lastFocusedElement;
    this.lastFocusedElement = null;
    this.closed.emit();
    if (this.modalMode) {
      restoreFocusElement(toRestore);
    }
  }

  ngOnDestroy(): void {
    if (this.modalMode && this.lastFocusedElement) {
      const toRestore = this.lastFocusedElement;
      this.lastFocusedElement = null;
      restoreFocusElement(toRestore);
    }
  }

  get isPdfDocument(): boolean {
    return (
      (isPdfSource(this.fileName) || isOfficePreviewSource(this.fileName)) &&
      this.resolvedPdfUrl !== ''
    );
  }

  get isOfficeDocument(): boolean {
    return isOfficePreviewSource(this.fileName);
  }

  get canViewPdf(): boolean {
    if (this.isPdfDocument) return true;
    return this.isOfficeDocument && this.pdfPreviewAvailable;
  }

  get effectivePdfInitialPage(): number {
    if (isPdfSource(this.fileName) || isPptxSource(this.fileName)) {
      return this.pageStart ?? 1;
    }
    return 1;
  }

  get hasVerifiedPageHint(): boolean {
    return (
      (isPdfSource(this.fileName) || isPptxSource(this.fileName)) &&
      this.pageStart !== null &&
      this.pageStart !== undefined &&
      this.pageStart >= 1
    );
  }

  get textPositionRatio(): number | null {
    if (this.excerptSegments.found && this.content.length > 0) {
      return Math.max(0, Math.min(1, this.excerptSegments.before.length / this.content.length));
    }
    if (
      this.startOffset !== null &&
      this.startOffset !== undefined &&
      this.totalChars > 0
    ) {
      return Math.max(0, Math.min(1, this.startOffset / this.totalChars));
    }
    return null;
  }

  get visibleBeforeText(): string {
    const before = this.excerptSegments.before;
    if (before.length <= this.textWindowBeforeLimit) return before;
    const sliced = before.slice(before.length - this.textWindowBeforeLimit);
    const firstNewline = sliced.indexOf('\n');
    return firstNewline > 0 && firstNewline < 400 ? sliced.slice(firstNewline + 1) : sliced;
  }

  get hasHiddenBeforeText(): boolean {
    return this.excerptSegments.found && this.excerptSegments.before.length > this.textWindowBeforeLimit;
  }

  get visibleAfterText(): string {
    const after = this.excerptSegments.after;
    if (after.length <= this.textWindowAfterLimit) return after;
    const sliced = after.slice(0, this.textWindowAfterLimit);
    const lastNewline = sliced.lastIndexOf('\n');
    return lastNewline > sliced.length - 400 ? sliced.slice(0, lastNewline) : sliced;
  }

  get hasHiddenAfterText(): boolean {
    return this.excerptSegments.found && this.excerptSegments.after.length > this.textWindowAfterLimit;
  }

  get visibleFullText(): string {
    if (this.content.length <= this.fullTextLimit) return this.content;
    return this.content.slice(0, this.fullTextLimit);
  }

  get hasHiddenFullText(): boolean {
    return !this.excerptSegments.found && this.content.length > this.fullTextLimit;
  }

  expandTextBefore(): void {
    this.textWindowBeforeLimit += this.textWindowStep;
  }

  expandTextAfter(): void {
    this.textWindowAfterLimit += this.textWindowStep;
  }

  expandFullText(): void {
    this.fullTextLimit += this.textWindowStep * 2;
  }

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['modalMode'] && this.modalMode) {
      this.lastFocusedElement = document.activeElement as HTMLElement | null;
      setTimeout(() => this.modalCloseBtn?.nativeElement.focus(), 0);
    } else if (changes['fileName'] && this.modalMode && !this.lastFocusedElement) {
      this.lastFocusedElement = document.activeElement as HTMLElement | null;
      setTimeout(() => this.modalCloseBtn?.nativeElement.focus(), 0);
    }
    const hadPdfUrl = this.resolvedPdfUrl !== '';
    if (
      changes['fileName'] ||
      changes['serverFileUrl'] ||
      changes['pdfPreviewUrl'] ||
      changes['pageStart']
    ) {
      this.updateResolvedPdfUrl();
    }
    const becamePdfAvailable = !hadPdfUrl && this.resolvedPdfUrl !== '';
    if (
      changes['fileName'] ||
      changes['highlightExcerpt'] ||
      changes['serverFileUrl'] ||
      becamePdfAvailable
    ) {
      this.viewMode = this.isPdfDocument ? 'pdf' : 'text';
    }
    if (
      changes['content'] ||
      changes['highlightExcerpt'] ||
      changes['highlightTerms'] ||
      changes['startOffset'] ||
      changes['endOffset'] ||
      changes['loading']
    ) {
      this.recomputeHighlight();
    }
  }

  selectViewMode(mode: 'pdf' | 'text'): void {
    if (mode === 'pdf') {
      if (!this.canViewPdf) return;
      if (!this.resolvedPdfUrl) {
        this.pdfRequested.emit();
      }
      this.viewMode = 'pdf';
      return;
    }
    this.viewMode = 'text';
    this.textRequested.emit();
    if (this.excerptSegments.found) {
      setTimeout(() => {
        this.highlightTarget?.nativeElement.scrollIntoView({
          behavior: 'smooth',
          block: 'center',
        });
      }, 60);
    }
  }

  toggleViewMode(): void {
    if (!this.canViewPdf) return;
    this.selectViewMode(this.viewMode === 'pdf' ? 'text' : 'pdf');
  }

  scrollToTextHighlight(): void {
    if (this.excerptSegments.found) {
      this.highlightTarget?.nativeElement.scrollIntoView({
        behavior: 'smooth',
        block: 'center',
      });
    }
  }

  private updateResolvedPdfUrl(): void {
    const explicitPdf = (this.pdfPreviewUrl || '').trim();
    const fallbackPdf = isPdfSource(this.fileName) ? (this.serverFileUrl || '').trim() : '';
    const url = explicitPdf || fallbackPdf;
    if (
      !url ||
      (!isPdfSource(this.fileName) && !isOfficePreviewSource(this.fileName)) ||
      (!url.startsWith('http://') && !url.startsWith('https://') && !url.startsWith('/'))
    ) {
      this.resolvedPdfUrl = '';
      if (this.viewMode === 'pdf' && !this.pdfPreviewAvailable) {
        this.viewMode = 'text';
      }
      return;
    }
    this.resolvedPdfUrl = url;
  }

  private recomputeHighlight(): void {
    this.textWindowBeforeLimit = 18_000;
    this.textWindowAfterLimit = 18_000;
    this.fullTextLimit = 60_000;
    if (this.loading || !this.content) {
      this.excerptSegments = { before: '', match: '', after: '', found: false };
      this.matchedTermSegments = [];
      return;
    }

    if (this.highlightExcerpt.trim()) {
      const offsetHint =
        this.startOffset !== null &&
        this.startOffset !== undefined &&
        this.endOffset !== null &&
        this.endOffset !== undefined
          ? { start: this.startOffset, end: this.endOffset }
          : undefined;
      this.excerptSegments = locateChunkInDocument(
        this.content,
        this.highlightExcerpt,
        offsetHint,
      );
      this.matchedTermSegments = this.excerptSegments.found
        ? splitRagHighlightSegments(this.excerptSegments.match, this.highlightTerms)
        : [];
      if (this.excerptSegments.found && this.viewMode === 'text') {
        setTimeout(() => {
          this.highlightTarget?.nativeElement.scrollIntoView({
            behavior: 'smooth',
            block: 'center',
          });
        }, 60);
      }
      return;
    }

    this.excerptSegments = { before: this.content, match: '', after: '', found: false };
    this.matchedTermSegments = [];
  }
}
