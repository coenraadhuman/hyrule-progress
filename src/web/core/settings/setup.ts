// The setup dialog (first run) and Settings: the game folder, building the map data from it (a job the app pushes),
// and the other settings, each in its own step (settings/*.tsx).
import { signal } from '@preact/signals';
import { getJSON, post } from '../api.ts';
import { tMsg } from '../i18n.ts';
import { loadLan } from '../lan.ts';
import { loadGame } from '../live.ts';
import { page } from '../page.ts';
import { connectPush, pushOpen } from '../push.ts';
import { status } from '../state.ts';
import { checkUpdate } from '../update.ts';

const READY_RELOAD_MS = 700;
const WARNING_RELOAD_MS = 2500; // time to read the warning
export interface Install {
  path: string;
  ok?: boolean;
  notes?: string[];
  exe?: boolean;
  game?: boolean;
  game_name?: string;
  slots?: number;
}
export interface Job {
  running: boolean;
  progress: number;
  message?: string;
  error?: string;
  warning?: string;
  done?: boolean;
  upgrade?: boolean;
}
export interface Lang {
  options: [string, string][];
  setting: string;
  game: string;
  effective: string;
}
export interface GameChoice {
  id: string;
  name: string;
  set_up: boolean;
  shown: boolean;
}
export interface SetupState {
  ready: boolean;
  data_dir: string;
  portable?: boolean;
  version: string;
  install?: Install | null;
  candidates?: Install[];
  lang?: Lang;
  games?: GameChoice[];
  job: Job;
}

export const setupOpen = signal(false);
export const firstRun = signal(false);
export const info = signal<SetupState | null>(null); // as the app last said (null: still looking)
export const scanError = signal('');
export const selected = signal<Install | null>(null);
export const job = signal<Job | null>(null); // the job shown, while one is watched or has just ended
export const setupError = signal('');
let watching = false;
let pushed = false;

export const current = (): string | null => (info.value?.ready && info.value.install ? info.value.install.path : null);

function resetDialog(first: boolean): void {
  firstRun.value = first;
  setupOpen.value = true;
  setupError.value = '';
  scanError.value = '';
  job.value = null;
  info.value = null;
}
function refreshOtherSteps(first: boolean): void {
  if (!first) {
    void loadGame();
    void loadLan();
  }
  void checkUpdate();
}
async function scanFolders(): Promise<void> {
  try {
    const st = await getJSON<SetupState>('/api/setup?scan=1');
    info.value = st;
    selected.value = st.install?.ok ? st.install : (st.candidates?.[0] ?? null);
    if (st.job.running) watchJob();
  } catch (e) {
    scanError.value = tMsg((e as Error).message);
  }
}
export async function openSetup(first: boolean): Promise<void> {
  resetDialog(first);
  refreshOtherSteps(first);
  await scanFolders();
}

// the dialog shows the job pushed (onJob) until it ends
export function watchJob(): void {
  watching = true;
  pushed = false;
  job.value = { running: true, progress: 0 };
  if (!pushOpen()) connectPush();
  // where it is now, in case it ended before this was called (the socket sends a job only when it changes)
  getJSON<SetupState>('/api/setup').then((st) => { if (watching && !pushed) showJob(st.job); }, () => {});
}
function showJob(j: Job): void {
  job.value = j;
  if (j.running) return;
  watching = false;
  if (j.error) setupError.value = tMsg(j.error);
  else if (j.done) setTimeout(page.reload, j.warning ? WARNING_RELOAD_MS : READY_RELOAD_MS);
}
let upgrading = false;
export function onJob(j: Job): void {
  if (watching) {
    pushed = true;
    showJob(j);
  }
  if (!j.upgrade) return; // a background update of the map data (e.g. first start after an app update)
  if (j.running) status.value = { text: `${tMsg(j.message ?? '')} ${Math.round(j.progress * 100)}%` };
  else if (upgrading && j.done) page.reload();
  upgrading = j.running;
}

async function start(url: string, body: unknown): Promise<void> {
  setupError.value = '';
  try {
    await post(url, body);
    watchJob();
  } catch (e) {
    setupError.value = tMsg((e as Error).message);
  }
}
// Rebuild: the whole setup again with the folder already set up (e.g. after the game files changed).
export const rebuild = (): Promise<void> => start('/api/setup/rebuild', {});
export async function apply(): Promise<void> {
  const folder = selected.value;
  if (!folder) return;
  // Settings with the same, already set up folder: nothing to rebuild, just close.
  if (!firstRun.value && folder.path === current()) {
    setupOpen.value = false;
    return;
  }
  await start('/api/setup/apply', { path: folder.path });
}
