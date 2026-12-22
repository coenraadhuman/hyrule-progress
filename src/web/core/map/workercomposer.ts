import type { Laid } from './maskpaint.ts';

export interface MaskComposer {
  lay(urls: string[]): Promise<Laid>;
}

export interface Asked {
  ask: number;
  urls: string[];
}

export interface Port {
  postMessage(message: Asked): void;
  addEventListener(type: 'message' | 'error', listener: (e: { data?: unknown }) => void): void;
}

export class WorkerComposer implements MaskComposer {
  private waiting = new Map<number, { urls: string[]; done: (laid: Laid) => void }>();
  private asked = 0;
  private broken = false;

  constructor(
    private worker: Port,
    private page: MaskComposer,
  ) {
    worker.addEventListener('message', (e) => this.answered(e.data as Asked & Laid));
    worker.addEventListener('error', () => this.fail());
  }

  lay(urls: string[]): Promise<Laid> {
    if (this.broken) return this.page.lay(urls);
    return new Promise((done) => {
      const ask = ++this.asked;
      this.waiting.set(ask, { urls, done });
      this.worker.postMessage({ ask, urls });
    });
  }

  private answered({ ask, ...laid }: Asked & Laid): void {
    this.waiting.get(ask)?.done(laid);
    this.waiting.delete(ask);
  }

  private fail(): void {
    this.broken = true;
    for (const { urls, done } of this.waiting.values()) void this.page.lay(urls).then(done);
    this.waiting.clear();
  }
}
