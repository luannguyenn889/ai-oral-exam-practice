export interface HighlightSegment {
  text: string;
  highlighted: boolean;
}

export interface DocumentExcerptSegments {
  before: string;
  match: string;
  after: string;
  found: boolean;
}

const STOPWORDS = new Set([
  'la', 'là', 'gi', 'gì', 'nao', 'nào', 'nhu', 'như', 'the', 'thế', 'cua', 'của',
  'va', 'và', 'trong', 've', 'về', 'cho', 'khi', 'voi', 'với', 'tai', 'tại', 'tu', 'từ',
  'hay', 'hoac', 'hoặc', 'cac', 'các', 'nhung', 'những', 'mot', 'một', 'nay', 'này',
  'kia', 'do', 'đó', 'duoc', 'được', 'khong', 'không', 'co', 'có', 'de', 'để', 'neu', 'nếu',
  'thi', 'thì', 'ma', 'mà', 'da', 'đã', 'se', 'sẽ', 'dang', 'đang', 'bi', 'bị', 'bang', 'bằng',
  'and', 'or', 'for', 'with', 'what', 'how', 'why', 'when', 'where', 'which', 'who',
  'are', 'was', 'were', 'can', 'could', 'should', 'would', 'from', 'into', 'this', 'that',
]);

function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

export function extractQueryTerms(query?: string): string[] {
  if (!query || !query.trim()) return [];
  const rawTokens = query.match(/[0-9A-Za-zÀ-ỹ]+(?:[-_][0-9A-Za-zÀ-ỹ]+)*/g) || [];
  const seen = new Set<string>();
  const result: string[] = [];
  for (const tok of rawTokens) {
    const low = tok.toLowerCase();
    if (low.length < 2 || STOPWORDS.has(low) || seen.has(low)) continue;
    seen.add(low);
    result.push(tok);
  }
  return result;
}

export function splitRagHighlightSegments(
  text: string,
  terms?: string[] | null,
  fallbackQuery?: string,
): HighlightSegment[] {
  if (!text) return [];
  const merged: string[] = [];
  const seen = new Set<string>();
  for (const item of [...(terms || []), ...extractQueryTerms(fallbackQuery)]) {
    const cleaned = (item || '').trim();
    const low = cleaned.toLowerCase();
    if (low.length < 2 || seen.has(low)) continue;
    seen.add(low);
    merged.push(cleaned);
  }

  if (merged.length === 0) {
    return [{ text, highlighted: false }];
  }

  merged.sort((a, b) => b.length - a.length);
  const pattern = new RegExp(`(${merged.slice(0, 18).map(escapeRegExp).join('|')})`, 'gi');
  const parts = text.split(pattern);
  if (parts.length <= 1) {
    return [{ text, highlighted: false }];
  }

  const termSet = new Set(merged.map((t) => t.toLowerCase()));
  const segments: HighlightSegment[] = [];
  for (const part of parts) {
    if (!part) continue;
    segments.push({
      text: part,
      highlighted: termSet.has(part.toLowerCase()),
    });
  }
  return segments;
}

export function stripRagChunkPrefix(chunkText: string): string {
  const trimmed = (chunkText || '').trim();
  if (trimmed.startsWith('[')) {
    const nl = trimmed.indexOf(']\n');
    if (nl !== -1) {
      return trimmed.slice(nl + 2).trim();
    }
  }
  return trimmed;
}

export function isPdfSource(source?: string | null): boolean {
  return (source || '').trim().toLowerCase().endsWith('.pdf');
}

export function isOfficePreviewSource(source?: string | null): boolean {
  const lower = (source || '').trim().toLowerCase();
  return lower.endsWith('.docx') || lower.endsWith('.pptx');
}

export function isPptxSource(source?: string | null): boolean {
  return (source || '').trim().toLowerCase().endsWith('.pptx');
}

