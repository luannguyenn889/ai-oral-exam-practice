import { CommonModule } from '@angular/common';
import { Component, EventEmitter, Input, Output } from '@angular/core';

@Component({
  selector: 'app-rag-document-preview',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './rag-document-preview.component.html',
  styleUrl: './rag-document-preview.component.css',
})
export class RagDocumentPreviewComponent {
  @Input({ required: true }) fileName = '';
  @Input() loading = false;
  @Input() content = '';
  @Input() totalChars = 0;
  @Input() serverFileUrl = '';
  @Output() closed = new EventEmitter<void>();
}
