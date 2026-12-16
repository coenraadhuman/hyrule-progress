// New versions: the app asks GitHub (server.Updates) when switched on; the page asks the app.
import { signal } from '@preact/signals';
import { getJSON, post } from './api.ts';
import { REMOTE } from './env.ts';
import { store } from './prefs.ts';

export const CHECK_AFTER_MS = 4000; // the app's own check runs in the background first
export const CHECK_EVERY_MS = 30 * 60 * 1000;
export interface UpdateInfo {
  enabled: boolean;
  newer?: boolean;
  current?: string;
  latest?: { version: string; url: string } | null;
  error?: string;
}
export const update = signal<UpdateInfo | null>(null);
export const skipped = signal(store.get<string | null>('updateSkip', null));

export async function checkUpdate(): Promise<void> {
  if (REMOTE) return;
  update.value = await getJSON<UpdateInfo>('/api/update').catch(() => update.value);
}
export async function setChecking(enabled: boolean): Promise<void> {
  update.value = await post<UpdateInfo>('/api/update', { enabled }).catch(() => update.value);
  setTimeout(checkUpdate, CHECK_AFTER_MS);
}
// hidden until a version newer than this one
export function skipUpdate(): void {
  const v = update.value?.latest?.version;
  if (!v) return;
  store.set('updateSkip', v);
  skipped.value = v;
}
export function watchUpdates(): void {
  if (REMOTE) return;
  setTimeout(checkUpdate, CHECK_AFTER_MS);
  setInterval(checkUpdate, CHECK_EVERY_MS);
}