export interface DocumentOffsetHint {
  start?: number | null;
  end?: number | null;
}

/**
 * Tìm đoạn chunk tương ứng trong toàn văn tài liệu preview (chịu được khác biệt xuống dòng / khoảng trắng).
 * Nếu có offsetHint hợp lệ, kiểm tra trực tiếp trong cửa sổ nhỏ quanh offset trước (O(1)) rồi mới fallback quét toàn văn.
 */
export function locateChunkInDocument(
  docContent: string,
  chunkText: string,
  offsetHint?: DocumentOffsetHint,
): DocumentExcerptSegments {
  if (!docContent) {
    return { before: '', match: '', after: '', found: false };
  }
  const body = stripRagChunkPrefix(chunkText);
  if (!body) {
    return { before: docContent, match: '', after: '', found: false };
  }

  if (
    offsetHint &&
    typeof offsetHint.start === 'number' &&
    typeof offsetHint.end === 'number' &&
    offsetHint.start >= 0 &&
    offsetHint.end > offsetHint.start &&
    offsetHint.start < docContent.length
  ) {
    const winStart = Math.max(0, Math.floor(offsetHint.start) - 120);
    const winEnd = Math.min(docContent.length, Math.floor(offsetHint.end) + 120);
    const localSlice = docContent.slice(winStart, winEnd);
    const localHit = locateChunkInSlice(localSlice, body);
    if (localHit) {
      const absStart = winStart + localHit.start;
      const absEnd = winStart + localHit.end;
      return {
        before: docContent.slice(0, absStart),
        match: docContent.slice(absStart, absEnd),
        after: docContent.slice(absEnd),
        found: true,
      };
    }
  }

  const fullHit = locateChunkInSlice(docContent, body);
  if (fullHit) {
    return {
      before: docContent.slice(0, fullHit.start),
      match: docContent.slice(fullHit.start, fullHit.end),
      after: docContent.slice(fullHit.end),
      found: true,
    };
  }

  return { before: docContent, match: '', after: '', found: false };
}

function locateChunkInSlice(
  docContent: string,
  body: string,
): { start: number; end: number } | null {
  // Thử tìm chuỗi các từ đầu tiên của chunk bằng regex cho phép khoảng trắng/xuống dòng bất kỳ
  const lines = body
    .split(/\n+/)
    .map((l) => l.trim())
    .filter((l) => l.length >= 25 && !l.startsWith('['));
  const candidateProbes = [
    body,
    ...(lines.length > 1 ? [lines[0], lines[1]] : []),
  ];

  for (const probeText of candidateProbes) {
    const words = probeText.split(/\s+/).filter(Boolean);
    const windowSizes = [
      Math.min(words.length, 28),
      Math.min(words.length, 14),
      Math.min(words.length, 8),
    ];

    for (const size of windowSizes) {
      if (size < 4) continue;
      const sliceWords = words.slice(0, size);
      const headRegex = new RegExp(sliceWords.map(escapeRegExp).join('\\s+'), 'i');
      const headMatch = headRegex.exec(docContent);
      if (!headMatch) continue;

      const start = headMatch.index;
      // Cố gắng kéo dài vùng highlight tới hết đoạn chunk (hoặc tối đa chiều dài chunk + 120 ký tự)
      let end = Math.min(docContent.length, start + Math.max(headMatch[0].length, body.length));
      if (words.length > size) {
        const tailWords = words.slice(Math.max(size, words.length - 8));
        if (tailWords.length >= 3) {
          const tailRegex = new RegExp(tailWords.map(escapeRegExp).join('\\s+'), 'i');
          const searchWindow = docContent.slice(start, Math.min(docContent.length, start + body.length + 320));
          const tailMatch = tailRegex.exec(searchWindow);
          if (tailMatch) {
            end = start + tailMatch.index + tailMatch[0].length;
          }
        }
      }

      return { start, end };
    }
  }

  return null;
}
