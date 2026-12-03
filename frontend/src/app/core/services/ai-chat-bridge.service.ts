import { Injectable } from '@angular/core';
import { Subject } from 'rxjs';

export interface ChatApplyPayload {
  target: 'sampleAnswer' | 'content';
  text: string;
}

@Injectable({
  providedIn: 'root',
})
export class AiChatBridgeService {
  private readonly applySubject = new Subject<ChatApplyPayload>();
  readonly apply$ = this.applySubject.asObservable();

  emitApply(payload: ChatApplyPayload): void {
    this.applySubject.next(payload);
  }
}
