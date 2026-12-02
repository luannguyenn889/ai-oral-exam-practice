import { Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ErrorCitation } from '../../../../shared/models';

@Component({
  selector: 'app-error-citation-list',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './error-citation-list.component.html',
  styleUrl: './error-citation-list.component.css',
})
export class ErrorCitationListComponent {
  @Input() citations: ErrorCitation[] | undefined;
  @Input() fallbackMissing: string[] | undefined;
}
