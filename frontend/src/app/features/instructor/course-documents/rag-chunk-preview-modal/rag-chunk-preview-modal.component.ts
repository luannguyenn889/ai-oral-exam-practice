import { CommonModule } from '@angular/common';
import { Component, EventEmitter, Input, OnChanges, Output, SimpleChanges, inject } from '@angular/core';
import { AiRagService } from '../../../../core/services/ai-rag.service';
import { ToastService } from '../../../../core/services/toast.service';
import { RagChunkResult } from '../../../../shared/models';
import { isPdfSource, locateChunkInDocument } from '../../../../shared/utils/rag-highlight.util';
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
        [content]="content"
        [totalChars]="totalChars"
        [serverFileUrl]="serverFileUrl"
        [pdfPreviewUrl]="pdfPreviewUrl"
        [highlightKind]="highlightKind"
        (textRequested)="requestText()"
        [highlightExcerpt]="chunk.text"
        [highlightTerms]="chunk.matchedTerms || []"
        [pageStart]="chunk.pageStart ?? null"
        [pageEnd]="chunk.pageEnd ?? null"
        (closed)="closed.emit()"
      />
    }
  `,
})
export class RagChunkPreviewModalComponent implements OnChanges {
  private readonly aiRagService = inject(AiRagService);
  private readonly toast = inject(ToastService);

  @Input() highlightKind: 'excerpt' | 'evidence' = 'excerpt';
  @Input() courseCode = '';
  @Input() chunk: RagChunkResult | null = null;
  @Output() closed = new EventEmitter<void>();

  loading = false;
  content = '';
  totalChars = 0;
  pdfPreviewUrl = '';

  get serverFileUrl(): string {
    if (!this.chunk || !this.courseCode) return '';
    return this.aiRagService.getChunkDocumentUrl(this.courseCode, this.chunk);
  }

  ngOnChanges(changes: SimpleChanges): void {
    if ((changes['chunk'] || changes['courseCode']) && this.chunk && this.courseCode) {
      this.loadPreview(this.chunk);
    } else if (!this.chunk) {
      this.loading = false;
      this.content = '';
      this.totalChars = 0;
      this.pdfPreviewUrl = '';
    }
  }

  private loadPreview(targetChunk: RagChunkResult): void {
    this.loading = true;
    this.content = '';
    this.totalChars = 0;
    this.pdfPreviewUrl = isPdfSource(targetChunk.source)
      ? this.aiRagService.getDocumentPdfPreviewUrl(
          this.courseCode,
          targetChunk.source,
          targetChunk.pageStart,
        )
      : '';

    if (this.pdfPreviewUrl) {
      this.loading = false;
      return;
    }
    this.fetchText(targetChunk);
  }

  requestText(): void {
    if (this.chunk && !this.loading && !this.content) this.fetchText(this.chunk);
  }

  private fetchText(targetChunk: RagChunkResult): void {
    this.loading = true;
    const useWindow = isPdfSource(targetChunk.source) && Boolean(targetChunk.pageStart);
    this.aiRagService
      .previewCourseDocument(
        this.courseCode,
        targetChunk.source,
        useWindow ? { aroundPage: targetChunk.pageStart, pageRadius: 3 } : undefined,
      )
      .subscribe({
        next: (res) => {
          if (this.chunk !== targetChunk) return;
          if (res.pdfPreviewAvailable) {
            this.pdfPreviewUrl = this.aiRagService.getDocumentPdfPreviewUrl(
              this.courseCode,
              targetChunk.source,
              targetChunk.pageStart,
            );
          }
          if (useWindow && !locateChunkInDocument(res.content, targetChunk.text).found) {
            // Fallback về toàn văn nếu đoạn trích nằm ngoài cửa sổ ±3 trang
            this.aiRagService.previewCourseDocument(this.courseCode, targetChunk.source).subscribe({
              next: (fullRes) => {
                if (this.chunk !== targetChunk) return;
                this.content = fullRes.content;
                this.totalChars = fullRes.totalChars;
                this.loading = false;
              },
              error: () => {
                if (this.chunk !== targetChunk) return;
                this.content = res.content;
                this.totalChars = res.totalChars;
                this.loading = false;
              },
            });
            return;
          }
          this.content = res.content;
          this.totalChars = res.totalChars;
          this.loading = false;
        },
        error: (err) => {
          if (this.chunk !== targetChunk) return;
          this.loading = false;
          this.toast.error(err?.error?.detail || 'Không thể đọc nội dung tài liệu từ Server.');
          this.closed.emit();
        },
      });
  }
}
