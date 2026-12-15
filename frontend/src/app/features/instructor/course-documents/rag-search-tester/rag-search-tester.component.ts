import { CommonModule } from '@angular/common';
import { Component, EventEmitter, Input, OnChanges, Output, SimpleChanges, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { AiRagService, EmbeddingProviderOption } from '../../../../core/services/ai-rag.service';
import { ToastService } from '../../../../core/services/toast.service';
import { RagChunkResult } from '../../../../shared/models';
import { isPdfSource } from '../../../../shared/utils/rag-highlight.util';
import { RagHighlightedTextComponent } from '../../../../shared/components/rag-highlighted-text/rag-highlighted-text.component';
import { RagChunkPreviewModalComponent } from '../rag-chunk-preview-modal/rag-chunk-preview-modal.component';

@Component({
  selector: 'app-rag-search-tester',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    RagHighlightedTextComponent,
    RagChunkPreviewModalComponent,
  ],
  templateUrl: './rag-search-tester.component.html',
  styleUrl: './rag-search-tester.component.css',
})
export class RagSearchTesterComponent implements OnChanges {
  private readonly aiRagService = inject(AiRagService);
  private readonly toast = inject(ToastService);

  @Input({ required: true }) courseCode = '';
  @Input() embeddingProvider: EmbeddingProviderOption = 'local';
  @Output() embeddingProviderChange = new EventEmitter<EmbeddingProviderOption>();

  searchQuery = 'Dạ thưa thầy...';
  searchMode: 'hybrid' | 'dense' | 'bm25' = 'hybrid';
  topK = 3;
  searching = false;
  cleanedQuery = '';
  searchResults: RagChunkResult[] = [];
  showResults = true;
  inspectingChunk: RagChunkResult | null = null;

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['courseCode'] || changes['embeddingProvider']) {
      this.searchResults = [];
      this.cleanedQuery = '';
      this.inspectingChunk = null;
    }
  }

  isPdfChunk(chunk: RagChunkResult): boolean {
    return isPdfSource(chunk.source);
  }

  openDocument(event: MouseEvent, url: string): void {
    this.aiRagService.openDocument(event, url);
  }

  getChunkDocumentUrl(chunk: RagChunkResult): string {
    return this.aiRagService.getChunkDocumentUrl(this.courseCode, chunk);
  }

  openChunkPreview(chunk: RagChunkResult): void {
    this.inspectingChunk = chunk;
  }

  closeChunkPreview(): void {
    this.inspectingChunk = null;
  }

  onProviderSelected(provider: EmbeddingProviderOption): void {
    this.embeddingProvider = provider;
    this.embeddingProviderChange.emit(provider);
  }

  toggleShowResults(): void {
    this.showResults = !this.showResults;
  }

  runTestSearch(): void {
    if (!this.searchQuery.trim() || !this.courseCode) return;
    this.searching = true;
    this.aiRagService
      .searchCourseDocuments({
        courseId: this.courseCode,
        queryText: this.searchQuery,
        topK: this.topK,
        searchMode: this.searchMode,
        embeddingProvider: this.embeddingProvider,
      })
      .subscribe({
        next: (res) => {
          this.searching = false;
          this.cleanedQuery = res.cleanedQuery;
          this.searchResults = res.results;
          this.showResults = true;
        },
        error: () => {
          this.searching = false;
          this.toast.error('Lỗi tìm kiếm.');
        },
      });
  }
}
