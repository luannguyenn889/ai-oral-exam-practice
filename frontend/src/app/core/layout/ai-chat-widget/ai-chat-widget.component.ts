import {
  Component,
  ElementRef,
  inject,
  OnDestroy,
  OnInit,
  ViewChild,
} from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { NavigationEnd, Router } from '@angular/router';
import { filter, Subscription } from 'rxjs';
import { AuthService } from '../../auth/auth.service';
import { AiRagService } from '../../services/ai-rag.service';
import { AiChatBridgeService } from '../../services/ai-chat-bridge.service';
import { ToastService } from '../../services/toast.service';
import { PracticeApi } from '../../../data-access/api/practice.api';
import { Course, RagChatMessage, RagChunkResult } from '../../../shared/models';
import { RagChunkPreviewModalComponent } from '../../../features/instructor/course-documents/rag-chunk-preview-modal/rag-chunk-preview-modal.component';
import {
  AiChatMessageComponent,
  ChatApplyEvent,
  ChatPreviewCitationEvent,
} from './ai-chat-message/ai-chat-message.component';

interface QuickPrompt {
  icon: string;
  label: string;
  prompt: string;
}

@Component({
  selector: 'app-ai-chat-widget',
  standalone: true,
  imports: [CommonModule, FormsModule, RagChunkPreviewModalComponent, AiChatMessageComponent],
  templateUrl: './ai-chat-widget.component.html',
  styleUrl: './ai-chat-widget.component.css',
})
export class AiChatWidgetComponent implements OnInit, OnDestroy {
  private readonly authService = inject(AuthService);
  private readonly aiRagService = inject(AiRagService);
  private readonly aiChatBridge = inject(AiChatBridgeService);
  private readonly toastService = inject(ToastService);
  private readonly practiceApi = inject(PracticeApi);
  private readonly router = inject(Router);

  @ViewChild('messagesEnd') messagesEndRef?: ElementRef<HTMLDivElement>;
  @ViewChild('messagesContainer') messagesContainerRef?: ElementRef<HTMLDivElement>;
  @ViewChild('composerInput') composerInputRef?: ElementRef<HTMLTextAreaElement>;

  isOpen = false;
  isExpanded = false;
  sending = false;
  draft = '';

  courses: Course[] = [];
  selectedCourseCode = '';
  useRag = true;
  inExamRoom = false;
  inQuestionEditor = false;
  messages: RagChatMessage[] = [];
  copiedMessageId: string | null = null;
  showScrollToBottom = false;
  inspectingChunk: RagChunkResult | null = null;
  inspectingCourseCode = '';

  private coursesLoaded = false;
  private routeSub: Subscription | null = null;

  get userRole(): 'student' | 'instructor' | 'admin' {
    const r = this.authService.getRole();
    if (r === 'instructor' || r === 'admin') return r;
    return 'student';
  }

  get isInstructor(): boolean {
    return this.userRole === 'instructor' || this.userRole === 'admin';
  }

  get assistantTitle(): string {
    return this.isInstructor ? 'Trợ lý biên soạn AI' : 'Trợ lý ôn tập vấn đáp';
  }

  get assistantSubtitle(): string {
    if (this.isInstructor) {
      return 'Hỗ trợ biên soạn & tra cứu giáo trình';
    }
    return this.inExamRoom
      ? 'Chế độ gợi mở trong phòng luyện nói'
      : 'Ôn tập kiến thức & luyện phản xạ';
  }

  get isRagReady(): boolean {
    return this.useRag && !!this.selectedCourseCode;
  }

