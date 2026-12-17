import {
  Component,
  ElementRef,
  HostListener,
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

const MIN_DOCKED_WIDTH = 380;
const MAX_DOCKED_WIDTH = 680;
const DEFAULT_DOCKED_WIDTH = 460;
const MAX_PERSISTED_MESSAGES = 40;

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
  isDocked = false;
  dockedWidth = DEFAULT_DOCKED_WIDTH;
  isResizing = false;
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
  isScrolledFromTop = false;
  inspectingChunk: RagChunkResult | null = null;
  inspectingCourseCode = '';

  canUndoClear = false;
  private clearedMessagesBackup: RagChatMessage[] = [];
  private undoClearTimer: ReturnType<typeof setTimeout> | null = null;

  private coursesLoaded = false;
  private routeSub: Subscription | null = null;
  private chatRequestSub: Subscription | null = null;
  private resizeStartX = 0;
  private resizeStartWidth = DEFAULT_DOCKED_WIDTH;
  private boundResizeMove = (e: MouseEvent) => this.onResizeMove(e);
  private boundResizeEnd = () => this.onResizeEnd();

  get userRole(): 'student' | 'instructor' | 'admin' {
    const r = this.authService.getRole();
    if (r === 'instructor' || r === 'admin') return r;
    return 'student';
  }

  get isInstructor(): boolean {
    return this.userRole === 'instructor' || this.userRole === 'admin';
  }

  get assistantTitle(): string {
    if (this.userRole === 'admin') return 'Trợ lý tra cứu AI';
    return this.isInstructor ? 'Trợ lý biên soạn AI' : 'Trợ lý ôn tập vấn đáp';
  }

  get assistantSubtitle(): string {
    if (this.userRole === 'admin') return 'Tra cứu và tóm tắt giáo trình';
    if (this.isInstructor) {
      return 'Tra cứu giáo trình và gợi ý câu hỏi';
    }
    return this.inExamRoom
      ? 'Gợi ý từ khóa và dàn ý'
      : 'Giải thích bài học và góp ý câu trả lời';
  }

  get assistantWelcome(): string {
    if (this.userRole === 'admin') {
      return 'Chọn học phần và bật tra cứu giáo trình để tìm nội dung hoặc tóm tắt tài liệu.';
    }
    if (this.isInstructor) {
      return 'Bạn có thể hỏi về giáo trình của học phần, nhờ gợi ý câu hỏi phụ hoặc tham khảo cách chia điểm.';
    }
    return this.inExamRoom
      ? 'Hỏi về từ khóa hoặc cách sắp xếp ý để tự trình bày câu trả lời.'
      : 'Bạn có thể tra cứu giáo trình, hỏi về một khái niệm hoặc gửi thử câu trả lời để nhận góp ý.';
  }

  get composerPlaceholder(): string {
    if (this.userRole === 'admin') return 'Nhập nội dung cần tra cứu…';
    if (this.isInstructor) return 'Nhập yêu cầu tra cứu hoặc biên soạn…';
    return this.inExamRoom ? 'Hỏi về từ khóa hoặc dàn ý…' : 'Nhập câu hỏi hoặc câu trả lời thử…';
  }

  get isRagReady(): boolean {
    return this.useRag && !!this.selectedCourseCode;
  }

  get sendingStatusLabel(): string {
    if (this.isRagReady) {
      return `Đang tra cứu giáo trình ${this.selectedCourseCode}...`;
    }
    return 'Đang tổng hợp câu trả lời...';
  }

  get quickPrompts(): QuickPrompt[] {
    if (this.userRole === 'admin') {
      if (!this.isRagReady) return [];
      return [
        {
          icon: 'menu_book',
          label: 'Tra cứu khái niệm',
          prompt: 'Giải thích một khái niệm trọng tâm trong giáo trình học phần và dẫn nguồn.',
        },
        {
          icon: 'summarize',
          label: 'Tóm tắt nội dung',
          prompt: 'Tóm tắt các ý chính trong tài liệu của học phần đang chọn.',
        },
      ];
    }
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

  private get storageKey(): string {
    return `ai_chat_history_${this.userRole}`;
  }

  @HostListener('document:keydown.escape')
  onEscapeKey(): void {
    if (this.inspectingChunk) {
      this.closeCitationPreview();
      return;
    }
    if (this.isOpen) {
      this.isOpen = false;
    }
  }

  ngOnInit(): void {
    this.restoreSessionState();
    this.syncRouteContext(this.router.url);
    this.routeSub = this.router.events
      .pipe(filter((e): e is NavigationEnd => e instanceof NavigationEnd))
      .subscribe((e) => this.syncRouteContext(e.urlAfterRedirects));
  }

  ngOnDestroy(): void {
    this.routeSub?.unsubscribe();
    this.chatRequestSub?.unsubscribe();
    this.clearUndoTimer();
    this.detachResizeListeners();
  }

  toggle(): void {
    this.isOpen = !this.isOpen;
    if (this.isOpen && !this.coursesLoaded) {
      this.loadCourses();
    }
    if (this.isOpen) {
      this.scrollToBottom();
      this.focusComposer();
    }
  }

  toggleExpand(): void {
    this.isDocked = false;
    this.isExpanded = !this.isExpanded;
  }

  toggleDock(): void {
    this.isDocked = !this.isDocked;
    if (this.isDocked) {
      this.isExpanded = false;
    }
  }

  startResize(event: MouseEvent): void {
    if (!this.isDocked) return;
    event.preventDefault();
    this.isResizing = true;
    this.resizeStartX = event.clientX;
    this.resizeStartWidth = this.dockedWidth;
    if (typeof document !== 'undefined') {
      document.addEventListener('mousemove', this.boundResizeMove);
      document.addEventListener('mouseup', this.boundResizeEnd);
    }
  }

  private onResizeMove(event: MouseEvent): void {
    if (!this.isResizing) return;
    const delta = this.resizeStartX - event.clientX;
    const maxAllowed = Math.min(MAX_DOCKED_WIDTH, Math.floor((window.innerWidth || 1280) * 0.85));
    this.dockedWidth = Math.max(
      MIN_DOCKED_WIDTH,
      Math.min(maxAllowed, this.resizeStartWidth + delta),
    );
  }

  private onResizeEnd(): void {
    if (!this.isResizing) return;
    this.isResizing = false;
    this.detachResizeListeners();
    try {
      sessionStorage.setItem('ai_chat_docked_width', String(this.dockedWidth));
    } catch {
      // ignore storage errors
    }
  }

  private detachResizeListeners(): void {
    if (typeof document !== 'undefined') {
      document.removeEventListener('mousemove', this.boundResizeMove);
      document.removeEventListener('mouseup', this.boundResizeEnd);
    }
  }

  stopGeneration(): void {
    if (!this.sending) return;
    this.chatRequestSub?.unsubscribe();
    this.chatRequestSub = null;
    this.sending = false;
  }

  toggleRag(): void {
    if (!this.selectedCourseCode) return;
    this.useRag = !this.useRag;
  }

  clearConversation(): void {
    if (this.sending || this.messages.length === 0) return;
    this.clearedMessagesBackup = [...this.messages];
    this.messages = [];
    this.showScrollToBottom = false;
    this.isScrolledFromTop = false;
    this.canUndoClear = true;
    this.persistMessages();
    this.clearUndoTimer();
    this.undoClearTimer = setTimeout(() => {
      this.canUndoClear = false;
      this.clearedMessagesBackup = [];
    }, 6000);
  }

  undoClearConversation(): void {
    if (!this.canUndoClear || this.clearedMessagesBackup.length === 0) return;
    this.messages = [...this.clearedMessagesBackup];
    this.clearedMessagesBackup = [];
    this.canUndoClear = false;
    this.clearUndoTimer();
    this.persistMessages();
    this.scrollToBottom();
  }

  useQuickPrompt(prompt: string, sendImmediately = true): void {
    if (this.sending) return;
    this.draft = prompt;
    if (sendImmediately) {
      this.sendMessage();
    } else {
      setTimeout(() => {
        this.autoResizeInput();
        const el = this.composerInputRef?.nativeElement;
        if (el) {
          el.focus();
          el.setSelectionRange(el.value.length, el.value.length);
        }
      }, 0);
    }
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

  sendMessage(overrideText?: string, skipUserBubble = false): void {
    const text = (overrideText ?? this.draft).trim();
    if (!text || this.sending) return;

    this.canUndoClear = false;
    this.clearedMessagesBackup = [];
    this.clearUndoTimer();

    const historyPayload = this.messages
      .filter((m) => !m.isError)
      .slice(-8)
      .map((m) => ({ role: m.role, content: m.content }));

    if (!skipUserBubble) {
      this.messages.push({
        id: `u-${Date.now()}`,
        role: 'user',
        content: text,
        timestamp: this.nowLabel(),
      });
      this.persistMessages();
    }
    if (overrideText === undefined) {
      this.draft = '';
      this.resetComposerHeight();
    }
    this.sending = true;
    this.scrollToBottom();

    this.chatRequestSub?.unsubscribe();
    this.chatRequestSub = this.aiRagService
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
          this.chatRequestSub = null;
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
          this.persistMessages();
          this.scrollToBottom();
        },
        error: () => {
          this.chatRequestSub = null;
          this.sending = false;
          this.messages.push({
            id: `err-${Date.now()}`,
            role: 'assistant',
            content:
              'Không kết nối được tới AI Service hoặc mô hình đang quá tải. Bấm "Thử lại" bên dưới để gửi lại.',
            timestamp: this.nowLabel(),
            isError: true,
          });
          this.persistMessages();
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

  retryForMessage(msgIndex: number): void {
    if (this.sending) return;
    let lastUserText = '';
    for (let i = msgIndex - 1; i >= 0; i--) {
      if (this.messages[i].role === 'user') {
        lastUserText = this.messages[i].content;
        break;
      }
    }
    if (!lastUserText) return;
    if (this.messages[msgIndex]?.isError) {
      this.messages.splice(msgIndex, 1);
      this.persistMessages();
    }
    this.sendMessage(lastUserText, true);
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
    this.isScrolledFromTop = el.scrollTop > 6;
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

  private focusComposer(): void {
    setTimeout(() => {
      this.composerInputRef?.nativeElement.focus();
    }, 40);
  }

  private clearUndoTimer(): void {
    if (this.undoClearTimer) {
      clearTimeout(this.undoClearTimer);
      this.undoClearTimer = null;
    }
  }

  private persistMessages(): void {
    try {
      const toStore = this.messages.slice(-MAX_PERSISTED_MESSAGES);
      sessionStorage.setItem(this.storageKey, JSON.stringify(toStore));
    } catch {
      // ignore storage quota errors
    }
  }

  private restoreSessionState(): void {
    try {
      const raw = sessionStorage.getItem(this.storageKey);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (Array.isArray(parsed)) {
          this.messages = parsed.slice(-MAX_PERSISTED_MESSAGES);
        }
      }
      const savedWidth = Number(sessionStorage.getItem('ai_chat_docked_width'));
      if (Number.isFinite(savedWidth) && savedWidth >= MIN_DOCKED_WIDTH && savedWidth <= MAX_DOCKED_WIDTH) {
        this.dockedWidth = savedWidth;
      }
    } catch {
      // ignore invalid session data
    }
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
