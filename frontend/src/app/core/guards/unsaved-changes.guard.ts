import { inject } from '@angular/core';
import { CanDeactivateFn } from '@angular/router';
import { ConfirmDialogService } from '../services/confirm-dialog.service';

export interface HasUnsavedChanges {
  hasUnsavedChanges(): boolean;
}

export const unsavedChangesGuard: CanDeactivateFn<HasUnsavedChanges> = async (component) => {
  if (!component || typeof component.hasUnsavedChanges !== 'function') {
    return true;
  }
  if (!component.hasUnsavedChanges()) {
    return true;
  }

  const confirmDialog = inject(ConfirmDialogService);
  return confirmDialog.confirm({
    title: 'Thay đổi chưa được lưu',
    message: 'Bạn có thay đổi chưa lưu. Nếu rời khỏi trang này, các chỉnh sửa có thể bị mất.',
    confirmLabel: 'Rời khỏi trang',
    cancelLabel: 'Ở lại chỉnh sửa',
    tone: 'warning',
    icon: 'warning',
  });
};
