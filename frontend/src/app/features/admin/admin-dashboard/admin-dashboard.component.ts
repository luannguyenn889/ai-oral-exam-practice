import { Component, inject, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { AiLlmModelOption, AiRagService } from '../../../core/services/ai-rag.service';
import { ToastService } from '../../../core/services/toast.service';
import { AiHealthStatus, RagStatus } from '../../../shared/models';
import { SkeletonComponent } from '../../../shared/components/skeleton/skeleton.component';

@Component({
  selector: 'app-admin-dashboard',
  standalone: true,
  imports: [CommonModule, FormsModule, SkeletonComponent],
  templateUrl: './admin-dashboard.component.html',
  styleUrl: './admin-dashboard.component.css',
})
export class AdminDashboardComponent implements OnInit {
  private aiRagService = inject(AiRagService);
  private toastService = inject(ToastService);

  loading = true;
  health: AiHealthStatus | null = null;
  ragStatus: RagStatus | null = null;
  offlineError: string | null = null;

  availableLlmModels: AiLlmModelOption[] = [
    { id: 'gemini-3.8-flash', label: 'Gemini 3.8 Flash (Thế hệ mới · Nhanh, chất lượng cao)' },
    { id: 'gemini-3.6-flash', label: 'Gemini 3.6 Flash (Thế hệ mới · Cân bằng tốc độ & chất lượng)' },
    { id: 'gemini-3.5-flash-lite', label: 'Gemini 3.5 Flash-Lite (Khuyên dùng · Quota cao, nhanh)' },
    { id: 'gemini-3.5-flash', label: 'Gemini 3.5 Flash (Cân bằng chất lượng & tốc độ)' },
    { id: 'gemini-2.5-flash', label: 'Gemini 2.5 Flash (Free Tier 20 req/ngày)' },
    { id: 'gemini-2.5-pro', label: 'Gemini 2.5 Pro (Suy luận chuyên sâu)' },
    { id: 'gemini-flash-lite-latest', label: 'Gemini Flash-Lite Latest' },
    { id: 'gemma3:4b', label: 'Ollama Local (gemma3:4b)' },
    { id: 'mock', label: 'Mock (Chế độ giả lập không gọi LLM)' },
  ];
  selectedLlmModel = '';
  customLlmModel = '';
  savingLlmConfig = false;

  ngOnInit(): void {
    this.checkSystemStatus();
  }

  get effectiveSelectedLlmModel(): string {
    return this.selectedLlmModel === '__custom__'
      ? this.customLlmModel.trim()
      : this.selectedLlmModel.trim();
  }

  private syncSelectedLlmModel(modelName: string): void {
    const matched = this.availableLlmModels.some((m) => m.id === modelName);
    if (matched) {
      this.selectedLlmModel = modelName;
      this.customLlmModel = '';
    } else {
      this.selectedLlmModel = '__custom__';
      this.customLlmModel = modelName;
    }
  }

  checkSystemStatus(): void {
    this.loading = true;
    this.offlineError = null;
    this.aiRagService.getHealth().subscribe({
      next: (h) => {
        this.health = h;
        this.syncSelectedLlmModel(h.defaultLlmModel);
        this.aiRagService.getAiConfig().subscribe({
          next: (cfg) => {
            if (cfg.availableLlmModels.length > 0) {
              this.availableLlmModels = cfg.availableLlmModels;
            }
            this.syncSelectedLlmModel(cfg.defaultLlmModel);
          },
        });
        this.aiRagService.getRagStatus('IT2030').subscribe({
          next: (r) => {
            this.ragStatus = r;
            this.loading = false;
          },
          error: () => {
            this.loading = false;
          },
        });
      },
      error: () => {
        this.health = null;
        this.offlineError =
          'Dịch vụ AI (FastAPI Port 8000) hiện đang Offline. Hãy chạy start-ai-service.bat để bật dịch vụ.';
        this.loading = false;
      },
    });
  }

  saveLlmModelConfig(): void {
    const targetModel = this.effectiveSelectedLlmModel;
    if (!targetModel || this.savingLlmConfig) {
      return;
    }
    this.savingLlmConfig = true;
    this.aiRagService.updateAiConfig(targetModel).subscribe({
      next: (res) => {
        this.savingLlmConfig = false;
        if (res.availableLlmModels.length > 0) {
          this.availableLlmModels = res.availableLlmModels;
        }
        if (this.health) {
          this.health = { ...this.health, defaultLlmModel: res.defaultLlmModel };
        }
        this.syncSelectedLlmModel(res.defaultLlmModel);
        this.toastService.success(
          `Đã cập nhật mô hình LLM mặc định sang "${res.defaultLlmModel}" (áp dụng ngay và đã lưu vào .env).`,
        );
      },
      error: () => {
        this.savingLlmConfig = false;
        this.toastService.error('Không thể cập nhật cấu hình mô hình LLM. Vui lòng thử lại.');
      },
    });
  }
}

