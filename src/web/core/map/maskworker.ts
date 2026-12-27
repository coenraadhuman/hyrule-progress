// Lays the masks or the light off the page's thread, and hands them over without copying (mask-worker.js).
import { MaskPainter } from './maskpaint.ts';
import { type Asked, run } from './workercomposer.ts';

const painter = new MaskPainter((width, height) => new OffscreenCanvas(width, height));

self.addEventListener('message', async (e: MessageEvent<Asked>) => {
  const laid = await run(painter, e.data);
  const image = laid.image && (laid.image as OffscreenCanvas).transferToImageBitmap();
  const handed: Transferable[] = [...(image ? [image] : []), ...(laid.alpha ? [laid.alpha.buffer] : [])];
  self.postMessage({ ask: e.data.ask, ...laid, image }, { transfer: handed });
});
