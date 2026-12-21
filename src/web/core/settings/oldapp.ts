import { signal } from '@preact/signals';
import { getJSON, post } from '../api.ts';
import { t, tMsg, tn } from '../i18n.ts';
import { loadMine } from '../mine.ts';
import { watchJob } from './setup.ts';

export interface OldApp {
  available: boolean; // looked for only in the installed app (not from source, not portable)
  name?: string;
  folder?: string;
  found?: boolean;
  markers?: number | null; // null: an old app without markers (TotK Progress Map)
  settings?: boolean; // an import also takes its settings (the game isn't set up here yet)
}
export const oldApp = signal<OldApp>({ available: false });
export const oldAppMsg = signal('');
export const oldAppError = signal('');

export async function loadOldApp(): Promise<void> {
  oldApp.value = await getJSON<OldApp>('/api/oldapp').catch(() => ({ available: false }));
}

async function move(path: string, done: (r: { markers: number; settings?: boolean }) => Promise<string>): Promise<void> {
  oldAppMsg.value = '';
  oldAppError.value = '';
  try {
    oldAppMsg.value = await done(await post<{ markers: number; settings?: boolean }>(path));
  } catch (e) {
    oldAppError.value = tMsg((e as Error).message);
  }
  await loadOldApp();
}

const name = (): string => oldApp.value.name ?? '';

export const importOldApp = (): Promise<void> =>
  move('/api/oldapp/import', async (r) => {
    await loadMine();
    const added = tn('oldapp.imported', r.markers, { name: name() });
    if (!r.settings) return added;
    watchJob(); // setting the game up from the old app's folder, then the page reloads
    const setUp = t('oldapp.importedSetup', { name: name() });
    return r.markers ? `${added} ${setUp}` : setUp;
  });

export const exportOldApp = (): Promise<void> =>
  move('/api/oldapp/export', async (r) => tn('oldapp.exported', r.markers, { name: name() }));
