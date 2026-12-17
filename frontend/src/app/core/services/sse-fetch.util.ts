import { Observable } from 'rxjs';

export interface SseMessage {
  event: string;
  data: unknown;
}

export class SseFetchError extends Error {
  constructor(
    message: string,
    public readonly code = 0,
    public readonly disconnected = false,
  ) {
    super(message);
    this.name = 'SseFetchError';
  }
}

export interface SsePostOptions {
  body: FormData | string;
  contentType?: string;
  headers?: Record<string, string>;
}

const ACCESS_TOKEN_KEY = 'oral_exam_access_token';

function parseSseBlock(block: string): SseMessage | null {
  let event = 'message';
  const dataLines: string[] = [];

  for (const rawLine of block.split(/\r?\n/)) {
    if (!rawLine || rawLine.startsWith(':')) continue;
    if (rawLine.startsWith('event:')) {
      event = rawLine.slice(6).trim() || 'message';
    } else if (rawLine.startsWith('data:')) {
      const value = rawLine.slice(5);
      dataLines.push(value.startsWith(' ') ? value.slice(1) : value);
    }
  }

  if (dataLines.length === 0) return null;
  const rawData = dataLines.join('\n');
  try {
    return { event, data: JSON.parse(rawData) };
  } catch {
    return { event, data: rawData };
  }
}

async function extractHttpErrorMessage(response: Response): Promise<string> {
  try {
    const text = await response.text();
    if (!text) return `Máy chủ trả về lỗi (${response.status}).`;
    try {
      const parsed = JSON.parse(text) as { detail?: unknown; message?: unknown };
      if (typeof parsed.detail === 'string' && parsed.detail.trim()) return parsed.detail;
      if (typeof parsed.message === 'string' && parsed.message.trim()) return parsed.message;
    } catch {
      // Plain text response
    }
    return text.slice(0, 300);
  } catch {
    return `Máy chủ trả về lỗi (${response.status}).`;
  }
}

/**
 * Gửi POST bằng Fetch API có gắn Authorization Bearer và đọc phản hồi text/event-stream.
 * Hủy kết nối tự động qua AbortController khi Observable bị unsubscribe.
 */
export function observeSsePost(url: string, options: SsePostOptions): Observable<SseMessage> {
  return new Observable<SseMessage>((subscriber) => {
    const controller = new AbortController();

    const headers: Record<string, string> = {
      Accept: 'text/event-stream',
      ...(options.headers || {}),
    };
    if (options.contentType) {
      headers['Content-Type'] = options.contentType;
    }
    if (!headers['Authorization']) {
      const token =
        typeof localStorage !== 'undefined' ? localStorage.getItem(ACCESS_TOKEN_KEY) : null;
      if (token) {
        headers['Authorization'] = `Bearer ${token}`;
      }
    }

    const run = async (): Promise<void> => {
      let response: Response;
      try {
        response = await fetch(url, {
          method: 'POST',
          headers,
          body: options.body,
          signal: controller.signal,
        });
      } catch (err: unknown) {
        if (controller.signal.aborted || (err instanceof DOMException && err.name === 'AbortError')) {
          return;
        }
        subscriber.error(
          new SseFetchError(
            'Mất kết nối tới máy chủ AI. Dữ liệu của bạn vẫn được giữ nguyên để thử lại.',
            0,
            true,
          ),
        );
        return;
      }

      if (!response.ok) {
        const message = await extractHttpErrorMessage(response);
        if (!controller.signal.aborted) {
          subscriber.error(new SseFetchError(message, response.status, false));
        }
        return;
      }

      if (!response.body) {
        if (!controller.signal.aborted) {
          subscriber.error(
            new SseFetchError('Không đọc được luồng phản hồi từ máy chủ AI.', 0, true),
          );
        }
        return;
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder('utf-8');
      let buffer = '';
      let receivedTerminalEvent = false;

      const dispatchBlock = (block: string): boolean => {
        const msg = parseSseBlock(block);
        if (!msg) return false;

        if (msg.event === 'error') {
          receivedTerminalEvent = true;
          const payload = (msg.data && typeof msg.data === 'object' ? msg.data : {}) as {
            message?: string;
            code?: number;
          };
          subscriber.error(
            new SseFetchError(
              payload.message || 'Xử lý AI thất bại.',
              typeof payload.code === 'number' ? payload.code : 500,
              false,
            ),
          );
          return true;
        }

        if (msg.event === 'result') {
          receivedTerminalEvent = true;
          subscriber.next(msg);
          subscriber.complete();
          return true;
        }

        subscriber.next(msg);
        return false;
      };

      try {
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });
          const blocks = buffer.split(/\r?\n\r?\n/);
          buffer = blocks.pop() ?? '';

          for (const block of blocks) {
            if (!block.trim()) continue;
            if (dispatchBlock(block)) {
              await reader.cancel().catch(() => undefined);
              return;
            }
          }
        }

        buffer += decoder.decode();
        if (buffer.trim()) {
          if (dispatchBlock(buffer)) {
            return;
          }
        }

        if (!receivedTerminalEvent && !controller.signal.aborted) {
          subscriber.error(
            new SseFetchError(
              'Mất kết nối trong quá trình xử lý. Dữ liệu của bạn vẫn được giữ nguyên để thử lại.',
              0,
              true,
            ),
          );
          return;
        }

        if (!subscriber.closed) {
          subscriber.complete();
        }
      } catch (err: unknown) {
        if (controller.signal.aborted || (err instanceof DOMException && err.name === 'AbortError')) {
          return;
        }
        subscriber.error(
          new SseFetchError(
            'Mất kết nối trong quá trình xử lý. Dữ liệu của bạn vẫn được giữ nguyên để thử lại.',
            0,
            true,
          ),
        );
      } finally {
        reader.releaseLock();
      }
    };

    void run();

    return () => {
      controller.abort();
    };
  });
}
