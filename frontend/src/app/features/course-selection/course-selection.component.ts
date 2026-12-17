import { Component, ElementRef, HostListener, inject, OnInit, ViewChild } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router, RouterModule } from '@angular/router';
import { PracticeApi } from '../../data-access/api/practice.api';
import { Course } from '../../shared/models';
import { SkeletonComponent } from '../../shared/components/skeleton/skeleton.component';
import { EmptyStateComponent } from '../../shared/components/empty-state/empty-state.component';
import { ErrorStateComponent } from '../../shared/components/error-state/error-state.component';
import { ToastService } from '../../core/services/toast.service';
import { AuthService } from '../../core/auth/auth.service';

@Component({
  selector: 'app-course-selection',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    RouterModule,
    SkeletonComponent,
    EmptyStateComponent,
    ErrorStateComponent,
  ],
  templateUrl: './course-selection.component.html',
  styleUrl: './course-selection.component.css',
})
export class CourseSelectionComponent implements OnInit {
  private practiceApi = inject(PracticeApi);
  private router = inject(Router);
  private toastService = inject(ToastService);
  private authService = inject(AuthService);

  @ViewChild('courseCodeInput') courseCodeInput?: ElementRef<HTMLInputElement>;
  @ViewChild('courseNameInput') courseNameInput?: ElementRef<HTMLInputElement>;
  @ViewChild('deleteCancelBtn') deleteCancelBtn?: ElementRef<HTMLButtonElement>;
  private lastFocusedElement: HTMLElement | null = null;

  loading = true;
  error: string | null = null;
  courses: Course[] = [];
  searchQuery = '';
  selectedSemester = 'all';
  sortBy: 'default' | 'name' | 'questions_desc' | 'needs_questions' = 'default';
  onlyMyCourses = false;

  // Quản lý Modal Thêm mới / Chỉnh sửa học phần (dành cho giảng viên)
  showCourseModal = false;
  editingCourse: Course | null = null;
  isSaving = false;
  formSubmitted = false;
  formCourseCode = '';
  formCourseName = '';
  formCourseDescription = '';
  formCourseSemester = 'Học kỳ 1 - 2026';
  formCourseDepartment = 'Khoa Công nghệ Thông tin';

  // Quản lý Modal Xác nhận xóa học phần
  deletingCourse: Course | null = null;
  isDeleting = false;

  @HostListener('document:keydown.escape')
  onEscapeKey(): void {
    if (this.deletingCourse) {
      this.closeDeleteModal();
    } else if (this.showCourseModal) {
      this.closeCourseModal();
    }
  }

  get isInstructorMode(): boolean {
    return this.router.url.startsWith('/instructor');
  }

  get previewFolderCode(): string {
    const cleaned = this.formCourseCode
      .trim()
      .toUpperCase()
      .replace(/[^A-Z0-9_-]/g, '');
    return cleaned || 'IT4010';
  }

  get currentUserId(): string | null {
    return this.authService.getCurrentUser()?.id ?? null;
  }

  get isAdmin(): boolean {
    return this.authService.getRole() === 'admin';
  }

  get myCoursesCount(): number {
    const uid = this.currentUserId;
    if (!uid) return 0;
    return this.courses.filter((c) => c.createdBy === uid).length;
  }

  canManageCourse(course: Course): boolean {
    if (!this.isInstructorMode) return false;
    if (this.isAdmin) return true;
    const uid = this.currentUserId;
    return !!uid && course.createdBy === uid;
  }

  setCourseScope(onlyMine: boolean): void {
    if (!this.isAdmin) {
      this.onlyMyCourses = true;
      return;
    }
    this.onlyMyCourses = onlyMine;
  }

  get searchPlaceholder(): string {
    if (this.isInstructorMode && (!this.isAdmin || this.onlyMyCourses)) {
      return 'Tìm theo mã học phần, tên môn học, chủ đề...';
    }
    return 'Tìm theo mã học phần, tên môn học, giảng viên...';
  }

  get scopedCourses(): Course[] {
    if (this.isInstructorMode && (!this.isAdmin || this.onlyMyCourses)) {
      const uid = this.currentUserId;
      return uid ? this.courses.filter((c) => c.createdBy === uid) : [];
    }
    return this.courses;
  }

  get totalQuestionCount(): number {
    return this.scopedCourses.reduce((sum, c) => sum + (c.questionCount || 0), 0);
  }

  get emptyQuestionCoursesCount(): number {
    return this.scopedCourses.filter((c) => !c.questionCount || c.questionCount === 0).length;
  }

