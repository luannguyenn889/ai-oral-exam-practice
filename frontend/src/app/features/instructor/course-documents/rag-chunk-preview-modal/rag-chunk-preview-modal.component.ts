import { CommonModule } from '@angular/common';
import {
  Component,
  EventEmitter,
  Input,
  OnChanges,
  OnDestroy,
  Output,
  SimpleChanges,
  inject,
} from '@angular/core';
import { Subscription } from 'rxjs';
import { AiRagService } from '../../../../core/services/ai-rag.service';
import { ToastService } from '../../../../core/services/toast.service';
import { RagChunkResult } from '../../../../shared/models';
import {
  isPdfSource,
  isPptxSource,
  locateChunkInDocument,
} from '../../../../shared/utils/rag-highlight.util';
import { RagDocumentPreviewComponent } from '../rag-document-preview/rag-document-preview.component';

@Component({
  selector: 'app-rag-chunk-preview-modal',
  standalone: true,
  imports: [CommonModule, RagDocumentPreviewComponent],
  template: `
    @if (chunk) {
      <app-rag-document-preview
        [modalMode]="true"
        [fileName]="chunk.source"
        [loading]="loading"
        [textError]="textError"
        [content]="content"
        [totalChars]="totalChars"
        [serverFileUrl]="serverFileUrl"
        [pdfPreviewUrl]="pdfPreviewUrl"
        [pdfPreviewAvailable]="pdfPreviewAvailable"
        [pdfPreviewCached]="pdfPreviewCached"
        [highlightKind]="highlightKind"
        [highlightExcerpt]="chunk.text"
        [highlightTerms]="chunk.matchedTerms || []"
        [pageStart]="chunk.pageStart ?? null"
        [pageEnd]="chunk.pageEnd ?? null"
        [startOffset]="chunk.startOffset ?? null"
        [endOffset]="chunk.endOffset ?? null"
        (textRequested)="requestText()"
        (pdfRequested)="requestPdf()"
        (closed)="closed.emit()"
      />
    }
  `,
})
export class RagChunkPreviewModalComponent implements OnChanges, OnDestroy {
  private readonly aiRagService = inject(AiRagService);
  private readonly toast = inject(ToastService);

  @Input() highlightKind: 'excerpt' | 'evidence' = 'excerpt';
  @Input() courseCode = '';
  @Input() chunk: RagChunkResult | null = null;
  @Output() closed = new EventEmitter<void>();

  loading = false;
  textError: string | null = null;
  content = '';
  totalChars = 0;
  pdfPreviewUrl = '';
  pdfPreviewAvailable = false;
  pdfPreviewCached = false;

  private textSub: Subscription | null = null;

  get serverFileUrl(): string {
    if (!this.chunk || !this.courseCode) return '';
    return this.aiRagService.getChunkDocumentUrl(this.courseCode, this.chunk);
  }

  ngOnChanges(changes: SimpleChanges): void {
    if ((changes['chunk'] || changes['courseCode']) && this.chunk && this.courseCode) {
      this.loadPreview(this.chunk);
    } else if (!this.chunk) {
      this.cancelTextRequest();
      this.loading = false;
      this.textError = null;
      this.content = '';
      this.totalChars = 0;
      this.pdfPreviewUrl = '';
      this.pdfPreviewAvailable = false;
      this.pdfPreviewCached = false;
    }
  }

  ngOnDestroy(): void {
    this.cancelTextRequest();
  }

  private cancelTextRequest(): void {
    this.textSub?.unsubscribe();
    this.textSub = null;
  }

  private resolvePageForPdfPreview(targetChunk: RagChunkResult): number | null {
    // Chỉ dùng pageStart cho PDF và PPTX (số slide trùng số trang PDF); DOCX không có số trang cố định trước khi convert.
    if (isPdfSource(targetChunk.source) || isPptxSource(targetChunk.source)) {
      return targetChunk.pageStart ?? null;
    }
    return null;
  }

