import { Component } from '@angular/core';
import { RouterModule } from '@angular/router';
import { AiChatWidgetComponent } from '../ai-chat-widget/ai-chat-widget.component';
import { FooterComponent } from '../footer/footer.component';
import { HeaderComponent } from '../header/header.component';
import { SidebarAction, SidebarComponent, SidebarItem } from '../sidebar/sidebar.component';

const SIDEBAR_COLLAPSED_KEY = 'oral-exam.instructor-sidebar-collapsed';

@Component({
  selector: 'app-instructor-layout',
  standalone: true,
  imports: [RouterModule, HeaderComponent, SidebarComponent, FooterComponent, AiChatWidgetComponent],
  templateUrl: './instructor-layout.component.html',
  styleUrl: './instructor-layout.component.css',
})
export class InstructorLayoutComponent {
  readonly role = 'instructor' as const;
  readonly primaryAction: SidebarAction = {
    label: 'Tạo câu hỏi',
    path: '/instructor/questions/new',
    icon: 'add',
    title: 'Tạo câu hỏi vấn đáp mới',
  };
  readonly navItems: SidebarItem[] = [
    { group: 'Giảng dạy', label: 'Học phần', path: '/instructor/courses', icon: 'class' },
    {
      group: 'Giảng dạy',
      label: 'Kho tài liệu',
      path: '/instructor/documents',
      icon: 'menu_book',
      title: 'Quản lý kho tài liệu RAG',
    },
    {
      group: 'Giảng dạy',
      label: 'Ngân hàng câu hỏi',
      path: '/instructor/questions',
      icon: 'quiz',
      title: 'Danh sách & ngân hàng câu hỏi',
    },
    {
      group: 'Đánh giá',
      label: 'Kết quả sinh viên',
      path: '/instructor/student-history',
      icon: 'assignment_turned_in',
    },
    {
      group: 'Đánh giá',
      label: 'Đối chiếu AI – GV',
      path: '/instructor/cross-grading',
      icon: 'fact_check',
      title: 'Đối chiếu chấm điểm AI – Giảng viên (MAE)',
    },
    {
      group: 'Đánh giá',
      label: 'Phân tích lỗ hổng',
      path: '/instructor/analytics',
      icon: 'analytics',
      title: 'Thống kê lỗ hổng kiến thức',
    },
  ];
  readonly footerText = '© 2026 Cổng thông tin Giảng viên — Hệ Thống Ôn Luyện Vấn Đáp AI.';

  sidebarCollapsed = this.readCollapsedState();

  onSidebarCollapsedChange(collapsed: boolean): void {
    this.sidebarCollapsed = collapsed;
    try {
      localStorage.setItem(SIDEBAR_COLLAPSED_KEY, String(collapsed));
    } catch {
      // ignore storage errors
    }
  }

  private readCollapsedState(): boolean {
    try {
      return localStorage.getItem(SIDEBAR_COLLAPSED_KEY) === 'true';
    } catch {
      return false;
    }
  }
}