  get availableSemesters(): string[] {
    const semesters = new Set<string>();
    for (const c of this.scopedCourses) {
      if (c.semester?.trim()) {
        semesters.add(c.semester.trim());
      }
    }
    return Array.from(semesters).sort();
  }

  get hasActiveFilters(): boolean {
    return !!this.searchQuery.trim() || this.selectedSemester !== 'all' || this.sortBy !== 'default';
  }

  get filteredCourses(): Course[] {
    let list = [...this.scopedCourses];

    if (this.selectedSemester !== 'all') {
      list = list.filter((c) => c.semester?.trim() === this.selectedSemester);
    }

    const q = this.searchQuery.trim().toLowerCase();
    if (q) {
      list = list.filter(
        (c) =>
          c.name.toLowerCase().includes(q) ||
          c.code.toLowerCase().includes(q) ||
          (c.instructorName && c.instructorName.toLowerCase().includes(q)) ||
          (c.topics && c.topics.some((t) => t.toLowerCase().includes(q))),
      );
    }

    if (this.sortBy === 'name') {
      list.sort((a, b) => a.name.localeCompare(b.name, 'vi'));
    } else if (this.sortBy === 'questions_desc') {
      list.sort((a, b) => (b.questionCount || 0) - (a.questionCount || 0));
    } else if (this.sortBy === 'needs_questions') {
      list.sort((a, b) => (a.questionCount || 0) - (b.questionCount || 0));
    }

    return list;
  }

  visibleTopics(course: Course): string[] {
    return (course.topics ?? []).slice(0, 3);
  }

  extraTopicsCount(course: Course): number {
    const total = course.topics?.length ?? 0;
    return total > 3 ? total - 3 : 0;
  }

  get codeError(): string | null {
    if (!this.formSubmitted) return null;
    if (!this.formCourseCode.trim()) return 'Vui lòng nhập mã học phần (VD: IT4010).';
    return null;
  }

  get nameError(): string | null {
    if (!this.formSubmitted) return null;
    if (!this.formCourseName.trim()) return 'Vui lòng nhập tên học phần / môn học.';
    return null;
  }

  get emptyStateDescription(): string {
    if (this.hasActiveFilters) {
      return this.searchQuery
        ? `Không có học phần nào khớp với từ khóa "${this.searchQuery}". Hãy thử điều chỉnh bộ lọc.`
        : 'Không có học phần nào khớp với bộ lọc hiện tại.';
    }
    if (this.isInstructorMode && !this.isAdmin) {
      return 'Bạn chưa tạo học phần nào. Hãy bấm "Thêm học phần mới" để bắt đầu.';
    }
    if (this.isInstructorMode && this.onlyMyCourses) {
      return 'Bạn chưa tạo học phần nào. Hãy bấm "Thêm học phần mới" hoặc chuyển sang xem "Tất cả".';
    }
    return 'Hiện tại hệ thống chưa cập nhật danh sách học phần nào.';
  }

  ngOnInit(): void {
    this.onlyMyCourses = this.isInstructorMode && !this.isAdmin;
    this.loadCourses();
  }

  loadCourses(): void {
    this.loading = true;
    this.error = null;
    this.practiceApi.getCourses().subscribe({
      next: (data) => {
        this.courses = data;
        this.loading = false;
      },
      error: () => {
        this.error =
          'Không thể kết nối đến máy chủ để tải danh sách học phần. Vui lòng kiểm tra lại đường truyền mạng.';
        this.loading = false;
      },
    });
  }

  onSearchInput(event: Event): void {
    const target = event.target as HTMLInputElement;
    this.searchQuery = target.value;
  }

  clearSearch(): void {
    this.searchQuery = '';
  }

  resetFilters(): void {
    this.searchQuery = '';
    this.selectedSemester = 'all';
    this.sortBy = 'default';
  }

  filterNeedsQuestions(): void {
    this.sortBy = 'needs_questions';
  }

