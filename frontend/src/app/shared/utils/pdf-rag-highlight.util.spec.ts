import { describe, expect, it } from 'vitest';
import type { OcrPageLayout } from '../../core/services/ai-rag.models';
import { computeOcrHighlightBoxes, findFuzzyChunkRanges as match, rotateNormalizedRect } from './pdf-rag-highlight.util';

describe('OCR citation matching', () => {
  it('distinguishes complete matches from prefixes', () => {
    expect(match('Kiểm thử phần mềm', 'Kiểm thử phần mềm').matchTier).toBe('exact');
    expect(match('Kiểm thử phần mềm', 'Kiểm thử phần mềm một hai ba bốn chín').matchTier).toBe('none');
  });

  it('preserves raw offsets across punctuation and line breaks', () => {
    const result = match('a công-\nnghệ, mới', 'côngnghệ mới');
    expect(result.matchTier).toBe('normalized');
    expect(result.ranges[0].start).toBe(2);
  });

  it('tolerates Vietnamese accents and OCR typos', () => {
    expect(match('lập trinh phân mềm', 'lập trình phần mềm').matchTier).toBe('fuzzy');
    expect(match('software enginering', 'software engineering').matchTier).toBe('fuzzy');
  });

  it('matches a trailing cross-page anchor', () => {
    const hit = match('kiểm thử phần mềm tự động', 'phần nằm ở trang trước kiểm thử phần mềm tự động');
    expect(hit.matchTier).toBe('fuzzy');
    expect(hit.ranges[0].start).toBe(0);
  });

  it('limits uncertain hits to phrases or distinctive keywords', () => {
    const page = 'alpha bravo charlie delta echo foxtrot golf hotel india juliet';
    const find = (n: number) => match(page, page.split(' ').map((t,i) => i < n ? t : 'zzz').join(' '));
    expect(find(9).ranges[0].end).toBe(page.length);
    expect(find(8).ranges[0].end).toBe(page.indexOf(' india'));
    expect(find(7).matchTier).toBe('keywords');
    expect(find(6).matchTier).toBe('none');
  });

  it('keeps separate columns, scales evidence and adds terms', () => {
    const layout: OcrPageLayout = {
      type: 'ocr', version: 1, rotation: 90, imageWidth: 100, imageHeight: 100,
      language: 'vie', cached: true, page: 1,
      words: ['phần', 'mềm'].map((text, block) => ({
        text, block, paragraph: 1, line: 1, confidence: 99, x: .15*block, y: .2, w: .1, h: .1,
      })),
    };
    for (const width of [70, 240]) {
      const { boxes } = computeOcrHighlightBoxes(layout, { width, height: width, rotation: 90 },
        'phần mềm', ['mem'], 'evidence');
      expect(boxes.map(b => b.kind)).toEqual(['evidence', 'evidence', 'term']);
      expect(boxes[1].left).toBeCloseTo(width * .15);
    }
  });

  it.each([[0,.1,.2,.3,.4],[90,.4,.1,.4,.3],[180,.6,.4,.3,.4],[270,.2,.6,.4,.3]])
    ('rotates by %i degrees', (angle, x, y, w, h) => {
      const rect = rotateNormalizedRect({ x:.1, y:.2, w:.3, h:.4 }, angle);
      [x,y,w,h].forEach((n,i) => expect(Object.values(rect)[i]).toBeCloseTo(n));
    });
});
