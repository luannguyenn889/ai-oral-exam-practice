import { Injectable } from '@angular/core';
import { BehaviorSubject } from 'rxjs';

export interface ConfirmDialogOptions {
  title: string;
  message: string;
  detail?: string;
  confirmLabel?: string;
  cancelLabel?: string;
  tone?: 'danger' | 'warning' | 'primary';
  icon?: string;
}

export interface ConfirmDialogState {
  options: ConfirmDialogOptions;
  resolve: (confirmed: boolean) => void;
}

@Injectable({
  providedIn: 'root',
})
export class ConfirmDialogService {
  private readonly stateSubject = new BehaviorSubject<ConfirmDialogState | null>(null);
  readonly state$ = this.stateSubject.asObservable();

  confirm(options: ConfirmDialogOptions): Promise<boolean> {
    const existing = this.stateSubject.value;
    if (existing) {
      existing.resolve(false);
    }

    return new Promise<boolean>((resolve) => {
      this.stateSubject.next({
        options: {
          confirmLabel: 'Xác nhận',
          cancelLabel: 'Hủy bỏ',
          tone: 'primary',
          ...options,
        },
        resolve,
      });
    });
  }

  respond(result: boolean): void {
    const current = this.stateSubject.value;
    if (!current) return;
    this.stateSubject.next(null);
    current.resolve(result);
  }
}
