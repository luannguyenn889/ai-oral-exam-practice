import { PdfHighlightViewerComponent } from '../pdf-highlight-viewer/pdf-highlight-viewer.component';
import { AiRagService } from '../../../../core/services/ai-rag.service';
import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { vi } from 'vitest';
import { RagChunkPreviewModalComponent } from '../rag-chunk-preview-modal/rag-chunk-preview-modal.component';
import { RagDocumentPreviewComponent } from './rag-document-preview.component';
import { computePdfHighlightBoxes } from '../../../../shared/utils/pdf-rag-highlight.util';
import { locateChunkInDocument } from '../../../../shared/utils/rag-highlight.util';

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
    vi.restoreAllMocks();
    try { httpMock.verify(); } finally { TestBed.resetTestingModule(); }
  });

  it('opens PdfHighlightViewer immediately for .pdf chunks via Range URL and defers text extraction until requested', () => {
    const getDocSpy = vi
      .spyOn(PdfHighlightViewerComponent.prototype as unknown as { createPdfDocumentTask: (...a: unknown[]) => unknown }, 'createPdfDocumentTask')
      .mockReturnValue({
        promise: new Promise(() => {}),
        destroy: () => Promise.resolve(),
      });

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
    expect(getDocSpy).toHaveBeenCalledTimes(1);
    const firstArg = getDocSpy.mock.calls[0][0] as { url?: string; disableAutoFetch?: boolean; rangeChunkSize?: number };
    expect(firstArg.url).toContain('/ai/rag/documents/CNPM/');
    expect(firstArg.disableAutoFetch).toBe(true);
    expect(firstArg.rangeChunkSize).toBe(65536);

    httpMock.expectNone((r) => r.url.includes('/preview'));

    previewCmp.selectViewMode('text');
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
      pdf_preview_cached: true,
    });
    fixture.detectChanges();
    expect(previewCmp.viewMode).toBe('text');

    previewCmp.selectViewMode('pdf');
    fixture.detectChanges();
    expect(previewCmp.viewMode).toBe('pdf');
    expect(fixture.nativeElement.querySelector('app-pdf-highlight-viewer')).not.toBeNull();
  });

  it('keeps uncached .docx in extracted text mode until user explicitly requests original PDF', () => {
    const getDocSpy = vi
      .spyOn(PdfHighlightViewerComponent.prototype as unknown as { createPdfDocumentTask: (...a: unknown[]) => unknown }, 'createPdfDocumentTask')
      .mockReturnValue({
        promise: new Promise(() => {}),
        destroy: () => Promise.resolve(),
      });

    const fixture = TestBed.createComponent(RagChunkPreviewModalComponent);
    fixture.componentRef.setInput('courseCode', 'CNPM');
    fixture.componentRef.setInput('chunk', {
      chunkId: 'c2',
      source: 'BaiGiang.docx',
      courseId: 'CNPM',
      index: 1,
      text: 'Some docx content for testing chunk preview.',
      retrievedBy: 'dense',
      rrfScore: 0.04,
      method: 'Hybrid RRF',
      startOffset: 0,
      endOffset: 44,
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
      total_chars: 44,
      content: 'Some docx content for testing chunk preview.',
      pdf_preview_available: true,
      pdf_preview_cached: false,
    });
    fixture.detectChanges();

    // Không tự gọi LibreOffice khi chưa có PDF cache
    expect(previewCmp.viewMode).toBe('text');
    expect(previewCmp.canViewPdf).toBe(true);
    expect(previewCmp.isPdfDocument).toBe(false);
    expect(getDocSpy).not.toHaveBeenCalled();
    expect(fixture.nativeElement.querySelector('app-pdf-highlight-viewer')).toBeNull();

    // Chỉ chuyển đổi sang PDF khi người dùng chủ động chọn tab "Bản gốc"
    previewCmp.selectViewMode('pdf');
    fixture.detectChanges();
    expect(previewCmp.viewMode).toBe('pdf');
    expect(previewCmp.isPdfDocument).toBe(true);
    expect(fixture.nativeElement.querySelector('app-pdf-highlight-viewer')).not.toBeNull();
    expect(getDocSpy).toHaveBeenCalledTimes(1);
    const callArg = getDocSpy.mock.calls[0][0] as { url?: string };
    expect(callArg.url).toContain('/preview-pdf');
  });

  it('keeps cached .docx RAG chunks in text mode first and jumps to located PDF page when user opens original view', () => {
    const getDocSpy = vi
      .spyOn(PdfHighlightViewerComponent.prototype as unknown as { createPdfDocumentTask: (...a: unknown[]) => unknown }, 'createPdfDocumentTask')
      .mockReturnValue({
        promise: new Promise(() => {}),
        destroy: () => Promise.resolve(),
      });

    const fixture = TestBed.createComponent(RagChunkPreviewModalComponent);
    fixture.componentRef.setInput('courseCode', 'CNPM');
    fixture.componentRef.setInput('chunk', {
      chunkId: 'c3',
      source: 'BaiGiangCached.docx',
      courseId: 'CNPM',
      index: 1,
      text: 'Cached docx content for agile development.',
      retrievedBy: 'dense',
      rrfScore: 0.04,
      method: 'Hybrid RRF',
      matchedTerms: [],
    });
    fixture.detectChanges();

    const previewCmp = fixture.debugElement.children[0].componentInstance as RagDocumentPreviewComponent;
    const req = httpMock.expectOne((r) => r.url.includes('/preview'));
    req.flush({
      course_id: 'CNPM',
      filename: 'BaiGiangCached.docx',
      size_bytes: 12345,
      total_chars: 120,
      content: 'Intro text here. '.repeat(4) + 'Cached docx content for agile development.',
      pdf_preview_available: true,
      pdf_preview_cached: true,
    });
    fixture.detectChanges();

    // DOCX kiểm tra nguồn RAG luôn mở tab Văn bản trước để tô sáng chính xác ngay lập tức
    expect(previewCmp.viewMode).toBe('text');
    expect(previewCmp.excerptSegments.found).toBe(true);
    expect(previewCmp.textPositionRatio).toBeGreaterThan(0.5);
    expect(previewCmp.hasVerifiedPageHint).toBe(false);
    expect(getDocSpy).not.toHaveBeenCalled();

    // Khi người dùng bấm sang "Bản gốc", mới tải PDF đã cache
    previewCmp.selectViewMode('pdf');
    fixture.detectChanges();
    expect(previewCmp.viewMode).toBe('pdf');
    expect(previewCmp.isPdfDocument).toBe(true);
    expect(getDocSpy).toHaveBeenCalledTimes(1);
  });

  it('opens cached .pptx directly in PdfHighlightViewer on its verified slide number', () => {
    const getDocSpy = vi
      .spyOn(PdfHighlightViewerComponent.prototype as unknown as { createPdfDocumentTask: (...a: unknown[]) => unknown }, 'createPdfDocumentTask')
      .mockReturnValue({
        promise: new Promise(() => {}),
        destroy: () => Promise.resolve(),
      });

    const fixture = TestBed.createComponent(RagChunkPreviewModalComponent);
    fixture.componentRef.setInput('courseCode', 'CNPM');
    fixture.componentRef.setInput('chunk', {
      chunkId: 'c3b',
      source: 'Slides.pptx',
      courseId: 'CNPM',
      index: 1,
      text: 'Slide content.',
      retrievedBy: 'dense',
      rrfScore: 0.04,
      method: 'Hybrid RRF',
      pageStart: 4,
      pageEnd: 4,
      matchedTerms: [],
    });
    fixture.detectChanges();

    const previewCmp = fixture.debugElement.children[0].componentInstance as RagDocumentPreviewComponent;
    const req = httpMock.expectOne((r) => r.url.includes('/preview'));
    req.flush({
      course_id: 'CNPM',
      filename: 'Slides.pptx',
      size_bytes: 12345,
      total_chars: 20,
      content: 'Slide content.',
      pdf_preview_available: true,
      pdf_preview_cached: true,
    });
    fixture.detectChanges();

    expect(previewCmp.isPdfDocument).toBe(true);
    expect(previewCmp.viewMode).toBe('pdf');
    expect(previewCmp.hasVerifiedPageHint).toBe(true);
    expect(getDocSpy).toHaveBeenCalledTimes(1);
  });

  it('skips getTextContent when viewing PDF without highlight and caches PageTextIndex across zoom', async () => {
    const viewer = TestBed.createComponent(PdfHighlightViewerComponent).componentInstance;
    let textContentCalls = 0;
    const mockPage = {
      pageNumber: 1,
      getViewport: ({ scale }: { scale: number }) => ({
        width: scale * 600,
        height: scale * 800,
        scale,
        rotation: 0,
        transform: [scale, 0, 0, -scale, 0, scale * 800],
      }),
      getTextContent: () => {
        textContentCalls += 1;
        return Promise.resolve({
          items: [
            {
              str: 'Agile methods universally rely on an incremental approach to software.',
              transform: [1, 0, 0, 1, 50, 700],
              width: 340,
              height: 12,
              hasEOL: true,
            },
          ],
        });
      },
      render: () => ({ promise: Promise.resolve(), cancel: () => undefined }),
    };

    Object.assign(viewer, {
      totalPages: 1,
      pdfCanvasRef: { nativeElement: { style: {}, width: 0, height: 0, getContext: () => ({}) } },
      pdfDoc: {
        cleanup: () => undefined,
        getPage: () => Promise.resolve(mockPage),
      },
    });

    // 1. Không có highlightExcerpt -> không gọi getTextContent()
    viewer.highlightExcerpt = '';
    await viewer['goToPage'](1);
    expect(textContentCalls).toBe(0);

    // 2. Bật highlightExcerpt -> gọi getTextContent() đúng 1 lần cho trang 1 và cache lại khi zoom
    viewer.highlightExcerpt = 'Agile methods universally rely on an incremental approach to software.';
    await viewer['jumpToRagPageAndRender']();
    expect(textContentCalls).toBe(1);
    expect(viewer.excerptHighlightedOnPage).toBe(true);

    viewer.zoomIn();
    await new Promise((r) => setTimeout(r, 20));
    expect(textContentCalls).toBe(1);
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
      pdfCanvasRef: { nativeElement: { style: {}, width: 0, height: 0, getContext: () => ({}) } },
      pdfDoc: {
        cleanup: () => undefined,
        getPage: (pageNumber: number) => ({
          pageNumber, getViewport: ({ scale }: { scale: number }) => ({ width: scale*100, height: 100, rotation: 0 }),
          getTextContent: () => ({ items: [] }),
          render: () => ({ promise: Promise.resolve(), cancel: () => undefined }),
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

  it('locates chunk using offsetHint quickly and falls back safely when offset is stale', () => {
    const prefix = 'Intro section with padding text. '.repeat(20);
    const target = 'Chuan hoa du lieu giup giam thieu du thua va di thuong cap nhat.';
    const doc = `${prefix}${target} Tail section.`;

    const hit = locateChunkInDocument(doc, target, {
      start: prefix.length,
      end: prefix.length + target.length,
    });
    expect(hit.found).toBe(true);
    expect(hit.match).toBe(target);

    // Offset bị lệch hoàn toàn -> vẫn tự fallback tìm đúng
    const fallbackHit = locateChunkInDocument(doc, target, { start: 0, end: 20 });
    expect(fallbackHit.found).toBe(true);
    expect(fallbackHit.match).toBe(target);
  });
});
