import {
  locateChunkInDocument,
  stripRagChunkPrefix,
} from './rag-highlight.util';

import type { OcrPageLayout, OcrWordBox } from '../../core/services/ai-rag.models';

export interface PdfHighlightBox {
  left: number;
  top: number;
  width: number;
  height: number;
  kind: 'excerpt' | 'term' | 'evidence';
}

export interface PdfTextItemLike {
  str: string;
  transform: number[];
  width: number;
  height: number;
  hasEOL?: boolean;
}

export interface PdfViewportLike {
  scale: number;
  transform: number[];
}

export interface IndexedTextItem {
  item: PdfTextItemLike;
  rawStart: number;
  rawEnd: number;
}

export interface PageTextIndex {
  pageText: string;
  indexed: IndexedTextItem[];
  hasText: boolean;
}

function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

/**
 * Ghép các TextItem của 1 trang PDF.js thành chuỗi liên tục kèm ánh xạ vị trí từng item.
 */
export function buildPageTextIndex(items: PdfTextItemLike[]): PageTextIndex {
  let pageText = '';
  const indexed: IndexedTextItem[] = [];
  let charCount = 0;

  for (const item of items) {
    const str = item?.str ?? '';
    if (!str) continue;
    charCount += str.trim().length;

    if (pageText.length > 0 && !pageText.endsWith(' ') && !pageText.endsWith('\n')) {
      if (pageText.endsWith('-')) {
        // Giữ nguyên nối từ gạch nối ở cuối dòng
        pageText = pageText.slice(0, -1);
      } else if (!str.startsWith(' ')) {
        pageText += ' ';
      }
    }

    const rawStart = pageText.length;
    pageText += str;
    const rawEnd = pageText.length;
    indexed.push({ item, rawStart, rawEnd });

    if (item.hasEOL) {
      pageText += '\n';
    }
  }

  return { pageText, indexed, hasText: charCount >= 15 };
}

/**
 * Tìm các vùng [start, end] của đoạn RAG trên trang PDF (hỗ trợ cả đoạn vắt qua 2 trang).
 */
export function findChunkRangesInPage(
  pageText: string,
  chunkText: string,
): Array<{ start: number; end: number }> {
  if (!pageText || !chunkText) return [];

  const direct = locateChunkInDocument(pageText, chunkText);
  if (direct.found) {
    return [{ start: direct.before.length, end: direct.before.length + direct.match.length }];
  }

  // Fallback cho chunk vắt ngang 2 trang: thử neo bằng các cửa sổ 7 từ rải đều trong chunk
  const body = stripRagChunkPrefix(chunkText);
  const words = body.split(/\s+/).filter(Boolean);
  if (words.length < 6) return [];

  const anchorHits: Array<{ start: number; end: number }> = [];
  const step = Math.max(4, Math.floor(words.length / 5));
  for (let i = 0; i <= words.length - 6; i += step) {
    const windowWords = words.slice(i, i + 7);
    if (windowWords.length < 5) continue;
    const rx = new RegExp(windowWords.map(escapeRegExp).join('\\s+'), 'i');
    const m = rx.exec(pageText);
    if (m) {
      anchorHits.push({ start: m.index, end: m.index + m[0].length });
    }
  }

  if (anchorHits.length === 0) return [];
  const minStart = Math.min(...anchorHits.map((h) => h.start));
  const maxEnd = Math.max(...anchorHits.map((h) => h.end));
  return [{ start: minStart, end: maxEnd }];
}

