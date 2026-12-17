import { CommonModule } from '@angular/common';
import {
  Component,
  ElementRef,
  HostListener,
  OnDestroy,
  OnInit,
  ViewChild,
  inject,
} from '@angular/core';
import { Subscription } from 'rxjs';
import { ConfirmDialogService, ConfirmDialogState } from '../../../core/services/confirm-dialog.service';
import { restoreFocusElement, trapFocusInDialog } from '../../utils/modal-a11y.util';

@Component({
  selector: 'app-confirm-dialog',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './confirm-dialog.component.html',
  styleUrl: './confirm-dialog.component.css',
})
export class ConfirmDialogComponent implements OnInit, OnDestroy {
  readonly confirmDialog = inject(ConfirmDialogService);

  @ViewChild('cancelBtn') cancelBtn?: ElementRef<HTMLButtonElement>;
  @ViewChild('confirmBtn') confirmBtn?: ElementRef<HTMLButtonElement>;

  currentState: ConfirmDialogState | null = null;
  private sub: Subscription | null = null;
  private lastFocusedElement: HTMLElement | null = null;
  private previousBodyOverflow = '';
  private bodyOverflowLocked = false;

  ngOnInit(): void {
    this.sub = this.confirmDialog.state$.subscribe((state) => {
      const wasOpen = !!this.currentState;
      this.currentState = state;

      if (state && !wasOpen) {
        this.lastFocusedElement = document.activeElement as HTMLElement | null;
        this.lockBodyScroll();
        setTimeout(() => {
          const target =
            state.options.tone === 'danger'
              ? this.cancelBtn?.nativeElement
              : this.confirmBtn?.nativeElement || this.cancelBtn?.nativeElement;
          target?.focus();
        }, 0);
      } else if (!state && wasOpen) {
        this.unlockBodyScroll();
        const toRestore = this.lastFocusedElement;
        this.lastFocusedElement = null;
        restoreFocusElement(toRestore);
      }
    });
  }

  ngOnDestroy(): void {
    this.sub?.unsubscribe();
    this.unlockBodyScroll();
  }

  @HostListener('document:keydown.escape')
  onEscapeKey(): void {
    if (this.currentState) {
      this.confirmDialog.respond(false);
    }
  }

  onDialogKeydown(event: KeyboardEvent): void {
    trapFocusInDialog(event, event.currentTarget as HTMLElement | null);
  }

  getResolvedIcon(state: ConfirmDialogState): string {
    if (state.options.icon) return state.options.icon;
    if (state.options.tone === 'danger') return 'warning';
    if (state.options.tone === 'warning') return 'help';
    return 'info';
  }

  private lockBodyScroll(): void {
    if (this.bodyOverflowLocked) return;
    this.previousBodyOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    this.bodyOverflowLocked = true;
  }

  private unlockBodyScroll(): void {
    if (!this.bodyOverflowLocked) return;
    document.body.style.overflow = this.previousBodyOverflow;
    this.bodyOverflowLocked = false;
  }
}
