import type { OutputEvent } from "./ir";

export type DuplexHandlers = {
  onEvent: (event: OutputEvent) => void;
  onStatus?: (status: string) => void;
};

export type DuplexOptions = {
  maxBufferedBytes?: number;
  reconnect?: boolean;
  maxReconnectDelayMs?: number;
};

export class DuplexClient {
  private ws: WebSocket | null = null;
  private seq = 0;
  private shouldReconnect = false;
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  private reconnectAttempt = 0;
  private manuallyClosed = false;
  private readonly maxBufferedBytes: number;
  private readonly reconnectEnabled: boolean;
  private readonly maxReconnectDelayMs: number;

  constructor(
    private url: string,
    private handlers: DuplexHandlers,
    options: DuplexOptions = {},
  ) {
    this.maxBufferedBytes = options.maxBufferedBytes ?? 512 * 1024;
    this.reconnectEnabled = options.reconnect ?? true;
    this.maxReconnectDelayMs = options.maxReconnectDelayMs ?? 20_000;
  }

  connect(): Promise<void> {
    this.manuallyClosed = false;
    this.shouldReconnect = this.reconnectEnabled;
    return this.open();
  }

  private open(): Promise<void> {
    return new Promise((resolve, reject) => {
      if (this.ws && (this.ws.readyState === WebSocket.OPEN || this.ws.readyState === WebSocket.CONNECTING)) {
        resolve();
        return;
      }
      let settled = false;
      const ws = new WebSocket(this.url);
      this.ws = ws;
      ws.onopen = () => {
        settled = true;
        this.reconnectAttempt = 0;
        this.handlers.onStatus?.("connected");
        resolve();
      };
      ws.onerror = () => {
        this.handlers.onStatus?.("error");
        if (!settled) {
          settled = true;
          reject(new Error("websocket connection failed"));
        }
      };
      ws.onclose = () => {
        this.handlers.onStatus?.("closed");
        if (!settled) {
          settled = true;
          reject(new Error("websocket closed before connection"));
        }
        if (this.shouldReconnect && !this.manuallyClosed) this.scheduleReconnect();
      };
      ws.onmessage = event => {
        try {
          this.handlers.onEvent(JSON.parse(String(event.data)) as OutputEvent);
        } catch {
          this.handlers.onStatus?.("protocol_error");
        }
      };
    });
  }

  private scheduleReconnect() {
    if (this.reconnectTimer || !this.shouldReconnect || this.manuallyClosed) return;
    const delay = Math.min(this.maxReconnectDelayMs, 500 * 2 ** Math.min(this.reconnectAttempt, 6));
    this.reconnectAttempt += 1;
    this.handlers.onStatus?.("reconnecting");
    this.reconnectTimer = setTimeout(() => {
      this.reconnectTimer = null;
      if (!this.shouldReconnect || this.manuallyClosed) return;
      this.open().catch(() => {
        // onclose schedules the next bounded retry.
      });
    }, delay);
  }

  send(modality: string, payload: unknown, metadata: Record<string, unknown> = {}): boolean {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) return false;
    if (this.ws.bufferedAmount > this.maxBufferedBytes) {
      this.handlers.onStatus?.("backpressure");
      return false;
    }
    this.ws.send(JSON.stringify({
      event: "input",
      modality,
      payload,
      source: "agent-client",
      sequence: ++this.seq,
      timestamp_ms: Date.now(),
      metadata,
    }));
    return true;
  }

  interrupt(reason = "user"): boolean {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) return false;
    this.ws.send(JSON.stringify({ event: "interrupt", reason }));
    return true;
  }

  close() {
    this.manuallyClosed = true;
    this.shouldReconnect = false;
    if (this.reconnectTimer) clearTimeout(this.reconnectTimer);
    this.reconnectTimer = null;
    if (this.ws) {
      if (this.ws.readyState === WebSocket.OPEN) {
        this.ws.send(JSON.stringify({ event: "close" }));
      }
      this.ws.close();
      this.ws = null;
    }
  }
}