  private loadPreview(targetChunk: RagChunkResult): void {
    this.cancelTextRequest();
    this.loading = true;
    this.textError = null;
    this.content = '';
    this.totalChars = 0;
    this.pdfPreviewAvailable = false;
    this.pdfPreviewCached = false;

    if (isPdfSource(targetChunk.source)) {
      this.pdfPreviewUrl = this.aiRagService.getDocumentPdfPreviewUrl(
        this.courseCode,
        targetChunk.source,
        targetChunk.pageStart,
      );
      this.pdfPreviewAvailable = true;
      this.pdfPreviewCached = true;
      this.loading = false;
      return;
    }

    this.pdfPreviewUrl = '';
    this.fetchText(targetChunk);
  }

  requestText(): void {
    if (this.chunk && !this.loading && !this.content) {
      this.fetchText(this.chunk);
    }
  }

  requestPdf(): void {
    if (!this.chunk || !this.courseCode || this.pdfPreviewUrl) return;
    this.pdfPreviewUrl = this.aiRagService.getDocumentPdfPreviewUrl(
      this.courseCode,
      this.chunk.source,
      this.resolvePageForPdfPreview(this.chunk),
    );
  }

  private fetchText(targetChunk: RagChunkResult): void {
    this.cancelTextRequest();
    this.loading = true;
    this.textError = null;
    const useWindow = isPdfSource(targetChunk.source) && Boolean(targetChunk.pageStart);
    this.textSub = this.aiRagService
      .previewCourseDocument(
        this.courseCode,
        targetChunk.source,
        useWindow ? { aroundPage: targetChunk.pageStart, pageRadius: 3 } : undefined,
      )
      .subscribe({
        next: (res) => {
          if (this.chunk !== targetChunk) return;
          this.pdfPreviewAvailable = Boolean(res.pdfPreviewAvailable);
          this.pdfPreviewCached = Boolean(res.pdfPreviewCached);
          // Chỉ tự động mở PDF cho file có số trang/slide khớp 1-1 (.pdf / .pptx);
          // riêng .docx khi kiểm tra chunk RAG luôn giữ tab Văn bản để mở tức thì & tô sáng chính xác 100%,
          // người dùng bấm [Bản gốc] sẽ nhảy thẳng đúng trang nhờ /locate-pdf-page.
          const autoOpenPdf =
            this.pdfPreviewCached &&
            !this.pdfPreviewUrl &&
            (isPdfSource(targetChunk.source) || isPptxSource(targetChunk.source));
          if (autoOpenPdf) {
            this.pdfPreviewUrl = this.aiRagService.getDocumentPdfPreviewUrl(
              this.courseCode,
              targetChunk.source,
              this.resolvePageForPdfPreview(targetChunk),
            );
          }
          if (useWindow && !locateChunkInDocument(res.content, targetChunk.text).found) {
            // Fallback về toàn văn nếu đoạn trích nằm ngoài cửa sổ ±3 trang
            this.textSub = this.aiRagService
              .previewCourseDocument(this.courseCode, targetChunk.source)
              .subscribe({
                next: (fullRes) => {
                  if (this.chunk !== targetChunk) return;
                  this.content = fullRes.content;
                  this.totalChars = fullRes.totalChars;
                  this.loading = false;
                  this.textSub = null;
                },
                error: () => {
                  if (this.chunk !== targetChunk) return;
                  this.content = res.content;
                  this.totalChars = res.totalChars;
                  this.loading = false;
                  this.textSub = null;
                },
              });
            return;
          }
          this.content = res.content;
          this.totalChars = res.totalChars;
          this.loading = false;
          this.textSub = null;
        },
        error: (err) => {
          if (this.chunk !== targetChunk) return;
          this.loading = false;
          this.textSub = null;
          const msg = err?.error?.detail || 'Không thể đọc nội dung tài liệu từ Server.';
          this.textError = msg;
          this.toast.error(msg);
          if (!this.pdfPreviewUrl) {
            this.closed.emit();
          }
        },
      });
  }
}
