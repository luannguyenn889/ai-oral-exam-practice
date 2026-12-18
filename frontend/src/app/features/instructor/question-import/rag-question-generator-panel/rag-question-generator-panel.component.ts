import { Component, EventEmitter, inject, Input, OnChanges, Output, SimpleChanges } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterModule } from '@angular/router';
import { AiRagService } from '../../../../core/services/ai-rag.service';
import { ToastService } from '../../../../core/services/toast.service';
import { AnswerStyleOption, QuestionExtractResult, RagStatus } from '../../../../shared/models';

@Component({
  selector: 'app-rag-question-generator-panel',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterModule],
  templateUrl: './rag-question-generator-panel.component.html',
  styleUrl: './rag-question-generator-panel.component.css',
})
export class RagQuestionGeneratorPanelComponent implements OnChanges {
  private aiRagService = inject(AiRagService);
  private toastService = inject(ToastService);

  @Input() courseId = '';
  @Input() courseCode = '';
  @Output() generated = new EventEmitter<QuestionExtractResult>();
  @Output() generatingChange = new EventEmitter<boolean>();

  ragStatus: RagStatus | null = null;
  loadingRagStatus = false;
  selectedRagFiles = new Set<string>();
  ragTopic = '';
  ragNumQuestions = 5;
  ragDifficulty: 'mixed' | 'easy' | 'medium' | 'hard' = 'mixed';
  ragAnswerStyle: AnswerStyleOption = 'presentation';
  ragIncludeRubric = true;
  isGenerating = false;

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['courseCode'] && this.courseCode) {
      this.selectedRagFiles.clear();
      this.loadCourseRagStatus();
    }
  }

  loadCourseRagStatus(): void {
    if (!this.courseCode) return;
    this.loadingRagStatus = true;
    this.aiRagService.getRagStatus(this.courseCode).subscribe({
      next: (status) => {
        this.ragStatus = status;
        this.loadingRagStatus = false;
      },
      error: () => {
        this.ragStatus = null;
        this.loadingRagStatus = false;
      },
    });
  }

  toggleRagSourceFile(fileName: string): void {
    if (this.selectedRagFiles.has(fileName)) {
      this.selectedRagFiles.delete(fileName);
    } else {
      this.selectedRagFiles.add(fileName);
    }
  }

  generate(): void {
    if (!this.courseId) {
      this.toastService.warning('Vui lòng chọn học phần trước khi sinh câu hỏi.');
      return;
    }
    if (!this.ragStatus || this.ragStatus.totalChunks === 0) {
      this.toastService.warning(
        `Học phần ${this.courseCode} chưa có tài liệu giáo trình nào được lập chỉ mục RAG. Hãy tải tài liệu lên trước.`,
      );
      return;
    }

    const num = Math.min(12, Math.max(1, Number(this.ragNumQuestions) || 5));
    this.ragNumQuestions = num;
    this.isGenerating = true;
    this.generatingChange.emit(true);

    this.aiRagService
      .generateQuestionsFromRag({
        courseId: this.courseCode,
        topic: this.ragTopic.trim() || undefined,
        sourceFiles:
          this.selectedRagFiles.size > 0 ? Array.from(this.selectedRagFiles) : undefined,
        numQuestions: num,
        difficulty: this.ragDifficulty,
        answerStyle: this.ragAnswerStyle,
        includeRubric: this.ragIncludeRubric,
      })
      .subscribe({
        next: (result) => {
          this.isGenerating = false;
          this.generatingChange.emit(false);
          if (result.questions.length < num) {
            this.toastService.info(`Tạo được ${result.questions.length}/${num} câu từ tài liệu phù hợp.`);
          }
          this.generated.emit(result);
        },
        error: (err) => {
          this.isGenerating = false;
          this.generatingChange.emit(false);
          const msg =
            err?.error?.detail ||
            'Không thể sinh bộ câu hỏi từ giáo trình RAG. Hãy kiểm tra AI Service và kho tài liệu môn học.';
          this.toastService.error(msg);
        },
      });
  }
}
