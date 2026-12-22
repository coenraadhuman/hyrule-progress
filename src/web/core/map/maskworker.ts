// Hands the page the laid masks and their alpha without copying them (transferred). Built into mask-worker.js.
import { MaskPainter } from './maskpaint.ts';
import type { Asked } from './workercomposer.ts';

const painter = new MaskPainter((width, height) => new OffscreenCanvas(width, height));

self.addEventListener('message', async (e: MessageEvent<Asked>) => {
  const { ask, urls } = e.data;
  const laid = await painter.lay(urls);
  const image = laid.image && (laid.image as OffscreenCanvas).transferToImageBitmap();
  const handed: Transferable[] = [...(image ? [image] : []), ...(laid.alpha ? [laid.alpha.buffer] : [])];
  self.postMessage({ ask, ...laid, image }, { transfer: handed });
});
