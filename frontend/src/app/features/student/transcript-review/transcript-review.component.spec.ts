import { provideZoneChangeDetection } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, provideRouter, Router } from '@angular/router';
import { of, Subject } from 'rxjs';
import { describe, expect, it, vi } from 'vitest';
import { AiRagService } from '../../../core/services/ai-rag.service';
import { ToastService } from '../../../core/services/toast.service';
import {
  PracticeApi,
  PracticeEvaluationStreamEvent,
} from '../../../data-access/api/practice.api';
import { TranscriptReviewComponent } from './transcript-review.component';

describe('TranscriptReviewComponent', () => {
  it('shows SSE grading stages, keeps transcript on disconnect for retry, and navigates on result', async () => {
    const firstStream = new Subject<PracticeEvaluationStreamEvent>();
    const secondStream = new Subject<PracticeEvaluationStreamEvent>();
    const requestEvaluationStream = vi
      .fn()
      .mockReturnValueOnce(firstStream.asObservable())
      .mockReturnValueOnce(secondStream.asObservable());
    const saveConfirmedTranscript = vi.fn(() => of({ id: 'session-1' }));
    const courseId = '492b4685-44db-4ae4-8f9b-ae44173c5d1a';

    try {
      TestBed.configureTestingModule({
        imports: [TranscriptReviewComponent],
        providers: [
          provideRouter([]),
          provideZoneChangeDetection({ eventCoalescing: true }),
          {
            provide: ActivatedRoute,
            useValue: { snapshot: { paramMap: convertToParamMap({ sessionId: 'session-1' }) } },
          },
          {
            provide: PracticeApi,
            useValue: {
              getPracticeSession: () =>
                of({
                  id: 'session-1',
                  questionId: 'q1',
                  transcript: 'Câu trả lời ban đầu',
                  rawTranscript: 'Câu trả lời ban đầu',
                }),
              getQuestion: () =>
                of({ id: 'q1', courseId, title: 'Kiểm thử', content: 'Trình bày.' }),
              getCourses: () => of([{ id: courseId, code: 'CNPM', name: 'Công nghệ phần mềm' }]),
              saveConfirmedTranscript,
              requestEvaluationStream,
            },
          },
          { provide: AiRagService, useValue: { correctTranscript: vi.fn() } },
          {
            provide: ToastService,
            useValue: { error: vi.fn(), success: vi.fn(), warning: vi.fn(), info: vi.fn() },
          },
        ],
      });

      const fixture = TestBed.createComponent(TranscriptReviewComponent);
      const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
      fixture.autoDetectChanges();
      await fixture.whenStable();

      const page: HTMLElement = fixture.nativeElement;
      expect(page.querySelector('.course-badge')?.textContent).toBe('Công nghệ phần mềm');
      expect(page.querySelector('.question-summary-card')?.textContent).not.toContain(courseId);
      const submitBtn = () =>
        Array.from(page.querySelectorAll('button')).find(
          (el) =>
            el.textContent?.includes('Chấm điểm') ||
            el.textContent?.includes('Thử chấm lại') ||
            el.textContent?.includes('Đang'),
        )!;

      submitBtn().click();
      await fixture.whenStable();

      firstStream.next({ type: 'stage', stage: 'grading_rubric' });
      await fixture.whenStable();
      expect(page.textContent).toContain('Đang chấm theo rubric');

      firstStream.error(new Error('Mất kết nối trong quá trình xử lý.'));
      await fixture.whenStable();
      expect(page.querySelector('[role="alert"]')?.textContent).toContain('Mất kết nối');
      expect(fixture.componentInstance.editedTranscript).toBe('Câu trả lời ban đầu');
      expect(page.textContent).toContain('Thử chấm lại');

      submitBtn().click();
      await fixture.whenStable();
      secondStream.next({ type: 'stage', stage: 'verifying_citations' });
      await fixture.whenStable();
      expect(page.textContent).toContain('Đang kiểm tra dẫn chứng');

      secondStream.next({
        type: 'result',
        status: 'success',
        sessionId: 'saved-record-1',
        persisted: true,
      });
      secondStream.complete();
      await fixture.whenStable();

      expect(requestEvaluationStream).toHaveBeenCalledTimes(2);
      expect(navigate).toHaveBeenCalledWith(['/student/sessions', 'saved-record-1', 'result']);
    } finally {
      TestBed.resetTestingModule();
    }
  });
});