  get quickPrompts(): QuickPrompt[] {
    if (this.isInstructor) {
      return [
        {
          icon: 'menu_book',
          label: 'Tra cứu nhanh giáo trình',
          prompt:
            'Tóm tắt các khái niệm trọng tâm trong giáo trình môn này để mình chọn nội dung ra đề vấn đáp.',
        },
        {
          icon: 'fork_right',
          label: 'Gợi ý câu hỏi phụ (follow-up)',
          prompt:
            'Gợi ý 3 câu hỏi phụ để hỏi xoáy sinh viên về sự khác nhau giữa mô hình Thác nước và Agile.',
        },
        {
          icon: 'checklist',
          label: 'Tư vấn chia điểm Rubric 10đ',
          prompt:
            'Nên chia thang điểm 10 thế nào cho câu hỏi yêu cầu trình bày khái niệm, cơ chế và lấy ví dụ thực tế?',
        },
      ];
    }
    if (this.inExamRoom) {
      return [
        {
          icon: 'record_voice_over',
          label: 'Cách mở đầu câu trả lời',
          prompt:
            'Gợi ý cho em cấu trúc mở đầu và chuyển ý mạch lạc khi trả lời câu hỏi vấn đáp trong 2 phút.',
        },
        {
          icon: 'label',
          label: 'Mẹo nhớ thuật ngữ chính',
          prompt:
            'Làm sao để diễn đạt các thuật ngữ chuyên ngành tự nhiên khi nói mà không bị học vẹt?',
        },
      ];
    }
    return [
      {
        icon: 'compare_arrows',
        label: 'Phân biệt hai khái niệm',
        prompt:
          'Giải thích ngắn gọn và phân biệt Verification với Validation kèm 1 ví dụ dễ nhớ.',
      },
      {
        icon: 'record_voice_over',
        label: 'Tóm tắt ý để trình bày miệng',
        prompt: 'Tóm tắt giúp em các ý cốt lõi của Scrum theo bố cục nói miệng trong 2 phút.',
      },
      {
        icon: 'quiz',
        label: 'Luyện hỏi xoáy đáp xoay',
        prompt:
          'Đặt cho em 1 câu hỏi vấn đáp ngắn về môn học này để em trả lời thử rồi góp ý giúp em.',
      },
    ];
  }

  ngOnInit(): void {
    this.syncRouteContext(this.router.url);
    this.routeSub = this.router.events
      .pipe(filter((e): e is NavigationEnd => e instanceof NavigationEnd))
      .subscribe((e) => this.syncRouteContext(e.urlAfterRedirects));
  }

  ngOnDestroy(): void {
    this.routeSub?.unsubscribe();
  }

  toggle(): void {
    this.isOpen = !this.isOpen;
    if (this.isOpen && !this.coursesLoaded) {
      this.loadCourses();
    }
    if (this.isOpen) {
      this.scrollToBottom();
    }
  }

  toggleExpand(): void {
    this.isExpanded = !this.isExpanded;
  }

  toggleRag(): void {
    if (!this.selectedCourseCode) return;
    this.useRag = !this.useRag;
  }

  clearConversation(): void {
    if (this.sending) return;
    this.messages = [];
    this.showScrollToBottom = false;
  }

  useQuickPrompt(prompt: string): void {
    if (this.sending) return;
    this.draft = prompt;
    this.sendMessage();
  }

  autoResizeInput(event?: Event): void {
    const el = (event?.target as HTMLTextAreaElement) || this.composerInputRef?.nativeElement;
    if (!el) return;
    el.style.height = 'auto';
    const maxHeight = 108;
    const nextHeight = Math.min(el.scrollHeight, maxHeight);
    el.style.height = `${Math.max(36, nextHeight)}px`;
    el.style.overflowY = el.scrollHeight > maxHeight ? 'auto' : 'hidden';
  }

