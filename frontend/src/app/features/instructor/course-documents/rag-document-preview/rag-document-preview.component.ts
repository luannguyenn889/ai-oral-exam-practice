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

  @Input({ required: true }) fileName = '';
  @Output() textRequested = new EventEmitter<void>();
  @Input() loading = false;
  @Input() content = '';
  @Input() totalChars = 0;
  @Input() serverFileUrl = '';
  @Input() pdfPreviewUrl = '';
  @Input() highlightKind: 'excerpt' | 'evidence' = 'excerpt';
  @Input() highlightExcerpt = '';
  @Input() highlightTerms: string[] = [];
  @Input() pageStart?: number | null = null;
  @Input() pageEnd?: number | null = null;
  @Input() modalMode = false;
  @Output() closed = new EventEmitter<void>();

  @ViewChild('highlightTarget') highlightTarget?: ElementRef<HTMLElement>;
  @ViewChild('modalCloseBtn') modalCloseBtn?: ElementRef<HTMLButtonElement>;
  private lastFocusedElement: HTMLElement | null = null;

  @HostListener('document:keydown.escape')
  onEscapeKey(): void {
    if (this.modalMode) {
      this.closePreview();
    }
  }

  onModalKeydown(event: KeyboardEvent): void {
    if (this.modalMode) {
      trapFocusInDialog(event, event.currentTarget as HTMLElement | null);
    }
  }

  closePreview(): void {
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

  viewMode: 'pdf' | 'text' = 'pdf';
  resolvedPdfUrl = '';

  excerptSegments: DocumentExcerptSegments = {
    before: '',
    match: '',
    after: '',
    found: false,
  };
  matchedTermSegments: HighlightSegment[] = [];

  get isPdfDocument(): boolean {
    return (
      (isPdfSource(this.fileName) || isOfficePreviewSource(this.fileName)) &&
      this.resolvedPdfUrl !== ''
    );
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
      changes['loading']
    ) {
      this.recomputeHighlight();
    }
  }

  toggleViewMode(): void {
    if (!this.isPdfDocument) return;
    this.viewMode = this.viewMode === 'pdf' ? 'text' : 'pdf';
    if (this.viewMode === 'text') this.textRequested.emit();
    if (this.viewMode === 'text' && this.excerptSegments.found) {
      setTimeout(() => {
        this.highlightTarget?.nativeElement.scrollIntoView({
          behavior: 'smooth',
          block: 'center',
        });
      }, 60);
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
      if (this.viewMode === 'pdf') {
        this.viewMode = 'text';
      }
      return;
    }
    this.resolvedPdfUrl = url;
  }

  private recomputeHighlight(): void {
    if (this.loading || !this.content) {
      this.excerptSegments = { before: '', match: '', after: '', found: false };
      this.matchedTermSegments = [];
      return;
    }

    if (this.highlightExcerpt.trim()) {
      this.excerptSegments = locateChunkInDocument(this.content, this.highlightExcerpt);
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
