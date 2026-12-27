import type { Ball } from '../depthsmask.ts';
import type { Laid } from './maskpaint.ts';

export interface MaskComposer {
  lay(urls: string[]): Promise<Laid>;
  light(balls: Ball[]): Promise<Laid>;
}

export type Job = { urls: string[] } | { balls: Ball[] };
export type Asked = Job & { ask: number };
export const run = (composer: MaskComposer, job: Job): Promise<Laid> =>
  'urls' in job ? composer.lay(job.urls) : composer.light(job.balls);

export interface Port {
  postMessage(message: Asked): void;
  addEventListener(type: 'message' | 'error', listener: (e: { data?: unknown }) => void): void;
}

export class WorkerComposer implements MaskComposer {
  private waiting = new Map<number, { job: Job; done: (laid: Laid) => void }>();
  private asked = 0;
  private broken = false;

  constructor(
    private worker: Port,
    private page: MaskComposer,
  ) {
    worker.addEventListener('message', (e) => this.answered(e.data as { ask: number } & Laid));
    worker.addEventListener('error', () => this.fail());
  }

  lay(urls: string[]): Promise<Laid> {
    return this.send({ urls });
  }

  light(balls: Ball[]): Promise<Laid> {
    return this.send({ balls });
  }

  private send(job: Job): Promise<Laid> {
    if (this.broken) return run(this.page, job);
    return new Promise((done) => {
      const ask = ++this.asked;
      this.waiting.set(ask, { job, done });
      this.worker.postMessage({ ask, ...job });
    });
  }

  private answered({ ask, ...laid }: { ask: number } & Laid): void {
    this.waiting.get(ask)?.done(laid);
    this.waiting.delete(ask);
  }

  private fail(): void {
    this.broken = true;
    for (const { job, done } of this.waiting.values()) void run(this.page, job).then(done);
    this.waiting.clear();
  }
}