function mergeLineBoxes(boxes: PdfHighlightBox[]): PdfHighlightBox[] {
  if (boxes.length <= 1) return boxes;
  const sorted = [...boxes].sort((a, b) => a.top - b.top || a.left - b.left);
  const merged: PdfHighlightBox[] = [];

  for (const box of sorted) {
    const prev = merged[merged.length - 1];
    if (
      prev &&
      prev.kind === box.kind &&
      Math.abs(prev.top - box.top) <= 4 &&
      box.left <= prev.left + prev.width + 10
    ) {
      const right = Math.max(prev.left + prev.width, box.left + box.width);
      const bottom = Math.max(prev.top + prev.height, box.top + box.height);
      prev.left = Math.min(prev.left, box.left);
      prev.top = Math.min(prev.top, box.top);
      prev.width = right - prev.left;
      prev.height = bottom - prev.top;
    } else {
      merged.push({ ...box });
    }
  }
  return merged;
}

/**
 * Tính danh sách tọa độ CSS từ PageTextIndex đã cache (không phải dựng lại index hay quét lại ranges khi zoom).
 */
export function computePdfHighlightBoxesFromIndex(
  index: Pick<PageTextIndex, 'pageText' | 'indexed'>,
  viewport: PdfViewportLike,
  multiplyTransform: (m1: number[], m2: number[]) => number[],
  chunkText: string,
  matchedTerms: string[] = [],
  precomputedRanges?: Array<{ start: number; end: number }>,
): { boxes: PdfHighlightBox[]; excerptFound: boolean; ranges: Array<{ start: number; end: number }> } {
  const { pageText, indexed } = index;
  if (!pageText || indexed.length === 0) {
    return { boxes: [], excerptFound: false, ranges: [] };
  }

  const ranges = precomputedRanges ?? findChunkRangesInPage(pageText, chunkText);
  const excerptFound = ranges.length > 0;
  const terms = (matchedTerms || [])
    .map((t) => t.trim())
    .filter((t) => t.length >= 2);
  const termRegex =
    terms.length > 0
      ? new RegExp(`(${[...new Set(terms)].sort((a, b) => b.length - a.length).slice(0, 16).map(escapeRegExp).join('|')})`, 'gi')
      : null;

  const excerptBoxes: PdfHighlightBox[] = [];
  const termBoxes: PdfHighlightBox[] = [];

  for (const entry of indexed) {
    const inExcerpt = ranges.some(
      (r) => entry.rawEnd > r.start && entry.rawStart < r.end,
    );
    if (!inExcerpt) continue;

    const { item } = entry;
    const m = multiplyTransform(viewport.transform, item.transform);
    const fontHeight = Math.hypot(m[2], m[3]) || item.height * viewport.scale || 12;
    const boxWidth = Math.max(2, item.width * viewport.scale);
    const boxHeight = Math.max(8, fontHeight * 1.18);
    const boxLeft = m[4];
    const boxTop = m[5] - fontHeight * 0.92;

    excerptBoxes.push({
      left: boxLeft,
      top: boxTop,
      width: boxWidth,
      height: boxHeight,
      kind: 'excerpt',
    });

    if (termRegex && item.str.length > 0) {
      termRegex.lastIndex = 0;
      let match: RegExpExecArray | null;
      while ((match = termRegex.exec(item.str)) !== null) {
        const ratioStart = match.index / item.str.length;
        const ratioWidth = match[0].length / item.str.length;
        termBoxes.push({
          left: boxLeft + boxWidth * ratioStart,
          top: boxTop,
          width: Math.max(4, boxWidth * ratioWidth),
          height: boxHeight,
          kind: 'term',
        });
      }
    }
  }

  return {
    boxes: [...mergeLineBoxes(excerptBoxes), ...termBoxes],
    excerptFound,
    ranges,
  };
}

/**
 * Tính danh sách tọa độ CSS để tô vàng đoạn RAG & từ khóa trực tiếp trên mặt trang PDF.
 */
export function computePdfHighlightBoxes(
  items: PdfTextItemLike[],
  viewport: PdfViewportLike,
  multiplyTransform: (m1: number[], m2: number[]) => number[],
  chunkText: string,
  matchedTerms: string[] = [],
): { boxes: PdfHighlightBox[]; excerptFound: boolean } {
  const index = buildPageTextIndex(items);
  const { boxes, excerptFound } = computePdfHighlightBoxesFromIndex(
    index,
    viewport,
    multiplyTransform,
    chunkText,
    matchedTerms,
  );
  return { boxes, excerptFound };
}