  onComposerKeydown(event: KeyboardEvent): void {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      this.sendMessage();
    }
  }

  sendMessage(overrideText?: string): void {
    const text = (overrideText ?? this.draft).trim();
    if (!text || this.sending) return;

    const historyPayload = this.messages
      .filter((m) => !m.isError)
      .slice(-8)
      .map((m) => ({ role: m.role, content: m.content }));

    this.messages.push({
      id: `u-${Date.now()}`,
      role: 'user',
      content: text,
      timestamp: this.nowLabel(),
    });
    if (overrideText === undefined) {
      this.draft = '';
      this.resetComposerHeight();
    }
    this.sending = true;
    this.scrollToBottom();

    this.aiRagService
      .chatWithAssistant({
        message: text,
        history: historyPayload,
        userRole: this.userRole,
        courseId: this.isRagReady ? this.selectedCourseCode : null,
        useRag: this.isRagReady,
        inExamRoom: !this.isInstructor && this.inExamRoom,
      })
      .subscribe({
        next: (res) => {
          this.sending = false;
          this.messages.push({
            id: `a-${Date.now()}`,
            role: 'assistant',
            content: res.reply,
            citations: res.citations || [],
            usedRag: res.usedRag,
            courseId: res.courseId ?? (this.isRagReady ? this.selectedCourseCode : null),
            timestamp: this.nowLabel(),
          });
          this.scrollToBottom();
        },
        error: () => {
          this.sending = false;
          this.messages.push({
            id: `err-${Date.now()}`,
            role: 'assistant',
            content:
              'Không kết nối được tới AI Service (cổng 8000). Hãy kiểm tra dịch vụ AI đang chạy rồi thử gửi lại.',
            timestamp: this.nowLabel(),
            isError: true,
          });
          this.scrollToBottom();
        },
      });
  }

  copyReply(msg: RagChatMessage): void {
    if (typeof navigator !== 'undefined' && navigator.clipboard) {
      void navigator.clipboard.writeText(msg.content);
      this.copiedMessageId = msg.id;
      this.toastService.success('Đã sao chép nội dung trả lời.');
      setTimeout(() => {
        if (this.copiedMessageId === msg.id) {
          this.copiedMessageId = null;
        }
      }, 1800);
    }
  }

  onApplyToEditor(event: ChatApplyEvent): void {
    this.aiChatBridge.emitApply(event);
  }

  regenerateForMessage(msgIndex: number): void {
    if (this.sending) return;
    for (let i = msgIndex - 1; i >= 0; i--) {
      if (this.messages[i].role === 'user') {
        this.sendMessage(this.messages[i].content);
        return;
      }
    }
  }

  condenseReply(): void {
    if (this.sending) return;
    this.sendMessage(
      'Hãy rút gọn câu trả lời vừa rồi thành 3-4 gạch đầu dòng súc tích, giữ lại các từ khóa cốt lõi nhất.',
    );
  }

  makeHarder(): void {
    if (this.sending) return;
    this.sendMessage(
      'Hãy làm khó hơn và phân tích chuyên sâu hơn (thêm tình huống vận dụng hoặc câu hỏi phản biện) cho nội dung vừa rồi.',
    );
  }

  onMessagesScroll(): void {
    const el = this.messagesContainerRef?.nativeElement;
    if (!el) return;
    const distanceFromBottom = el.scrollHeight - el.scrollTop - el.clientHeight;
    this.showScrollToBottom = distanceFromBottom > 96;
  }

  openCitationPreview(event: ChatPreviewCitationEvent): void {
    const courseCode = (event.message.courseId || this.selectedCourseCode || '').trim();
    if (!courseCode || !event.citation.source) return;
    this.inspectingCourseCode = courseCode;
    this.inspectingChunk = {
      chunkId: `${event.message.id}-cit-${event.index}`,
      source: event.citation.source,
      courseId: courseCode,
      index: event.index,
      text: event.citation.snippet || '',
      retrievedBy: 'chat_citation',
      rrfScore: 0,
      method: 'rag_chat',
      pageStart: event.citation.pageStart ?? null,
      pageEnd: event.citation.pageEnd ?? null,
      matchedTerms: [],
    };
  }

  closeCitationPreview(): void {
    this.inspectingChunk = null;
    this.inspectingCourseCode = '';
  }

  scrollToBottom(): void {
    this.showScrollToBottom = false;
    setTimeout(() => {
      this.messagesEndRef?.nativeElement.scrollIntoView({ behavior: 'smooth', block: 'end' });
    }, 30);
  }

  private resetComposerHeight(): void {
    setTimeout(() => {
      const el = this.composerInputRef?.nativeElement;
      if (el) {
        el.style.height = '36px';
        el.style.overflowY = 'hidden';
      }
    }, 0);
  }

  private loadCourses(): void {
    this.coursesLoaded = true;
    const mineOnly = this.userRole === 'instructor';
    this.practiceApi.getCourses(mineOnly).subscribe({
      next: (list) => {
        this.courses = list || [];
        this.matchCourseFromUrl(this.router.url);
        if (!this.selectedCourseCode && this.courses.length > 0) {
          this.selectedCourseCode = this.courses[0].code;
        }
      },
      error: () => {
        this.courses = [];
      },
    });
  }

  private syncRouteContext(url: string): void {
    this.inExamRoom = url.includes('/student/practice/');
    this.inQuestionEditor =
      url.includes('/instructor/questions/new') || /\/instructor\/questions\/[^/]+\/edit/.test(url);
    if (this.courses.length > 0) {
      this.matchCourseFromUrl(url);
    }
  }

  private matchCourseFromUrl(url: string): void {
    const pathMatch = url.match(/\/courses\/([^/?#]+)/i);
    const queryMatch = url.match(/[?&]courseId=([^&#]+)/i);
    const rawToken = decodeURIComponent((pathMatch?.[1] || queryMatch?.[1] || '').trim());
    if (!rawToken) return;

    const matched = this.courses.find(
      (c) => c.id === rawToken || c.code.toLowerCase() === rawToken.toLowerCase(),
    );
    if (matched) {
      this.selectedCourseCode = matched.code;
    }
  }

  private nowLabel(): string {
    const d = new Date();
    return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
  }
}
