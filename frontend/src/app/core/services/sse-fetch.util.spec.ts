import { describe, expect, it, vi } from 'vitest';
import { observeSsePost, SseFetchError } from './sse-fetch.util';

function createChunkedStream(chunks: string[]): ReadableStream<Uint8Array> {
  const encoder = new TextEncoder();
  return new ReadableStream<Uint8Array>({
    start(controller) {
      for (const chunk of chunks) {
        controller.enqueue(encoder.encode(chunk));
      }
      controller.close();
    },
  });
}

describe('observeSsePost', () => {
  it('attaches Authorization header and emits stage and result events across chunk boundaries', async () => {
    localStorage.setItem('oral_exam_access_token', 'jwt-token-123');
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        createChunkedStream([
          'event: stage\ndata: {"stage":"trans',
          'cribing"}\n\nevent: stage\ndata: {"stage":"correcting"}\n\n',
          'event: result\ndata: {"raw_transcript":"hello"}\n\n',
        ]),
        { status: 200, headers: { 'Content-Type': 'text/event-stream' } },
      ),
    );
    vi.stubGlobal('fetch', fetchMock);

    try {
      const received: { event: string; data: unknown }[] = [];
      await new Promise<void>((resolve, reject) => {
        observeSsePost('http://localhost:8000/ai/transcriptions/upload/stream', {
          body: new FormData(),
        }).subscribe({
          next: (msg) => received.push(msg),
          error: reject,
          complete: resolve,
        });
      });

      expect(fetchMock).toHaveBeenCalledOnce();
      const [, init] = fetchMock.mock.calls[0];
      expect((init as RequestInit).headers).toMatchObject({
        Accept: 'text/event-stream',
        Authorization: 'Bearer jwt-token-123',
      });
      expect(received).toEqual([
        { event: 'stage', data: { stage: 'transcribing' } },
        { event: 'stage', data: { stage: 'correcting' } },
        { event: 'result', data: { raw_transcript: 'hello' } },
      ]);
    } finally {
      localStorage.removeItem('oral_exam_access_token');
      vi.unstubAllGlobals();
    }
  });

  it('errors when stream closes before receiving result or error', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(createChunkedStream(['event: stage\ndata: {"stage":"retrieving_rag"}\n\n']), {
        status: 200,
        headers: { 'Content-Type': 'text/event-stream' },
      }),
    );
    vi.stubGlobal('fetch', fetchMock);

    try {
      const err = await new Promise<unknown>((resolve) => {
        observeSsePost('http://localhost:8000/ai/evaluations/stream', {
          body: '{}',
          contentType: 'application/json',
        }).subscribe({
          error: resolve,
        });
      });

      expect(err).toBeInstanceOf(SseFetchError);
      expect((err as SseFetchError).disconnected).toBe(true);
      expect((err as SseFetchError).message).toContain('Mất kết nối');
    } finally {
      vi.unstubAllGlobals();
    }
  });

  it('aborts the underlying fetch request when unsubscribed', () => {
    let capturedSignal: AbortSignal | undefined;
    const fetchMock = vi.fn().mockImplementation((_url: string, init?: RequestInit) => {
      capturedSignal = init?.signal ?? undefined;
      return new Promise(() => undefined);
    });
    vi.stubGlobal('fetch', fetchMock);

    try {
      const sub = observeSsePost('http://localhost:8000/ai/evaluations/stream', {
        body: '{}',
        contentType: 'application/json',
      }).subscribe();

      expect(capturedSignal?.aborted).toBe(false);
      sub.unsubscribe();
      expect(capturedSignal?.aborted).toBe(true);
    } finally {
      vi.unstubAllGlobals();
    }
  });
});
