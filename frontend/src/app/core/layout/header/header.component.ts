import { CommonModule } from '@angular/common';
import { Component, Input, inject } from '@angular/core';
import { Router, RouterModule } from '@angular/router';
import { AuthService } from '../../auth/auth.service';
import { RagTaskManagerService } from '../../services/rag-task-manager.service';
import { ToastService } from '../../services/toast.service';
import { ConfirmDialogService } from '../../services/confirm-dialog.service';
import { UserRole } from '../../../shared/models';

@Component({
  selector: 'app-layout-header',
  standalone: true,
  imports: [CommonModule, RouterModule],
  templateUrl: './header.component.html',
  styleUrl: './header.component.css',
})
export class HeaderComponent {
  @Input() title = '';
  @Input() icon = 'school';
  @Input() roleLabel = '';
  @Input() role: UserRole = 'student';

  readonly authService = inject(AuthService);
  readonly ragTaskManager = inject(RagTaskManagerService);
  private readonly router = inject(Router);
  private readonly toast = inject(ToastService);
  private readonly confirmDialog = inject(ConfirmDialogService);

  async onLogoutClick(): Promise<void> {
    if (this.ragTaskManager.isUploading) {
      const remaining = Math.max(1, this.ragTaskManager.remainingUploadCount);
      const confirmed = await this.confirmDialog.confirm({
        title: 'Xác nhận đăng xuất',
        message: `Đang tải tài liệu lên máy chủ (còn ${remaining} tệp chưa xong). Nếu đăng xuất ngay, các tệp chưa tải lên sẽ bị hủy.`,
        detail: 'Bạn có chắc chắn muốn dừng quá trình tải lên và đăng xuất không?',
        confirmLabel: 'Đăng xuất ngay',
        cancelLabel: 'Tiếp tục tải lên',
        tone: 'warning',
        icon: 'logout',
      });
      if (!confirmed) {
        return;
      }
      this.ragTaskManager.cleanupForLogout();
    } else if (this.ragTaskManager.isSyncing) {
      this.ragTaskManager.cleanupForLogout();
      this.toast.info(
        'Quá trình lập chỉ mục RAG vẫn tiếp tục chạy nền trên máy chủ và sẽ tự hoàn tất.',
      );
    }

    this.authService.logout();
    void this.router.navigate(['/login']);
  }
}
