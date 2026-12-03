import { CommonModule } from '@angular/common';
import { Component, EventEmitter, Input, Output } from '@angular/core';
import { RagChatCitation, RagChatMessage } from '../../../../shared/models';
import { AiChatMarkdownComponent } from '../ai-chat-markdown/ai-chat-markdown.component';

export interface ChatApplyEvent {
  target: 'content' | 'sampleAnswer';
  text: string;
}

export interface ChatPreviewCitationEvent {
  message: RagChatMessage;
  citation: RagChatCitation;
  index: number;
}

@Component({
  selector: 'app-ai-chat-message',
  standalone: true,
  imports: [CommonModule, AiChatMarkdownComponent],
  templateUrl: './ai-chat-message.component.html',
  styleUrl: './ai-chat-message.component.css',
})
export class AiChatMessageComponent {
  @Input({ required: true }) message!: RagChatMessage;
  @Input() selectedCourseCode = '';
  @Input() isInstructor = false;
  @Input() inQuestionEditor = false;
  @Input() sending = false;
  @Input() isCopied = false;

  @Output() copy = new EventEmitter<RagChatMessage>();
  @Output() applyToEditor = new EventEmitter<ChatApplyEvent>();
  @Output() condense = new EventEmitter<void>();
  @Output() regenerate = new EventEmitter<void>();
  @Output() makeHarder = new EventEmitter<void>();
  @Output() previewCitation = new EventEmitter<ChatPreviewCitationEvent>();

  citationsExpanded = false;
  activeCitationIdx: number | null = null;

  toggleCitations(): void {
    this.citationsExpanded = !this.citationsExpanded;
    if (!this.citationsExpanded) {
      this.activeCitationIdx = null;
    }
  }

  toggleCitationSnippet(idx: number): void {
    this.activeCitationIdx = this.activeCitationIdx === idx ? null : idx;
  }

  onInlineRefClick(zeroIdx: number): void {
    const list = this.message.citations || [];
    if (list.length === 0) return;
    const safeIdx = Math.min(Math.max(0, zeroIdx), list.length - 1);
    this.citationsExpanded = true;
    this.activeCitationIdx = safeIdx;
  }

  getCitationBadgeLabel(cit: RagChatCitation): string {
    const shortSource = cit.source.replace(/\.(pdf|docx|pptx|txt)$/i, '');
    const parts = [cit.sectionTitle || shortSource];
    if (cit.pageStart !== null && cit.pageStart !== undefined) {
      const pageLabel =
        cit.pageEnd && cit.pageEnd !== cit.pageStart
          ? `Trang ${cit.pageStart}-${cit.pageEnd}`
          : `Trang ${cit.pageStart}`;
      parts.push(pageLabel);
    }
    return parts.join(' - ');
  }

  canPreviewCitation(cit: RagChatCitation): boolean {
    return Boolean((this.message.courseId || this.selectedCourseCode) && cit.source);
  }

  onPreviewCitation(cit: RagChatCitation, index: number): void {
    this.previewCitation.emit({ message: this.message, citation: cit, index });
  }

  onApplySuggestedQuestion(): void {
    const extracted = this.extractSuggestedQuestion(this.message.content);
    this.applyToEditor.emit({ target: 'content', text: extracted });
  }

  onApplySampleAnswer(): void {
    this.applyToEditor.emit({ target: 'sampleAnswer', text: this.message.content });
  }

  private extractSuggestedQuestion(content: string): string {
    // Ưu tiên trích câu hỏi trong dấu ngoặc kép nằm gần cuối câu trả lời (thường là gợi ý câu hỏi phát vấn)
    const quotedMatches = Array.from(content.matchAll(/["“]([^"”]{15,320}\?)["”]/g));
    if (quotedMatches.length > 0) {
      return quotedMatches[quotedMatches.length - 1][1].trim();
    }
    // Hoặc dòng kết thúc bằng dấu '?' dài đủ làm câu hỏi
    const lines = content
      .split('\n')
      .map((l) => l.replace(/^[-*•\d.)\s]+/, '').replace(/\*\*/g, '').trim())
      .filter((l) => l.endsWith('?') && l.length >= 20);
    if (lines.length > 0) {
      return lines[lines.length - 1];
    }
    return content;
  }
}
