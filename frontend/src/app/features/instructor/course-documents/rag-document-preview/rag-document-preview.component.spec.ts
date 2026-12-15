import { PdfHighlightViewerComponent } from '../pdf-highlight-viewer/pdf-highlight-viewer.component';
import { AiRagService } from '../../../../core/services/ai-rag.service';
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
    try { httpMock.verify(); } finally { TestBed.resetTestingModule(); }
  });

  it('opens PdfHighlightViewer immediately for .pdf chunks and defers text extraction until requested', () => {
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

    httpMock.expectNone((r) => r.url.includes('/preview'));
    const pdfReq = httpMock.expectOne(
      (r) =>
        r.url.includes('/ai/rag/documents/CNPM/') &&
        !r.url.includes('/preview'),
    );
    expect(pdfReq.request.responseType).toBe('arraybuffer');

    pdfReq.flush(new ArrayBuffer(8));
    previewCmp.toggleViewMode();
    fixture.detectChanges();
    const previewReq = httpMock.expectOne((r) => r.url.includes('/preview'));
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
    fixture.detectChanges();
    expect(previewCmp.viewMode).toBe('text');
    previewCmp.toggleViewMode();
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

  it('cancels pending OCR on page changes and reuses boxes when zooming', async () => {
    const service = TestBed.inject(AiRagService);
    const viewer = TestBed.createComponent(PdfHighlightViewerComponent).componentInstance;
    viewer.pdfUrl = service.getDocumentPdfPreviewUrl('CNPM', 'scan.pdf', 1);
    viewer.highlightExcerpt = 'phần mềm';
    viewer.highlightKind = 'evidence';
    viewer.totalPages = 2;
    const url = service.deriveOcrLayoutUrl(viewer.pdfUrl)!;
    expect(url.endsWith('/scan.pdf/ocr-layout')).toBe(true);
    expect(service.deriveOcrLayoutUrl(service.getDocumentPdfPreviewUrl('CNPM','test.docx'))).toBeNull();
    Object.assign(viewer, {
      pdfCanvasRef: { nativeElement: { style: {}, getContext: () => ({}) } },
      pdfDoc: {
        cleanup: () => undefined,
        getPage: (pageNumber: number) => ({
          pageNumber, getViewport: ({ scale }: { scale: number }) => ({ width: scale*100, height: 100, rotation: 0 }),
          getTextContent: () => ({ items: [] }),
          render: () => ({ promise: Promise.resolve() }),
        }),
      },
    });
    await viewer['goToPage'](1);
    const first = httpMock.expectOne(url + '?page=1');
    await viewer['goToPage'](2);
    expect(first.cancelled).toBe(true);
    httpMock.expectOne(url + '?page=2').flush({
      page: 2, rotation: 0, image_width: 100, image_height: 100,
      words: [{ text: 'phần mềm', x: .2, y: .1, w: .4, h: .2, block: 1, line: 1, paragraph: 1 }],
    });
    expect(viewer.highlightBoxes[0].kind).toBe('evidence');
    viewer.scale = 2.4;
    await viewer['renderCurrentPage'](false);
    expect(viewer.highlightBoxes[0].left).toBeCloseTo(48);
    httpMock.expectNone(url + '?page=2');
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