export type OcrMatchTier = 'none' | 'exact' | 'normalized' | 'fuzzy' | 'keywords';
type Range = { start: number; end: number };
type Match = { matchTier: OcrMatchTier; similarity: number; ranges: Range[] };

export function normalizeOcrText(text: string, stripDiacritics = false): string {
  const normalized = text.normalize('NFC').toLowerCase().replace(/-\s*\n\s*/g, '')
    .replace(/[^\p{L}\p{M}\p{N}]+/gu, ' ').trim();
  return stripDiacritics ? normalized.normalize('NFD').replace(/\p{M}/gu, '').replace(/đ/g, 'd') : normalized;
}

export function buildOcrPageTextIndex(words: OcrWordBox[]) {
  let pageText = '';
  const items = words.map((word, i) => {
    const prev = words[i - 1];
    if (prev) pageText += prev.block !== word.block || prev.paragraph !== word.paragraph
      ? '\n\n' : prev.line !== word.line ? '\n' : ' ';
    const rawStart = pageText.length;
    pageText += word.text;
    return { word, rawStart, rawEnd: pageText.length };
  });
  return { pageText, items };
}

// Keep original UTF-16 offsets even when one token spans two printed lines.
function tokens(text: string) {
  return Array.from(text.matchAll(/[\p{L}\p{M}\p{N}]+(?:-[ \t]*\r?\n\s*[\p{L}\p{M}\p{N}]+)*/gu), m => ({
    start: m.index!, end: m.index! + m[0].length,
    value: normalizeOcrText(m[0]), folded: normalizeOcrText(m[0], true),
  }));
}

function tokenScore(a: string, b: string): number {
  if (a === b) return 1;
  const size = Math.max(a.length, b.length);
  const limit = size >= 7 ? 2 : 1;
  if (size < 4 || size > 48 || Math.abs(a.length - b.length) > limit) return 0;
  const row = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    let diagonal = i - 1;
    row[0] = i;
    let min = i;
    for (let j = 1; j <= b.length; j++) {
      const old = row[j];
      row[j] = Math.min(old + 1, row[j - 1] + 1, diagonal + Number(a[i - 1] !== b[j - 1]));
      diagonal = old;
      min = Math.min(min, row[j]);
    }
    if (min > limit) return 0;
  }
  return row[b.length] <= limit ? 1 - row[b.length] / size : 0;
}

