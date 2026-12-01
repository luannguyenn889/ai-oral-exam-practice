import { Injectable, NgZone, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { AiRagService } from '../../../core/services/ai-rag.service';
import { ToastService } from '../../../core/services/toast.service';
import { environment } from '../../../../environments/environment';

declare const google: any;
declare const gapi: any;

/**
 * Đóng gói tích hợp Google Drive OAuth + Google Picker + lưu liên kết Drive
 * để tách riêng khỏi `CourseDocumentsComponent`.
 */
@Injectable({
  providedIn: 'root',
})
export class GoogleDrivePickerService {
  private readonly http = inject(HttpClient);
  private readonly ngZone = inject(NgZone);
  private readonly aiRagService = inject(AiRagService);
  private readonly toast = inject(ToastService);

  accessToken: string | null = null;
  isSyncingFromDrive = false;

  connect(): void {
    const client = google.accounts.oauth2.initTokenClient({
      client_id: environment.googleDriveClientId,
      scope: 'https://www.googleapis.com/auth/drive.readonly',
      callback: (tokenResponse: any) => {
        this.ngZone.run(() => {
          if (tokenResponse.access_token) {
            this.accessToken = tokenResponse.access_token;
            this.toast.success('Đã kết nối Google Drive!');
          }
        });
      },
    });
    client.requestAccessToken();
  }

  openPicker(courseCode: string, onSynced: () => void): void {
    if (!this.accessToken) {
      this.toast.warning('Vui lòng Kết nối Google Drive trước!');
      return;
    }

    const showPicker = () => {
      const picker = new google.picker.PickerBuilder()
        .addView(
          new google.picker.DocsView(google.picker.ViewId.DOCS)
            .setIncludeFolders(true)
            .setSelectFolderEnabled(false),
        )
        .enableFeature(google.picker.Feature.NAV_HIDDEN)
        .setOAuthToken(this.accessToken)
        .setDeveloperKey('AIzaSyAnsAtaHbLt0ngkHXzh3BdZdNEYJ5OGhoA')
        .setCallback((data: any) => {
          if (data.action === google.picker.Action.PICKED) {
            const file = data.docs[0];
            this.ngZone.run(() => this.syncPickedFile(courseCode, file.id, file.name, onSynced));
          }
        })
        .build();
      picker.setVisible(true);
    };

    if (typeof google !== 'undefined' && google.picker) {
      showPicker();
      return;
    }

    this.toast.info('Đang tải thư viện Google Picker...');

    if (typeof gapi !== 'undefined') {
      gapi.load('picker', {
        callback: () => {
          this.ngZone.run(() => showPicker());
        },
        onerror: () => {
          this.ngZone.run(() => this.toast.error('Không thể tải thư viện Google Picker.'));
        },
      });
    } else {
      this.toast.error(
        'Lỗi: Chưa nhúng thư viện Google (gapi). Vui lòng kiểm tra lại file index.html.',
      );
    }
  }

  hasDriveLink(fileName: string): boolean {
    try {
      const savedLinks = JSON.parse(localStorage.getItem('drive_links') || '{}');
      return Boolean(savedLinks[fileName]);
    } catch {
      return false;
    }
  }

  getDriveLink(fileName: string): string {
    try {
      const savedLinks = JSON.parse(localStorage.getItem('drive_links') || '{}');
      return (
        savedLinks[fileName] ||
        `https://drive.google.com/drive/search?q=${encodeURIComponent(fileName)}`
      );
    } catch {
      return `https://drive.google.com/drive/search?q=${encodeURIComponent(fileName)}`;
    }
  }

  private syncPickedFile(
    courseCode: string,
    fileId: string,
    fileName: string,
    onSynced: () => void,
  ): void {
    this.isSyncingFromDrive = true;
    this.toast.info('Đang tải file từ Drive và nạp vào AI...');

    const driveUrl = `https://drive.google.com/file/d/${fileId}/view`;
    try {
      const savedLinks = JSON.parse(localStorage.getItem('drive_links') || '{}');
      savedLinks[fileName] = driveUrl;
      localStorage.setItem('drive_links', JSON.stringify(savedLinks));
    } catch {
      // Bỏ qua nếu localStorage bị khóa
    }

    fetch(`https://www.googleapis.com/drive/v3/files/${fileId}?alt=media`, {
      headers: { Authorization: `Bearer ${this.accessToken}` },
    })
      .then(async (response) => {
        if (!response.ok) throw new Error('Lỗi tải file: ' + response.status);
        return await response.blob();
      })
      .then((blob) => {
        const formData = new FormData();
        formData.append('file', blob, fileName);
        formData.append('courseId', courseCode);

        this.http.post('http://localhost:8080/api/drive/upload', formData).subscribe({
          next: () => {
            this.toast.success('Đã nạp tài liệu từ Drive vào RAG thành công!');
            this.isSyncingFromDrive = false;
            onSynced();
          },
          error: () => {
            const fallbackFile = new File([blob], fileName, { type: blob.type });
            this.aiRagService.uploadCourseDocument(courseCode, fallbackFile, false).subscribe({
              next: (res) => {
                this.toast.success(
                  `Đã tải từ Drive và nạp thẳng vào AI Service (${res.addedOrUpdatedChunks} đoạn)!`,
                );
                this.isSyncingFromDrive = false;
                onSynced();
              },
              error: () => {
                this.toast.error('Lỗi khi nạp tài liệu vào AI Service.');
                this.isSyncingFromDrive = false;
              },
            });
          },
        });
      })
      .catch((err) => {
        this.toast.error(err.message || 'Không thể tải file.');
        this.isSyncingFromDrive = false;
      });
  }
}
