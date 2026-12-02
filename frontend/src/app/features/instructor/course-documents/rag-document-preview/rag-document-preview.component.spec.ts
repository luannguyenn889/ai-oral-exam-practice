import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { RagChunkPreviewModalComponent } from '../rag-chunk-preview-modal/rag-chunk-preview-modal.component';
import { RagDocumentPreviewComponent } from './rag-document-preview.component';
import { computePdfHighlightBoxes } from '../../../../shared/utils/pdf-rag-highlight.util';

describe('RagChunkPreviewModalComponent + RagDocumentPreviewComponent (PDF.js)', () => {
  let httpMock: HttpTestingController;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [RagChunkPreviewModalComponent, RagDocumentPreviewComponent],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();

    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('opens PdfHighlightViewer immediately for .pdf chunks and keeps PDF view after preview loads', () => {
    const fixture = TestBed.createComponent(RagChunkPreviewModalComponent);
    fixture.componentRef.setInput('courseCode', 'CNPM');
    fixture.componentRef.setInput('chunk', {
      chunkId: 'c1',
      source: 'Sommerville - Software Engineering 9ed.pdf',
      courseId: 'CNPM',
      index: 1,
      text: 'Agile methods universally rely on an incremental approach.',
      retrievedBy: 'dense',
      rrfScore: 0.04,
      method: 'Hybrid RRF',
      pageStart: 76,
      pageEnd: 76,
      matchedTerms: ['Agile'],
    });
    fixture.detectChanges();

    const previewCmp = fixture.debugElement.children[0].componentInstance as RagDocumentPreviewComponent;
    expect(previewCmp.isPdfDocument).toBe(true);
    expect(previewCmp.viewMode).toBe('pdf');
    expect(fixture.nativeElement.querySelector('app-pdf-highlight-viewer')).not.toBeNull();

    const previewReq = httpMock.expectOne((r) => r.url.includes('/preview'));
    const pdfReq = httpMock.expectOne(
      (r) =>
        r.url.includes('/ai/rag/documents/CNPM/') &&
        !r.url.includes('/preview'),
    );
    expect(pdfReq.request.responseType).toBe('arraybuffer');

    previewReq.flush({
      course_id: 'CNPM',
      filename: 'Sommerville - Software Engineering 9ed.pdf',
      size_bytes: 13968362,
      total_chars: 18751,
      content: 'Agile methods universally rely on an incremental approach.',
      window_start_page: 73,
      window_end_page: 79,
      pdf_preview_available: true,
    });
    pdfReq.flush(new ArrayBuffer(8));
    fixture.detectChanges();

    expect(previewCmp.viewMode).toBe('pdf');
    expect(fixture.nativeElement.querySelector('app-pdf-highlight-viewer')).not.toBeNull();
  });

  it('switches to PdfHighlightViewer for .docx when pdf_preview_available is true', () => {
    const fixture = TestBed.createComponent(RagChunkPreviewModalComponent);
    fixture.componentRef.setInput('courseCode', 'CNPM');
    fixture.componentRef.setInput('chunk', {
      chunkId: 'c2',
      source: 'BaiGiang.docx',
      courseId: 'CNPM',
      index: 1,
      text: 'Some docx content.',
      retrievedBy: 'dense',
      rrfScore: 0.04,
      method: 'Hybrid RRF',
      pageStart: 2,
      pageEnd: 2,
      matchedTerms: [],
    });
    fixture.detectChanges();

    const previewCmp = fixture.debugElement.children[0].componentInstance as RagDocumentPreviewComponent;
    expect(previewCmp.viewMode).toBe('text');

    const req = httpMock.expectOne((r) => r.url.includes('/preview'));
    req.flush({
      course_id: 'CNPM',
      filename: 'BaiGiang.docx',
      size_bytes: 12345,
      total_chars: 100,
      content: 'Some docx content.',
      pdf_preview_available: true,
    });
    fixture.detectChanges();

    const officePdfReq = httpMock.expectOne((r) => r.url.includes('/preview-pdf'));
    expect(officePdfReq.request.responseType).toBe('arraybuffer');
    officePdfReq.flush(new ArrayBuffer(8));
    fixture.detectChanges();

    expect(previewCmp.isPdfDocument).toBe(true);
    expect(previewCmp.viewMode).toBe('pdf');
    expect(fixture.nativeElement.querySelector('app-pdf-highlight-viewer')).not.toBeNull();
  });

  it('computes excerpt and matched term highlight boxes for PDF text items', () => {
    const items = [
      { str: '3.1 Agile methods', transform: [1, 0, 0, 1, 50, 700], width: 120, height: 12, hasEOL: true },
      {
        str: 'Agile methods universally rely on an incremental approach to software.',
        transform: [1, 0, 0, 1, 50, 680],
        width: 340,
        height: 12,
        hasEOL: true,
      },
    ];
    const identityMultiply = (_m1: number[], m2: number[]) => m2;
    const res = computePdfHighlightBoxes(
      items,
      { scale: 1, transform: [1, 0, 0, 1, 0, 0] },
      identityMultiply,
      '[3.1 Agile methods]\nAgile methods universally rely on an incremental approach to software.',
      ['Agile', 'incremental'],
    );

    expect(res.excerptFound).toBe(true);
    expect(res.boxes.some((b) => b.kind === 'excerpt')).toBe(true);
    expect(res.boxes.some((b) => b.kind === 'term')).toBe(true);
  });
});
