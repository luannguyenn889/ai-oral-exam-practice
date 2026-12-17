import { Component } from '@angular/core';
import { RouterModule } from '@angular/router';
import { AiChatWidgetComponent } from '../ai-chat-widget/ai-chat-widget.component';
import { FooterComponent } from '../footer/footer.component';
import { HeaderComponent } from '../header/header.component';
import { SidebarComponent, SidebarItem } from '../sidebar/sidebar.component';

@Component({
  selector: 'app-instructor-layout',
  standalone: true,
  imports: [RouterModule, HeaderComponent, SidebarComponent, FooterComponent, AiChatWidgetComponent],
  templateUrl: './instructor-layout.component.html',
  styleUrl: './instructor-layout.component.css',
})
export class InstructorLayoutComponent {
  readonly role = 'instructor' as const;
  readonly navItems: SidebarItem[] = [
    { group: 'Chuẩn bị', label: 'Học phần', path: '/instructor/courses', icon: 'class' },
    { group: 'Chuẩn bị', label: 'Quản lý kho tài liệu', path: '/instructor/documents', icon: 'menu_book' },
    { group: 'Biên soạn', label: 'Danh sách câu hỏi', path: '/instructor/questions', icon: 'quiz' },
    { group: 'Biên soạn', label: 'Tạo câu hỏi', path: '/instructor/questions/new', icon: 'add_circle' },
    { group: 'Đánh giá', label: 'Kết quả sinh viên', path: '/instructor/student-history', icon: 'assignment_turned_in' },
    { group: 'Đánh giá', label: 'Đối chiếu AI – GV (MAE)', path: '/instructor/cross-grading', icon: 'fact_check' },
    { group: 'Đánh giá', label: 'Thống kê lỗ hổng', path: '/instructor/analytics', icon: 'analytics' },
  ];
  readonly footerText = '© 2026 Cổng thông tin Giảng viên — Hệ Thống Ôn Luyện Vấn Đáp AI.';
}
