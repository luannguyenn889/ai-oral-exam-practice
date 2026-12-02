import {
  extractQueryTerms,
  locateChunkInDocument,
  stripRagChunkPrefix,
} from './rag-highlight.util';

export interface PdfHighlightBox {
  left: number;
  top: number;
  width: number;
  height: number;
  kind: 'excerpt' | 'term';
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

interface IndexedTextItem {
  item: PdfTextItemLike;
  rawStart: number;
  rawEnd: number;
}

function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

/**
 * Ghép các TextItem của 1 trang PDF.js thành chuỗi liên tục kèm ánh xạ vị trí từng item.
 */
export function buildPageTextIndex(items: PdfTextItemLike[]): {
  pageText: string;
  indexed: IndexedTextItem[];
} {
  let pageText = '';
  const indexed: IndexedTextItem[] = [];

  for (const item of items) {
    const str = item?.str ?? '';
    if (!str) continue;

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

  return { pageText, indexed };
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
 * Tính danh sách tọa độ CSS để tô vàng đoạn RAG & từ khóa trực tiếp trên mặt trang PDF.
 */
export function computePdfHighlightBoxes(
  items: PdfTextItemLike[],
  viewport: PdfViewportLike,
  multiplyTransform: (m1: number[], m2: number[]) => number[],
  chunkText: string,
  matchedTerms: string[] = [],
): { boxes: PdfHighlightBox[]; excerptFound: boolean } {
  const { pageText, indexed } = buildPageTextIndex(items);
  if (!pageText || indexed.length === 0) {
    return { boxes: [], excerptFound: false };
  }

  const ranges = findChunkRangesInPage(pageText, chunkText);
  const excerptFound = ranges.length > 0;
  const terms = [
    ...(matchedTerms || []),
    ...extractQueryTerms(stripRagChunkPrefix(chunkText).slice(0, 0)),
  ]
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
  };
}
