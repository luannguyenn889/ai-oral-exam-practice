import { CommonModule } from '@angular/common';
import { Component, EventEmitter, Input, OnChanges, Output } from '@angular/core';
import { RagChatCitation } from '../../../../shared/models';

interface InlineToken {
  type: 'text' | 'bold' | 'italic' | 'code' | 'ref' | 'link';
  value: string;
  href?: string;
  refIndex?: number;
  tooltip?: string;
}

interface ListItemNode {
  tokens: InlineToken[];
  level: 0 | 1;
}

interface MarkdownBlock {
  type: 'heading' | 'sectionTitle' | 'ul' | 'ol' | 'paragraph' | 'codeBlock' | 'table';
  tokens?: InlineToken[];
  items?: ListItemNode[];
  language?: string;
  code?: string;
  headers?: InlineToken[][];
  rows?: InlineToken[][][];
}

@Component({
  selector: 'app-ai-chat-markdown',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="ai-chat-md">
      @for (block of blocks; track $index) {
        @switch (block.type) {
          @case ('heading') {
            <h4 class="ai-chat-md__heading">
              <ng-container *ngTemplateOutlet="inlineTpl; context: { tokens: block.tokens || [] }" />
            </h4>
          }
          @case ('sectionTitle') {
            <div class="ai-chat-md__section-title">
              <ng-container *ngTemplateOutlet="inlineTpl; context: { tokens: block.tokens || [] }" />
            </div>
          }
          @case ('ul') {
            <ul class="ai-chat-md__list">
              @for (item of block.items || []; track $index) {
                <li
                  class="ai-chat-md__item"
                  [class.ai-chat-md__item--nested]="item.level === 1"
                >
                  <ng-container *ngTemplateOutlet="inlineTpl; context: { tokens: item.tokens }" />
                </li>
              }
            </ul>
          }
          @case ('ol') {
            <ol class="ai-chat-md__list ai-chat-md__list--ordered">
              @for (item of block.items || []; track $index) {
                <li
                  class="ai-chat-md__item"
                  [class.ai-chat-md__item--nested]="item.level === 1"
                >
                  <ng-container *ngTemplateOutlet="inlineTpl; context: { tokens: item.tokens }" />
                </li>
              }
            </ol>
          }
          @case ('codeBlock') {
            <div class="ai-chat-md__code-block">
              <div class="ai-chat-md__code-head">
                <span class="ai-chat-md__code-lang">{{ block.language || 'code' }}</span>
                <button
                  type="button"
                  class="ai-chat-md__code-copy"
                  [class.ai-chat-md__code-copy--copied]="copiedBlockIdx === $index"
                  (click)="copyCodeBlock(block.code || '', $index)"
                  title="Sao chép đoạn mã"
                >
                  <span class="material-symbols-outlined" aria-hidden="true">
                    {{ copiedBlockIdx === $index ? 'check' : 'content_copy' }}
                  </span>
                  <span>{{ copiedBlockIdx === $index ? 'Đã chép' : 'Sao chép' }}</span>
                </button>
              </div>
              <pre class="ai-chat-md__pre"><code>{{ block.code }}</code></pre>
            </div>
          }
          @case ('table') {
            <div class="ai-chat-md__table-wrap">
              <table class="ai-chat-md__table">
                <thead>
                  <tr>
                    @for (cell of block.headers || []; track $index) {
                      <th>
                        <ng-container *ngTemplateOutlet="inlineTpl; context: { tokens: cell }" />
                      </th>
                    }
                  </tr>
                </thead>
                <tbody>
                  @for (row of block.rows || []; track $index) {
                    <tr>
                      @for (cell of row; track $index) {
                        <td>
                          <ng-container *ngTemplateOutlet="inlineTpl; context: { tokens: cell }" />
                        </td>
                      }
                    </tr>
                  }
                </tbody>
              </table>
            </div>
          }
          @default {
            <p class="ai-chat-md__p">
              <ng-container *ngTemplateOutlet="inlineTpl; context: { tokens: block.tokens || [] }" />
            </p>
          }
        }
      }
    </div>

    <ng-template #inlineTpl let-tokens="tokens">
      @for (tok of tokens; track $index) {
        @switch (tok.type) {
          @case ('bold') {
            <strong class="ai-chat-md__bold">{{ tok.value }}</strong>
          }
          @case ('italic') {
            <em>{{ tok.value }}</em>
          }
          @case ('code') {
            <code class="ai-chat-md__code">{{ tok.value }}</code>
          }
          @case ('ref') {
            <button
              type="button"
              class="ai-chat-md__ref"
              [attr.title]="tok.tooltip || 'Xem nguồn trích dẫn [' + tok.value + ']'"
              (click)="onRefClick(tok.refIndex!)"
            >
              [{{ tok.value }}]
            </button>
          }
          @case ('link') {
            <a
              class="ai-chat-md__link"
              [href]="tok.href"
              target="_blank"
              rel="noopener noreferrer"
            >
              {{ tok.value }}
            </a>
          }
          @default {
            <span>{{ tok.value }}</span>
          }
        }
      }
    </ng-template>
  `,
  styles: [
    `
      .ai-chat-md {
        display: flex;
        flex-direction: column;
        gap: 9px;
        width: 100%;
        min-width: 0;
        max-width: 100%;
        font-size: 0.855rem;
        line-height: 1.62;
        color: inherit;
        overflow-wrap: anywhere;
        word-break: break-word;
      }

      .ai-chat-md__p {
        margin: 0;
      }

      .ai-chat-md__heading {
        margin: 4px 0 0 0;
        font-size: 0.875rem;
        font-weight: 700;
        color: #0f172a;
        line-height: 1.4;
      }

      /* Tiêu đề nhóm tối giản (Swiss Minimalist — tránh hộp lồng hộp nặng nề) */
      .ai-chat-md__section-title {
        margin: 4px 0 2px 0;
        padding: 0 0 6px 0;
        border-bottom: 1px solid #e2e8f0;
        color: #0f172a;
        font-size: 0.855rem;
        font-weight: 700;
        line-height: 1.42;
      }

      .ai-chat-md__section-title:first-child {
        margin-top: 0;
      }

      .ai-chat-md__list {
        margin: 0;
        padding-left: 18px;
        display: flex;
        flex-direction: column;
        gap: 8px;
      }

      .ai-chat-md__list--ordered {
        padding-left: 20px;
      }

      .ai-chat-md__item {
        padding-left: 2px;
      }

      .ai-chat-md__item::marker {
        color: #2563eb;
        font-weight: 600;
      }

      /* Ý con thụt lề rõ ràng để tạo phân cấp thị giác */
      .ai-chat-md__item--nested {
        margin-left: 16px;
        list-style-type: circle;
        color: #334155;
        font-size: 0.825rem;
      }

      .ai-chat-md__item--nested::marker {
        color: #64748b;
      }

      .ai-chat-md__bold {
        font-weight: 700;
        color: #0f172a;
      }

      .ai-chat-md__code {
        padding: 1px 5px;
        border-radius: 5px;
        background: #f1f5f9;
        border: 1px solid #e2e8f0;
        font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
        font-size: 0.78rem;
        color: #1e40af;
      }

      .ai-chat-md__ref {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        margin: 0 2px;
        padding: 0 5px;
        min-height: 18px;
        border-radius: 999px;
        border: 1px solid #bfdbfe;
        background: #eff6ff;
        color: #1d4ed8;
        font-family: inherit;
        font-size: 0.75rem;
        font-weight: 700;
        line-height: 1.2;
        vertical-align: 1px;
        cursor: pointer;
        transition: background-color 120ms ease, border-color 120ms ease, transform 120ms ease;
      }

      .ai-chat-md__ref:hover {
        background: #dbeafe;
        border-color: #3b82f6;
        transform: translateY(-1px);
      }

      .ai-chat-md__ref:focus-visible {
        outline: 2px solid #2563eb;
        outline-offset: 1px;
      }

      .ai-chat-md__link {
        color: #1d4ed8;
        text-decoration: underline;
        text-underline-offset: 2px;
      }

      .ai-chat-md__link:hover {
        color: #1e40af;
      }

      /* Fenced code block */
      .ai-chat-md__code-block {
        border: 1px solid #dbe4f0;
        border-radius: 10px;
        background: #f8fafc;
        overflow: hidden;
      }

      .ai-chat-md__code-head {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 8px;
        padding: 5px 10px;
        background: #f1f5f9;
        border-bottom: 1px solid #e2e8f0;
      }

      .ai-chat-md__code-lang {
        font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: lowercase;
        color: #475569;
      }

      .ai-chat-md__code-copy {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        padding: 2px 7px;
        border: 1px solid #cbd5e1;
        border-radius: 6px;
        background: #ffffff;
        color: #334155;
        font-family: inherit;
        font-size: 0.75rem;
        font-weight: 500;
        cursor: pointer;
        transition: background-color 120ms ease, border-color 120ms ease, color 120ms ease;
      }

      .ai-chat-md__code-copy:hover {
        background: #eff6ff;
        border-color: #93c5fd;
        color: #1d4ed8;
      }

      .ai-chat-md__code-copy:focus-visible {
        outline: 2px solid #2563eb;
        outline-offset: 1px;
      }

      .ai-chat-md__code-copy--copied {
        background: #dcfce7;
        border-color: #86efac;
        color: #15803d;
      }

      .ai-chat-md__code-copy .material-symbols-outlined {
        font-size: 13px;
      }

      .ai-chat-md__pre {
        margin: 0;
        padding: 10px 12px;
        overflow-x: auto;
        font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
        font-size: 0.78rem;
        line-height: 1.5;
        color: #0f172a;
        white-space: pre;
      }

      /* Markdown table */
      .ai-chat-md__table-wrap {
        width: 100%;
        overflow-x: auto;
        border: 1px solid #e2e8f0;
        border-radius: 9px;
        background: #ffffff;
      }

      .ai-chat-md__table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.79rem;
        line-height: 1.45;
      }

      .ai-chat-md__table th,
      .ai-chat-md__table td {
        padding: 7px 10px;
        text-align: left;
        border-bottom: 1px solid #e2e8f0;
        vertical-align: top;
      }

      .ai-chat-md__table th {
        background: #f8fafc;
        color: #0f172a;
        font-weight: 700;
        white-space: nowrap;
      }

      .ai-chat-md__table tbody tr:last-child td {
        border-bottom: 0;
      }

      .ai-chat-md__table tbody tr:nth-child(even) {
        background: #fcfdff;
      }
    `,
  ],
})
export class AiChatMarkdownComponent implements OnChanges {
  @Input() content = '';
  @Input() citations: RagChatCitation[] = [];
  @Output() refClick = new EventEmitter<number>();

  blocks: MarkdownBlock[] = [];
  copiedBlockIdx: number | null = null;

  ngOnChanges(): void {
    this.blocks = this.parseMarkdown(this.content || '');
  }

  onRefClick(zeroBasedIndex: number): void {
    this.refClick.emit(zeroBasedIndex);
  }

  copyCodeBlock(code: string, idx: number): void {
    if (typeof navigator === 'undefined' || !navigator.clipboard) return;
    void navigator.clipboard.writeText(code);
    this.copiedBlockIdx = idx;
    setTimeout(() => {
      if (this.copiedBlockIdx === idx) {
        this.copiedBlockIdx = null;
      }
    }, 1600);
  }

  private isSectionLeadIn(text: string): boolean {
    const plain = text.replace(/\*\*/g, '').trim();
    if (!plain.endsWith(':')) return false;
    if (plain.length < 6 || plain.length > 200) return false;
    // Chỉ là dòng tiêu đề dẫn nhập kết thúc bằng ':' (không có câu dài phía sau)
    return !plain.slice(0, -1).includes(':');
  }

  private isTableSeparator(line: string): boolean {
    if (!line.includes('|') || !line.includes('-')) return false;
    const cells = this.splitTableRow(line);
    return cells.length >= 2 && cells.every((c) => /^:?-{3,}:?$/.test(c.trim()));
  }

  private splitTableRow(line: string): string[] {
    let cleaned = line.trim();
    if (cleaned.startsWith('|')) cleaned = cleaned.slice(1);
    if (cleaned.endsWith('|')) cleaned = cleaned.slice(0, -1);
    return cleaned.split('|').map((c) => c.trim());
  }

  private parseMarkdown(raw: string): MarkdownBlock[] {
    const normalized = raw.replace(/\r\n/g, '\n').trim();
    if (!normalized) return [];

    const expanded = normalized.replace(
      /([^\n])\s+-\s+(?=(?:Ý\s*\d+|Câu\s*\d+|Bước\s*\d+|Tiêu chí\s*\d+|\*\*))/g,
      '$1\n- ',
    );
    const lines = expanded.split('\n');
    const blocks: MarkdownBlock[] = [];

    let listType: 'ul' | 'ol' | null = null;
    let listItems: ListItemNode[] = [];
    let paraLines: string[] = [];
    let inCodeFence = false;
    let codeLang = '';
    let codeLines: string[] = [];

    const flushPara = () => {
      if (paraLines.length > 0) {
        const joined = paraLines.join(' ').trim();
        if (joined) {
          if (this.isSectionLeadIn(joined)) {
            blocks.push({
              type: 'sectionTitle',
              tokens: this.parseInline(joined.replace(/^\*\*|\*\*$/g, ''), false),
            });
          } else {
            blocks.push({ type: 'paragraph', tokens: this.parseInline(joined, false) });
          }
        }
        paraLines = [];
      }
    };

    const flushList = () => {
      if (listType && listItems.length > 0) {
        blocks.push({ type: listType, items: listItems });
      }
      listType = null;
      listItems = [];
    };

    for (let i = 0; i < lines.length; i++) {
      const rawLine = lines[i];
      const trimmed = rawLine.trim();

      // Fenced code blocks ```lang ... ```
      const fenceMatch = trimmed.match(/^```([a-zA-Z0-9_+#.-]*)\s*$/);
      if (fenceMatch) {
        if (!inCodeFence) {
          flushPara();
          flushList();
          inCodeFence = true;
          codeLang = fenceMatch[1] || '';
          codeLines = [];
        } else {
          blocks.push({
            type: 'codeBlock',
            language: codeLang,
            code: codeLines.join('\n'),
          });
          inCodeFence = false;
          codeLang = '';
          codeLines = [];
        }
        continue;
      }

      if (inCodeFence) {
        codeLines.push(rawLine);
        continue;
      }

      // Markdown tables: header row + |---| separator row
      if (
        trimmed.includes('|') &&
        i + 1 < lines.length &&
        this.isTableSeparator(lines[i + 1].trim())
      ) {
        flushPara();
        flushList();
        const headers = this.splitTableRow(trimmed).map((cell) => this.parseInline(cell, false));
        const rows: InlineToken[][][] = [];
        i += 2;
        while (i < lines.length) {
          const rowTrimmed = lines[i].trim();
          if (!rowTrimmed || !rowTrimmed.includes('|')) {
            i--;
            break;
          }
          const cells = this.splitTableRow(rowTrimmed);
          while (cells.length < headers.length) cells.push('');
          rows.push(cells.slice(0, headers.length).map((cell) => this.parseInline(cell, false)));
          i++;
        }
        blocks.push({ type: 'table', headers, rows });
        continue;
      }

      const indentMatch = rawLine.match(/^(\s*)/);
      const indent = indentMatch ? indentMatch[1].replace(/\t/g, '  ').length : 0;
      const line = trimmed;

      if (!line) {
        flushPara();
        flushList();
        continue;
      }

      const headingMatch = line.match(/^#{1,4}\s+(.+)$/);
      if (headingMatch) {
        flushPara();
        flushList();
        blocks.push({
          type: 'heading',
          tokens: this.parseInline(headingMatch[1].trim(), false),
        });
        continue;
      }

      const ulMatch = line.match(/^[-*•]\s+(.+)$/);
      if (ulMatch) {
        const body = ulMatch[1].trim();
        // Nếu bullet cấp 0 chỉ là tiêu đề nhóm dẫn nhập kết thúc bằng ':' -> tách thành sectionTitle
        if (indent < 2 && this.isSectionLeadIn(body)) {
          flushPara();
          flushList();
          blocks.push({
            type: 'sectionTitle',
            tokens: this.parseInline(body.replace(/^\*\*|\*\*$/g, ''), false),
          });
          continue;
        }
        flushPara();
        if (listType !== 'ul') {
          flushList();
          listType = 'ul';
        }
        listItems.push({
          level: indent >= 2 ? 1 : 0,
          tokens: this.parseInline(body, true),
        });
        continue;
      }

      const olMatch = line.match(/^\d+[.)]\s+(.+)$/);
      if (olMatch) {
        flushPara();
        if (listType !== 'ol') {
          flushList();
          listType = 'ol';
        }
        listItems.push({
          level: indent >= 2 ? 1 : 0,
          tokens: this.parseInline(olMatch[1].trim(), true),
        });
        continue;
      }

      flushList();
      paraLines.push(line);
    }

    if (inCodeFence && codeLines.length > 0) {
      blocks.push({
        type: 'codeBlock',
        language: codeLang,
        code: codeLines.join('\n'),
      });
    }

    flushPara();
    flushList();
    return blocks;
  }

  private parseInline(text: string, autoBoldLeadIn: boolean): InlineToken[] {
    // Chuẩn hóa đa ref trong ngoặc và biến thể lỗi của LLM (VD: "(REF-1, REF-2)", "[REF 7]", "REF-7]", "REF-3")
    let cleaned = text
      .replace(
        /\(\s*((?:\[?REF[-\s]*\d+\]?(?:\s*[,;]\s*)?)+)\s*\)/gi,
        (_m, inner: string) => inner.replace(/\s*[,;]\s*/g, ' '),
      )
      .replace(/\[?REF[-\s]+(\d+)\]/gi, '[REF-$1]')
      .replace(/\[REF[-\s]+(\d+)\b(?!\])/gi, '[REF-$1]')
      .replace(/(?<!\[)\bREF[-\s]+(\d+)\b(?!\])/gi, '[REF-$1]');

    // Loại bỏ ref vượt ngoài số lượng nguồn thực tế để không rò tag kỹ thuật (VD: [REF-7] khi chỉ có 1 nguồn)
    cleaned = cleaned
      .replace(/\s*\[REF-(\d+)\]/gi, (_full, numStr: string) => {
        const refNum = parseInt(numStr, 10);
        if (this.citations.length > 0 && refNum >= 1 && refNum <= this.citations.length) {
          return ` [REF-${refNum}]`;
        }
        return '';
      })
      .replace(/(\[REF-\d+\])\s*[,;]+\s*(?=\[REF-\d+\])/g, '$1 ')
      .replace(/\s+([.,;:!?])/g, '$1')
      .replace(/[,;]+\s*([.!?])/g, '$1')
      .replace(/,\s*,+/g, ',')
      .trim();

    if (autoBoldLeadIn && !cleaned.startsWith('**')) {
      const leadMatch = cleaned.match(/^([^:]{2,56}:)(\s+.+)$/);
      if (leadMatch && !leadMatch[1].includes('http')) {
        cleaned = `**${leadMatch[1]}**${leadMatch[2]}`;
      }
    }

    const tokens: InlineToken[] = [];
    const regex =
      /(\[REF-(\d+)\])|(\[([^\]]+)\]\((https?:\/\/[^\s)]+)\))|(\*\*([^*\n]+?)\*\*)|(`([^`\n]+?)`)|(\*([^*\n]+?)\*)/gi;
    let lastIndex = 0;
    let match: RegExpExecArray | null;

    while ((match = regex.exec(cleaned)) !== null) {
      if (match.index > lastIndex) {
        tokens.push({ type: 'text', value: cleaned.slice(lastIndex, match.index) });
      }

      if (match[1] && match[2]) {
        const refNum = parseInt(match[2], 10);
        const zeroIdx = Math.max(0, refNum - 1);
        tokens.push({
          type: 'ref',
          value: String(refNum),
          refIndex: zeroIdx,
          tooltip: this.getRefTooltip(zeroIdx),
        });
      } else if (match[3] && match[4] && match[5]) {
        tokens.push({ type: 'link', value: match[4], href: match[5] });
      } else if (match[6] && match[7]) {
        tokens.push({ type: 'bold', value: match[7] });
      } else if (match[8] && match[9]) {
        tokens.push({ type: 'code', value: match[9] });
      } else if (match[10] && match[11]) {
        tokens.push({ type: 'italic', value: match[11] });
      }

      lastIndex = regex.lastIndex;
    }

    if (lastIndex < cleaned.length) {
      tokens.push({ type: 'text', value: cleaned.slice(lastIndex) });
    }

    return tokens;
  }

  private getRefTooltip(zeroIdx: number): string {
    const cit = this.citations[zeroIdx];
    if (!cit) return `Nguồn tham khảo [${zeroIdx + 1}]`;
    const parts = [cit.sectionTitle || cit.source];
    if (cit.pageStart !== null && cit.pageStart !== undefined) {
      parts.push(
        cit.pageEnd && cit.pageEnd !== cit.pageStart
          ? `Trang ${cit.pageStart}-${cit.pageEnd}`
          : `Trang ${cit.pageStart}`,
      );
    }
    return `${parts.join(' · ')} (${cit.source})`;
  }
}
