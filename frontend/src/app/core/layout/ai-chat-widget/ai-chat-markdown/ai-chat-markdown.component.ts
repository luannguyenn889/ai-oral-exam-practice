import { CommonModule } from '@angular/common';
import { Component, EventEmitter, Input, OnChanges, Output } from '@angular/core';
import { RagChatCitation } from '../../../../shared/models';

interface InlineToken {
  type: 'text' | 'bold' | 'italic' | 'code' | 'ref';
  value: string;
  refIndex?: number;
  tooltip?: string;
}

interface ListItemNode {
  tokens: InlineToken[];
  level: 0 | 1;
}

interface MarkdownBlock {
  type: 'heading' | 'sectionTitle' | 'ul' | 'ol' | 'paragraph';
  tokens?: InlineToken[];
  items?: ListItemNode[];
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
        gap: 8px;
        font-size: 0.84375rem;
        line-height: 1.58;
        color: inherit;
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

      /* Tiêu đề nhóm nổi bật (thay vì bullet phẳng cùng cấp với ý con) */
      .ai-chat-md__section-title {
        margin: 4px 0 0 0;
        padding: 4px 8px;
        border-left: 3px solid #2563eb;
        border-radius: 0 6px 6px 0;
        background: #f0f7ff;
        color: #1e3a8a;
        font-size: 0.835rem;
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
        gap: 6px;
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
        font-size: 0.7rem;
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
    `,
  ],
})
export class AiChatMarkdownComponent implements OnChanges {
  @Input() content = '';
  @Input() citations: RagChatCitation[] = [];
  @Output() refClick = new EventEmitter<number>();

  blocks: MarkdownBlock[] = [];

  ngOnChanges(): void {
    this.blocks = this.parseMarkdown(this.content || '');
  }

  onRefClick(zeroBasedIndex: number): void {
    this.refClick.emit(zeroBasedIndex);
  }

  private isSectionLeadIn(text: string): boolean {
    const plain = text.replace(/\*\*/g, '').trim();
    if (!plain.endsWith(':')) return false;
    if (plain.length < 6 || plain.length > 120) return false;
    // Chỉ là dòng tiêu đề dẫn nhập kết thúc bằng ':' (không có câu dài phía sau)
    return !plain.slice(0, -1).includes(':');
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

    for (const rawLine of lines) {
      const indentMatch = rawLine.match(/^(\s*)/);
      const indent = indentMatch ? indentMatch[1].replace(/\t/g, '  ').length : 0;
      const line = rawLine.trim();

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

    flushPara();
    flushList();
    return blocks;
  }

  private parseInline(text: string, autoBoldLeadIn: boolean): InlineToken[] {
    let cleaned = text.replace(
      /\(\s*((?:\[REF-\d+\](?:\s*[,;]\s*)?)+)\s*\)/gi,
      (_m, inner: string) => inner.replace(/\s*[,;]\s*/g, ' '),
    );

    if (autoBoldLeadIn && !cleaned.startsWith('**')) {
      const leadMatch = cleaned.match(/^([^:]{2,56}:)(\s+.+)$/);
      if (leadMatch && !leadMatch[1].includes('http')) {
        cleaned = `**${leadMatch[1]}**${leadMatch[2]}`;
      }
    }

    const tokens: InlineToken[] = [];
    const regex = /(\[REF-(\d+)\])|(\*\*([^*\n]+?)\*\*)|(`([^`\n]+?)`)|(\*([^*\n]+?)\*)/gi;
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
      } else if (match[3] && match[4]) {
        tokens.push({ type: 'bold', value: match[4] });
      } else if (match[5] && match[6]) {
        tokens.push({ type: 'code', value: match[6] });
      } else if (match[7] && match[8]) {
        tokens.push({ type: 'italic', value: match[8] });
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
