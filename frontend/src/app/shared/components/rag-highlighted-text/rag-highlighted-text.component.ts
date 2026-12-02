import { CommonModule } from '@angular/common';
import { ChangeDetectionStrategy, Component, Input, OnChanges } from '@angular/core';
import {
  HighlightSegment,
  splitRagHighlightSegments,
} from '../../utils/rag-highlight.util';

@Component({
  selector: 'app-rag-highlighted-text',
  standalone: true,
  imports: [CommonModule],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `@for (seg of segments; track $index) {@if (seg.highlighted) {<mark class="rag-highlight">{{ seg.text }}</mark>}@else {<span>{{ seg.text }}</span>}}`,
  styles: [
    `
      :host {
        display: inline;
      }

      .rag-highlight {
        background-color: #fef08a;
        color: #713f12;
        font-weight: 600;
        padding: 0 2px;
        border-radius: 3px;
      }
    `,
  ],
})
export class RagHighlightedTextComponent implements OnChanges {
  @Input() text = '';
  @Input() terms?: string[] | null = [];
  @Input() fallbackQuery = '';

  segments: HighlightSegment[] = [];

  ngOnChanges(): void {
    this.segments = splitRagHighlightSegments(this.text, this.terms, this.fallbackQuery);
  }
}
