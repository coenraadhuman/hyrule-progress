// A short note at the top of the map (ui/Toast.tsx), gone after a while.
import { toastText } from './state.ts';

export const TOAST_MS = 8000;
let timer: ReturnType<typeof setTimeout> | undefined;
export function toast(msg: string): void {
  toastText.value = msg;
  clearTimeout(timer);
  timer = setTimeout(() => {
    toastText.value = '';
  }, TOAST_MS);
}