export function findFuzzyChunkRanges(pageText: string, chunkText: string): Match {
  const body = stripRagChunkPrefix(chunkText);
  const page = tokens(pageText), chunk = tokens(body);
  const n = chunk.length;
  const none: Match = { matchTier: 'none', ranges: [], similarity: 0 };
  if (!n || !page.length) return none;
  const direct = locateChunkInDocument(pageText, chunkText);
  // The native locator also accepts partial prefixes. Only a full match is exact.
  const literal = direct.found && direct.match === body ? direct.before.length : pageText.indexOf(body);
  const span = (i: number, length: number) => ({ start: page[i].start, end: page[i + length - 1].end });
  let best = 0, at = 0;
  for (let i = 0; i + n <= page.length; i++) {
    if (chunk.every((t, j) => t.value === page[i + j].value)) {
      const range = span(i, n);
      const exact = literal === range.start || pageText.slice(range.start, range.end) === body;
      return { matchTier: exact ? 'exact' : 'normalized', similarity: exact ? 1 : .97, ranges: [range] };
    }
  }
  for (let i = 0; i + n <= page.length; i++) {
    let sum = 0;
    for (let j = 0; j < n; j++) {
      sum += tokenScore(chunk[j].folded, page[i + j].folded);
      if (sum + n - j - 1 < Math.max(.65, best) * n) break;
    }
    if (sum / n > best) { best = sum / n; at = i; }
    if (best === 1) break;
  }
  if (best >= .9) return { matchTier: 'fuzzy', similarity: best, ranges: [span(at, n)] };
  const ranges: Range[] = [];
  if (best >= .65) {
    let run = 0;
    for (let j = 0; j <= n; j++) {
      if (j < n && chunk[j].folded === page[at + j].folded) {
        run++;
        if (best < .8 && chunk[j].folded.length >= 4) ranges.push(span(at + j, 1));
      } else {
        if (best >= .8 && run >= 2) ranges.push(span(at + j - run, run));
        run = 0;
      }
    }
    if (ranges.length) return { matchTier: best >= .8 ? 'fuzzy' : 'keywords', similarity: best, ranges };
  }
  // Cross-page citations can begin or end midway through the chunk.
  // Use shorter anchors if a page break leaves only five or six words.
  for (let size = Math.min(7, page.length, n - 1); size >= 5 && !ranges.length; size--) {
    let last = -1;
    for (let j = 0; j <= n - size; j++) {
      const anchor = chunk.slice(j, j + size);
      const i = page.findIndex((_, k) => k > last && anchor.every((t, p) => t.folded === page[k + p]?.folded));
      if (i < 0) continue;
      // A partial match entirely inside a full-length window is weak evidence of a page break.
      if (i >= j && i + n - j <= page.length) continue;
      const hit = span(i, size);
      if (last >= 0 && i <= last + size + 1) ranges[ranges.length - 1].end = hit.end;
      else ranges.push(hit);
      last = i;
    }
  }
  return ranges.length ? { matchTier: 'fuzzy', similarity: .85, ranges } : { ...none, similarity: best };
}

export function rotateNormalizedRect({ x, y, w, h }: Pick<OcrWordBox, 'x'|'y'|'w'|'h'>, delta: number) {
  switch ((delta + 360) % 360) {
    case 90: return { x: 1-y-h, y: x, w: h, h: w };
    case 180: return { x: 1-x-w, y: 1-y-h, w, h };
    case 270: return { x: y, y: 1-x-w, w: h, h: w };
    default: return { x, y, w, h };
  }
}

export function computeOcrHighlightBoxes(layout: OcrPageLayout,
  viewport: { width: number; height: number; rotation: number }, chunkText: string,
  matchedTerms: string[], primaryKind: 'excerpt'|'evidence' = 'excerpt') {
  const { pageText, items } = buildOcrPageTextIndex(layout.words);
  const match = findFuzzyChunkRanges(pageText, chunkText);
  const lines = new Map<string, PdfHighlightBox[]>();
  const terms = new Set(matchedTerms.flatMap(t => normalizeOcrText(t, true).split(' ')).filter(Boolean));
  const termBoxes: PdfHighlightBox[] = [];
  for (const { word, rawStart, rawEnd } of items) {
    const inside = match.ranges.some(r => r.start < rawEnd && r.end > rawStart);
    const keywords = match.matchTier === 'keywords';
    if (!inside && !keywords) continue;
    const rect = rotateNormalizedRect(word, viewport.rotation - layout.rotation);
    const box = { left: rect.x * viewport.width, top: rect.y * viewport.height,
      width: rect.w * viewport.width, height: rect.h * viewport.height };
    if (inside && !keywords) {
      const key = [word.block, word.paragraph, word.line].join('/');
      if (!lines.has(key)) lines.set(key, []);
      lines.get(key)!.push({ ...box, kind: primaryKind });
    }
    if ((keywords && inside) || normalizeOcrText(word.text, true).split(' ').some(t => terms.has(t))) {
      termBoxes.push({ ...box, kind: 'term' });
    }
  }
  return { ...match, boxes: [...Array.from(lines.values()).flatMap(mergeLineBoxes), ...termBoxes] };
}
