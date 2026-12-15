import { NgZone, provideZoneChangeDetection } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, provideRouter, Router } from '@angular/router';
import { of, throwError } from 'rxjs';
import { describe, expect, it, vi } from 'vitest';
import { AiRagService } from '../../../core/services/ai-rag.service';
import { ToastService } from '../../../core/services/toast.service';
import { PracticeApi } from '../../../data-access/api/practice.api';
import { PracticeRecorderComponent } from './practice-recorder.component';

describe('PracticeRecorderComponent', () => {
  it('pauses, previews after one stop click, retries failed steps and discards a cancelled take', async () => {
    const stopTrack = vi.fn();
    const stream = { getTracks: () => [{ stop: stopTrack }] };
    const originalMediaDevices = Object.getOwnPropertyDescriptor(navigator, 'mediaDevices');
    const originalScroll = Object.getOwnPropertyDescriptor(HTMLElement.prototype, 'scrollIntoView');
    const scrollIntoView = vi.fn();
    const createPracticeSession = vi.fn(() => of({ id: 'attempt-1' }));
    const uploadAudio = vi.fn()
      .mockReturnValueOnce(throwError(() => new Error('Upload unavailable')))
      .mockReturnValue(of({ id: 'attempt-1' }));
    const requestTranscription = vi.fn()
      .mockReturnValueOnce(throwError(() => new Error('STT unavailable')))
      .mockReturnValue(of({ status: 'success' }));
    let finishRecording!: () => void;

    class FakeRecorder {
      state = 'inactive';
      ondataavailable?: (event: { data: Blob }) => void;
      onstop?: () => void;

      constructor(readonly stream: unknown) {}

      start(): void {
        this.state = 'recording';
      }

      pause(): void {
        this.state = 'paused';
      }

      resume(): void {
        this.state = 'recording';
      }

      stop(): void {
        this.state = 'inactive';
        finishRecording = () => {
          this.ondataavailable?.({ data: new Blob(['recording payload']) });
          this.onstop?.();
        };
      }
    }

    vi.stubGlobal('MediaRecorder', FakeRecorder);
    Object.defineProperty(navigator, 'mediaDevices', {
      configurable: true,
      value: { getUserMedia: vi.fn().mockResolvedValue(stream) },
    });
    Object.defineProperty(HTMLElement.prototype, 'scrollIntoView', {
      configurable: true,
      value: scrollIntoView,
    });

    try {
      TestBed.configureTestingModule({
        imports: [PracticeRecorderComponent],
        providers: [
          provideRouter([]),
          provideZoneChangeDetection({ eventCoalescing: true }),
          { provide: ActivatedRoute, useValue: {
            snapshot: { paramMap: convertToParamMap({ questionId: 'q1' }) },
          } },
          { provide: PracticeApi, useValue: {
            getQuestion: () => of({ id: 'q1', courseId: 'CNPM', title: 'Kiểm thử', content: 'Trình bày.' }),
            getCourses: () => of([]),
            createPracticeSession,
            uploadAudio,
            requestTranscription,
          } },
          { provide: AiRagService, useValue: { getHealth: () => of({}) } },
          { provide: ToastService, useValue: { error: vi.fn(), success: vi.fn() } },
        ],
      });
      const fixture = TestBed.createComponent(PracticeRecorderComponent);
      const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
      fixture.autoDetectChanges();
      const page: HTMLElement = fixture.nativeElement;
      const button = (label: string) => Array.from(page.querySelectorAll('button'))
        .find(element => element.textContent?.includes(label))!;

      page.querySelector<HTMLButtonElement>('.mic-btn')!.click();
      await vi.waitFor(() => expect(page.querySelector('.mic-btn--recording')).not.toBeNull());
      button('Tạm dừng').click();
      await fixture.whenStable();
      expect(page.textContent).toContain('Đã tạm dừng thu âm');
      button('Tiếp tục').click();
      await vi.waitFor(() => expect(fixture.componentInstance.isPaused).toBe(false));
      page.querySelector<HTMLButtonElement>('.mic-btn--recording')!.click();
      await fixture.whenStable();
      expect(page.querySelector('.audio-ready-box')).toBeNull();
      expect(page.querySelector<HTMLButtonElement>('.mic-btn')?.disabled).toBe(true);

      TestBed.inject(NgZone).runOutsideAngular(finishRecording);
      await fixture.whenStable();
      expect(page.querySelector('.audio-ready-box')?.textContent).toContain('Ban_ghi_am_truc_tiep.webm');
      expect(scrollIntoView).toHaveBeenCalledOnce();
      expect(stopTrack).toHaveBeenCalledOnce();

      button('Nộp âm thanh').click();
      await fixture.whenStable();
      expect(requestTranscription).not.toHaveBeenCalled();
      button('Thử gửi lại').click();
      await fixture.whenStable();
      expect(uploadAudio).toHaveBeenCalledTimes(2);
      expect(uploadAudio.mock.calls[0][1]).toBe(uploadAudio.mock.calls[1][1]);
      button('Thử lại nhận dạng').click();
      await fixture.whenStable();
      expect(createPracticeSession).toHaveBeenCalledTimes(1);
      expect(uploadAudio).toHaveBeenCalledTimes(2);
      expect(requestTranscription.mock.calls).toEqual([['attempt-1'], ['attempt-1']]);
      expect(navigate).toHaveBeenCalledWith(['/student/sessions', 'attempt-1', 'transcript']);

      button('Thu lại').click();
      await vi.waitFor(() => expect(page.querySelector('.mic-btn--recording')).not.toBeNull());
      button('Tạm dừng').click();
      await fixture.whenStable();
      button('Hủy bản ghi').click();
      TestBed.inject(NgZone).runOutsideAngular(finishRecording);
      await fixture.whenStable();
      expect(page.querySelector('.audio-ready-box')).toBeNull();
      expect(stopTrack).toHaveBeenCalledTimes(2);
    } finally {
      TestBed.resetTestingModule();
      vi.unstubAllGlobals();
      if (originalMediaDevices) Object.defineProperty(navigator, 'mediaDevices', originalMediaDevices);
      else Reflect.deleteProperty(navigator, 'mediaDevices');
      if (originalScroll) Object.defineProperty(HTMLElement.prototype, 'scrollIntoView', originalScroll);
      else Reflect.deleteProperty(HTMLElement.prototype, 'scrollIntoView');
    }
  });
});
