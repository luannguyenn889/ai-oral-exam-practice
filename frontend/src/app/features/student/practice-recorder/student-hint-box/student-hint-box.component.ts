import { Component, inject, Input } from '@angular/core';
import { CommonModule } from '@angular/common';
import { AiRagService } from '../../../../core/services/ai-rag.service';
import { ToastService } from '../../../../core/services/toast.service';
import { Question, StudentHintLevel, StudentHintResponse } from '../../../../shared/models';

@Component({
  selector: 'app-student-hint-box',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './student-hint-box.component.html',
  styleUrl: './student-hint-box.component.css',
})
export class StudentHintBoxComponent {
  private aiRagService = inject(AiRagService);
  private toast = inject(ToastService);

  @Input({ required: true }) question!: Question;
  @Input() courseCode = '';
  @Input() disabled = false;

  isExpanded = false;
  loading = false;
  activeLevel: StudentHintLevel = 'keywords';
  private cache: Partial<Record<StudentHintLevel, StudentHintResponse>> = {};

  get currentHint(): StudentHintResponse | null {
    return this.cache[this.activeLevel] || null;
  }

  toggleExpand(): void {
    this.isExpanded = !this.isExpanded;
    if (this.isExpanded && !this.currentHint && !this.loading) {
      this.requestHint(this.activeLevel);
    }
  }

  selectLevel(level: StudentHintLevel): void {
    if (this.loading) return;
    this.activeLevel = level;
    this.isExpanded = true;
    if (!this.cache[level]) {
      this.requestHint(level);
    }
  }

  private requestHint(level: StudentHintLevel): void {
    if (!this.question?.content?.trim()) return;
    this.loading = true;
    this.aiRagService
      .getStudentHint({
        courseId: this.courseCode || this.question.courseId || 'IT2030',
        question: this.question.content,
        topic: this.question.topic || undefined,
        referenceAnswer: this.question.sampleAnswer || undefined,
        rubric: (this.question.rubric?.criteria || []).map((c) => ({
          name: c.name,
          description: c.description,
        })),
        hintLevel: level,
      })
      .subscribe({
        next: (res) => {
          this.loading = false;
          this.cache[level] = res;
          if (level === 'outline' && res.keywords.length > 0 && !this.cache['keywords']) {
            this.cache['keywords'] = { ...res, hintLevel: 'keywords', outlineSteps: [] };
          }
        },
        error: () => {
          this.loading = false;
          this.toast.error('Không thể tải gợi ý từ AI Service. Hãy kiểm tra AI Service đang chạy.');
        },
      });
  }
}
