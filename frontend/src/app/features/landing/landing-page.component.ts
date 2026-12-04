import { ChangeDetectionStrategy, Component, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

export interface NavLink {
  readonly label: string;
  readonly href: string;
}

export interface TrustItem {
  readonly id: string;
  readonly text: string;
}

export interface WorkflowStep {
  readonly step: string;
  readonly title: string;
  readonly description: string;
}

@Component({
  selector: 'app-landing-page',
  standalone: true,
  imports: [RouterLink],
  templateUrl: './landing-page.component.html',
  styleUrl: './landing-page.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class LandingPageComponent {
  readonly isMobileMenuOpen = signal(false);

  readonly navLinks: readonly NavLink[] = [
    { label: 'Quy trình ôn luyện', href: '#workflow' },
    { label: 'Sinh viên', href: '#roles' },
    { label: 'Giảng viên', href: '#roles' },
  ];

  readonly trustItems: readonly TrustItem[] = [
    { id: 'roles', text: 'Dành cho Sinh viên & Giảng viên Khoa CNTT' },
    { id: 'transcript', text: 'Rà soát Transcript trước khi AI chấm Rubric' },
  ];

  readonly workflowSteps: readonly WorkflowStep[] = [
    {
      step: '01',
      title: 'Chọn học phần & câu hỏi',
      description: 'Lựa chọn môn học và câu hỏi vấn đáp theo ngân hàng đề của giảng viên.',
    },
    {
      step: '02',
      title: 'Ghi âm câu trả lời',
      description: 'Trả lời trực tiếp bằng micro, nghe lại bản ghi hoặc thu lại trước khi gửi.',
    },
    {
      step: '03',
      title: 'Rà soát Transcript',
      description: 'Hệ thống chuyển giọng nói thành văn bản để bạn kiểm tra và chỉnh sửa lại.',
    },
    {
      step: '04',
      title: 'Chấm điểm theo Rubric',
      description: 'AI chấm điểm từng tiêu chí, chỉ ra ý còn thiếu và gợi ý cách trả lời tốt hơn.',
    },
  ];

  toggleMobileMenu(): void {
    this.isMobileMenuOpen.update((open) => !open);
  }

  closeMobileMenu(): void {
    this.isMobileMenuOpen.set(false);
  }
}
