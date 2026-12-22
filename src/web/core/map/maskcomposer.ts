// In a worker the masks no longer hold the map still for 0.2 s; without workers or OffscreenCanvas, on the page.
import { MaskPainter } from './maskpaint.ts';
import { type MaskComposer, WorkerComposer } from './workercomposer.ts';

const WORKER_SCRIPT = '/mask-worker.js';

function canvasOf(width: number, height: number): HTMLCanvasElement {
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  return canvas;
}

function inBrowser(): MaskComposer {
  const page = new MaskPainter(canvasOf);
  if (typeof Worker === 'undefined' || typeof OffscreenCanvas === 'undefined') return page;
  return new WorkerComposer(new Worker(WORKER_SCRIPT), page);
}

let shared: MaskComposer | null = null;
export const maskComposer = (): MaskComposer => (shared ??= inBrowser());
