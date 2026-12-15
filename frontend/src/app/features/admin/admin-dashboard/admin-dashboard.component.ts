import { Component, inject, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import {
  AiLlmModelOption,
  AiRagService,
  SttModelOption,
  SttProviderOption,
  SttProviderOptionId,
  SttRuntimeInfo,
} from '../../../core/services/ai-rag.service';
import { ToastService } from '../../../core/services/toast.service';
import { AiHealthStatus, RagStatus } from '../../../shared/models';
import { SkeletonComponent } from '../../../shared/components/skeleton/skeleton.component';

const FALLBACK_STT_PROVIDERS: SttProviderOption[] = [
  {
    id: 'groq',
    label: 'Groq Cloud API (Siêu nhanh · Cloud)',
    mode: 'cloud',
    description: 'Chạy trên hạ tầng Cloud Groq (LPU), tốc độ gần như tức thì, cần GROQ_API_KEY.',
    recommendedModel: 'whisper-large-v3',
    recommendationReason:
      'whisper-large-v3 đạt độ chính xác cao nhất cho tiếng Việt & thuật ngữ CNTT trên Groq Cloud.',
    models: [
      {
        id: 'whisper-large-v3',
        label: 'whisper-large-v3 (Khuyên dùng · Chính xác cao nhất cho tiếng Việt & CNTT)',
        recommended: true,
        resourceNote: 'Cloud API · Không tốn RAM/GPU máy',
      },
      {
        id: 'whisper-large-v3-turbo',
        label: 'whisper-large-v3-turbo (Nhanh hơn · Tiết kiệm quota)',
        recommended: false,
        resourceNote: 'Cloud API · Tốc độ cao',
      },
    ],
  },
  {
    id: 'faster-whisper',
    label: 'Faster-Whisper (Chạy cục bộ · Miễn phí · Dùng tài nguyên máy)',
    mode: 'local',
    description:
      'Thư viện mã nguồn mở SYSTRAN/faster-whisper (CTranslate2): chạy hoàn toàn cục bộ, miễn phí, không giới hạn quota, nhanh hơn OpenAI Whisper ~4 lần.',
    recommendedModel: 'small',
    recommendationReason:
      'Máy chạy CPU: khuyên dùng small (int8); nếu có GPU CUDA: khuyên dùng large-v3-turbo (float16).',
    models: [
      {
        id: 'tiny',
        label: 'tiny (~75MB · Rất nhanh trên CPU)',
        recommended: false,
        resourceNote: 'RAM ~1GB · Máy yếu / test nhanh',
      },
      {
        id: 'base',
        label: 'base (~145MB · Nhanh trên CPU)',
        recommended: false,
        resourceNote: 'RAM ~1.2GB · CPU phổ thông',
      },
      {
        id: 'small',
        label: 'small (~480MB · Khuyên dùng cho CPU · Cân bằng tốc độ & tiếng Việt)',
        recommended: true,
        resourceNote: 'RAM ~2GB · Tối ưu nhất trên CPU (int8)',
      },
      {
        id: 'medium',
        label: 'medium (~1.5GB · Chính xác cao tiếng Việt)',
        recommended: false,
        resourceNote: 'RAM/VRAM ~4-5GB · Nên có GPU ≥ 4GB VRAM',
      },
      {
        id: 'large-v3-turbo',
        label: 'large-v3-turbo (~1.6GB · Khuyên dùng cho GPU)',
        recommended: false,
        resourceNote: 'VRAM ~4-6GB · Tối ưu trên GPU CUDA (float16)',
      },
      {
        id: 'large-v3',
        label: 'large-v3 (~3.1GB · Độ chính xác tối đa)',
        recommended: false,
        resourceNote: 'VRAM ~6-8GB · Cần GPU mạnh',
      },
    ],
  },
  {
    id: 'gemini',
    label: 'Google Gemini Audio (Cloud · Hiểu ngữ cảnh tốt)',
    mode: 'cloud',
    description: 'Gửi trực tiếp âm thanh tới Gemini API, cần GEMINI_API_KEY.',
    recommendedModel: 'gemini-2.5-flash',
    recommendationReason: 'gemini-2.5-flash hỗ trợ audio ổn định và hiểu tốt thuật ngữ CNTT.',
    models: [
      {
        id: 'gemini-2.5-flash',
        label: 'gemini-2.5-flash (Khuyên dùng · Hỗ trợ audio tốt)',
        recommended: true,
        resourceNote: 'Cloud API · Dùng GEMINI_API_KEY',
      },
      {
        id: 'gemini-3.5-flash-lite',
        label: 'gemini-3.5-flash-lite (Nhanh · Quota cao)',
        recommended: false,
        resourceNote: 'Cloud API',
      },
    ],
  },
  {
    id: 'phowhisper',
    label: 'VinAI PhoWhisper (Chạy cục bộ · Chuyên tiếng Việt)',
    mode: 'local',
    description: 'Mô hình Whisper tinh chỉnh riêng cho tiếng Việt của VinAI, dùng tài nguyên máy.',
    recommendedModel: 'vinai/PhoWhisper-small',
    recommendationReason: 'PhoWhisper-small nhẹ và ổn định trên CPU cho tiếng Việt phổ thông.',
    models: [
      {
        id: 'vinai/PhoWhisper-small',
        label: 'vinai/PhoWhisper-small (Khuyên dùng cho CPU)',
        recommended: true,
        resourceNote: 'RAM ~3GB',
      },
      {
        id: 'vinai/PhoWhisper-medium',
        label: 'vinai/PhoWhisper-medium (Chính xác cao · Nên có GPU)',
        recommended: false,
        resourceNote: 'VRAM ~5GB',
      },
    ],
  },
  {
    id: 'whisper',
    label: 'OpenAI Whisper gốc (Chạy cục bộ · PyTorch)',
    mode: 'local',
    description: 'Thư viện openai-whisper gốc. Nên ưu tiên Faster-Whisper để nhanh hơn ~4 lần.',
    recommendedModel: 'small',
    recommendationReason: 'small cân bằng tốt trên CPU.',
    models: [
      {
        id: 'small',
        label: 'small (Khuyên dùng cho CPU)',
        recommended: true,
        resourceNote: 'RAM ~2.5GB',
      },
      {
        id: 'medium',
        label: 'medium (Chính xác cao · Cần GPU)',
        recommended: false,
        resourceNote: 'VRAM ~5GB',
      },
    ],
  },
  {
    id: 'mock',
    label: 'Mock STT (Giả lập · Không cần Mic/API)',
    mode: 'mock',
    description: 'Trả về transcript mẫu để kiểm thử luồng chấm điểm không tốn tài nguyên.',
    recommendedModel: 'mock-stt',
    recommendationReason: 'Dùng khi cần test nhanh luồng mà không gọi STT thật.',
    models: [
      {
        id: 'mock-stt',
        label: 'mock-stt (Transcript giả lập)',
        recommended: true,
        resourceNote: 'Không tốn tài nguyên',
      },
    ],
  },
];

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

  availableSttProviders: SttProviderOption[] = FALLBACK_STT_PROVIDERS;
  sttRuntime: SttRuntimeInfo = {
    device: 'cpu',
    fasterWhisperInstalled: false,
    whisperInstalled: false,
    recommendedComputeType: 'int8',
  };
  activeSttProvider: SttProviderOptionId = 'groq';
  activeSttModel = 'whisper-large-v3';
  selectedSttProvider: SttProviderOptionId = 'groq';
  selectedSttModel = 'whisper-large-v3';
  customSttModel = '';
  savingSttConfig = false;

  ngOnInit(): void {
    this.checkSystemStatus();
  }

  get effectiveSelectedLlmModel(): string {
    return this.selectedLlmModel === '__custom__'
      ? this.customLlmModel.trim()
      : this.selectedLlmModel.trim();
  }

  get selectedSttProviderOption(): SttProviderOption | undefined {
    return this.availableSttProviders.find((p) => p.id === this.selectedSttProvider);
  }

  get currentSttModels(): SttModelOption[] {
    return this.selectedSttProviderOption?.models || [];
  }

  get effectiveSelectedSttModel(): string {
    return this.selectedSttModel === '__custom__'
      ? this.customSttModel.trim()
      : this.selectedSttModel.trim();
  }

  get selectedSttModelInfo(): SttModelOption | undefined {
    return this.currentSttModels.find((m) => m.id === this.effectiveSelectedSttModel);
  }

  get isSttConfigDirty(): boolean {
    return (
      this.selectedSttProvider !== this.activeSttProvider ||
      this.effectiveSelectedSttModel !== this.activeSttModel
    );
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

  private syncSelectedSttConfig(provider: SttProviderOptionId, modelName: string): void {
    this.activeSttProvider = provider;
    this.selectedSttProvider = provider;
    const providerOpt = this.availableSttProviders.find((p) => p.id === provider);
    const resolvedModel = (modelName || providerOpt?.recommendedModel || '').trim();
    this.activeSttModel = resolvedModel;
    this.syncSelectedSttModelForCurrentProvider(resolvedModel);
  }

  private syncSelectedSttModelForCurrentProvider(modelName: string): void {
    const models = this.currentSttModels;
    const matched = models.some((m) => m.id === modelName);
    if (matched) {
      this.selectedSttModel = modelName;
      this.customSttModel = '';
    } else if (modelName) {
      this.selectedSttModel = '__custom__';
      this.customSttModel = modelName;
    } else if (models.length > 0) {
      this.selectedSttModel = this.selectedSttProviderOption?.recommendedModel || models[0].id;
      this.customSttModel = '';
    }
  }

  onSttProviderChanged(): void {
    const opt = this.selectedSttProviderOption;
    if (!opt) {
      return;
    }
    if (this.selectedSttProvider === this.activeSttProvider && this.activeSttModel) {
      this.syncSelectedSttModelForCurrentProvider(this.activeSttModel);
    } else {
      this.syncSelectedSttModelForCurrentProvider(opt.recommendedModel);
    }
  }

  applyRecommendedSttModel(): void {
    const recommended = this.selectedSttProviderOption?.recommendedModel;
    if (recommended) {
      this.syncSelectedSttModelForCurrentProvider(recommended);
    }
  }

  checkSystemStatus(): void {
    this.loading = true;
    this.offlineError = null;
    this.aiRagService.getHealth().subscribe({
      next: (h) => {
        this.health = h;
        this.syncSelectedLlmModel(h.defaultLlmModel);
        this.syncSelectedSttConfig(
          (h.defaultSttProvider || 'groq') as SttProviderOptionId,
          h.defaultSttModel || '',
        );
        this.aiRagService.getAiConfig().subscribe({
          next: (cfg) => {
            if (cfg.availableLlmModels.length > 0) {
              this.availableLlmModels = cfg.availableLlmModels;
            }
            if (cfg.availableSttProviders.length > 0) {
              this.availableSttProviders = cfg.availableSttProviders;
            }
            this.sttRuntime = cfg.sttRuntime;
            this.syncSelectedLlmModel(cfg.defaultLlmModel);
            this.syncSelectedSttConfig(cfg.defaultSttProvider, cfg.defaultSttModel);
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

  saveSttConfig(): void {
    const targetProvider = this.selectedSttProvider;
    const targetModel = this.effectiveSelectedSttModel;
    if (!targetProvider || !targetModel || this.savingSttConfig) {
      return;
    }
    this.savingSttConfig = true;
    this.aiRagService
      .updateAiConfig({
        defaultSttProvider: targetProvider,
        defaultSttModel: targetModel,
      })
      .subscribe({
        next: (res) => {
          this.savingSttConfig = false;
          if (res.availableSttProviders.length > 0) {
            this.availableSttProviders = res.availableSttProviders;
          }
          this.sttRuntime = res.sttRuntime;
          this.syncSelectedSttConfig(res.defaultSttProvider, res.defaultSttModel);
          if (this.health) {
            this.health = {
              ...this.health,
              defaultSttProvider: res.defaultSttProvider,
              defaultSttModel: res.defaultSttModel,
              sttDevice: res.sttRuntime.device,
              fasterWhisperInstalled: res.sttRuntime.fasterWhisperInstalled,
            };
          }
          this.toastService.success(
            `Đã cập nhật STT mặc định sang "${res.defaultSttProvider}" (${res.defaultSttModel}) và lưu vào .env.`,
          );
        },
        error: () => {
          this.savingSttConfig = false;
          this.toastService.error('Không thể cập nhật cấu hình STT. Vui lòng thử lại.');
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

