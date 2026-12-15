import { Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RagChunkPreviewModalComponent } from '../../../instructor/course-documents/rag-chunk-preview-modal/rag-chunk-preview-modal.component';
import { ErrorCitation, RagChunkResult } from '../../../../shared/models';

@Component({
  selector: 'app-error-citation-list',
  standalone: true,
  imports: [CommonModule, RagChunkPreviewModalComponent],
  templateUrl: './error-citation-list.component.html',
  styleUrl: './error-citation-list.component.css',
})
export class ErrorCitationListComponent {
  @Input() courseCode = '';
  evidence: RagChunkResult | null = null;

  openEvidence(ec: ErrorCitation): void {
    if (!ec.source || !ec.evidenceQuote) return;
    this.evidence = {
      source: ec.source, courseId: this.courseCode, text: ec.evidenceQuote,
      pageStart: ec.pageStart, pageEnd: ec.pageEnd, chunkId: ec.source,
      index: 0, retrievedBy: 'citation', method: 'citation', rrfScore: 0,
    };
  }

  @Input() citations: ErrorCitation[] | undefined;
  @Input() fallbackMissing: string[] | undefined;
}