  onModalKeydown(event: KeyboardEvent): void {
    if (event.key !== 'Tab') return;
    const dialog = event.currentTarget as HTMLElement | null;
    if (!dialog) return;
    const focusables = Array.from(
      dialog.querySelectorAll<HTMLElement>(
        'a[href], button:not(:disabled), input:not(:disabled), select:not(:disabled), textarea:not(:disabled), [tabindex]:not([tabindex="-1"])',
      ),
    );
    if (focusables.length === 0) return;
    const first = focusables[0];
    const last = focusables[focusables.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  }

  openCreateModal(): void {
    this.lastFocusedElement = document.activeElement as HTMLElement | null;
    this.editingCourse = null;
    this.formSubmitted = false;
    this.formCourseCode = '';
    this.formCourseName = '';
    this.formCourseDescription = '';
    this.formCourseSemester = 'Học kỳ 1 - 2026';
    this.formCourseDepartment = 'Khoa Công nghệ Thông tin';
    this.showCourseModal = true;
    setTimeout(() => this.courseCodeInput?.nativeElement.focus(), 0);
  }

  openEditModal(course: Course): void {
    if (!this.canManageCourse(course)) {
      this.toastService.warning('Bạn không có quyền chỉnh sửa học phần do giảng viên khác tạo.');
      return;
    }
    this.lastFocusedElement = document.activeElement as HTMLElement | null;
    this.editingCourse = course;
    this.formSubmitted = false;
    this.formCourseCode = course.code;
    this.formCourseName = course.name;
    this.formCourseDescription = course.description || '';
    this.formCourseSemester = course.semester || 'Học kỳ 1 - 2026';
    this.formCourseDepartment = course.department || 'Khoa Công nghệ Thông tin';
    this.showCourseModal = true;
    setTimeout(() => this.courseCodeInput?.nativeElement.focus(), 0);
  }

  closeCourseModal(): void {
    if (this.isSaving) return;
    this.showCourseModal = false;
    this.editingCourse = null;
    this.formSubmitted = false;
    this.restoreFocus();
  }

  submitCourseForm(): void {
    this.formSubmitted = true;
    const code = this.formCourseCode.trim();
    const name = this.formCourseName.trim();

    if (!code) {
      this.courseCodeInput?.nativeElement.focus();
      return;
    }
    if (!name) {
      this.courseNameInput?.nativeElement.focus();
      return;
    }

    this.isSaving = true;
    const wasEditing = !!this.editingCourse;
    const targetId = this.editingCourse?.id;
    const payload: Partial<Course> = {
      id: targetId,
      code: code.toUpperCase(),
      name,
      description: this.formCourseDescription.trim(),
      semester: this.formCourseSemester.trim(),
      department: this.formCourseDepartment.trim(),
    };

    this.practiceApi.saveCourse(payload).subscribe({
      next: (saved) => {
        this.isSaving = false;
        this.showCourseModal = false;
        this.editingCourse = null;
        if (wasEditing && targetId) {
          this.courses = this.courses.map((c) => (c.id === targetId ? saved : c));
          this.toastService.success(
            `Cập nhật học phần ${saved.code} thành công! Thư mục lưu trữ: ${saved.code}.`,
          );
        } else {
          this.courses = [saved, ...this.courses];
          this.toastService.success(
            `Thêm mới học phần ${saved.code} thành công! Đã tạo thư mục lưu trữ ${saved.code}.`,
          );
        }
      },
      error: (err) => {
        this.isSaving = false;
        const msg =
          err?.error?.message ||
          err?.message ||
          'Không thể lưu học phần. Vui lòng kiểm tra xem mã môn học có bị trùng không.';
        this.toastService.error(msg);
      },
    });
  }

  openDeleteModal(course: Course): void {
    if (!this.canManageCourse(course)) {
      this.toastService.warning('Bạn không có quyền xóa học phần do giảng viên khác tạo.');
      return;
    }
    this.lastFocusedElement = document.activeElement as HTMLElement | null;
    this.deletingCourse = course;
    setTimeout(() => this.deleteCancelBtn?.nativeElement.focus(), 0);
  }

  closeDeleteModal(): void {
    if (this.isDeleting) return;
    this.deletingCourse = null;
    this.restoreFocus();
  }

  private restoreFocus(): void {
    const target = this.lastFocusedElement;
    this.lastFocusedElement = null;
    if (target && typeof target.focus === 'function') {
      setTimeout(() => target.focus(), 0);
    }
  }

  confirmDeleteCourse(): void {
    if (!this.deletingCourse || this.isDeleting) return;
    const target = this.deletingCourse;
    this.isDeleting = true;

    this.practiceApi.deleteCourse(target.id).subscribe({
      next: () => {
        this.isDeleting = false;
        this.deletingCourse = null;
        this.courses = this.courses.filter((c) => c.id !== target.id);
        this.toastService.success(`Đã xóa học phần ${target.code} và kho tài liệu liên quan.`);
      },
      error: (err) => {
        this.isDeleting = false;
        const msg =
          err?.error?.message ||
          err?.message ||
          'Không thể xóa học phần. Vui lòng kiểm tra kết nối máy chủ.';
        this.toastService.error(msg);
      },
    });
  }
}
