// The page: its words and settings first (boot.ts), then the panel, what sits over the map and the dialogs, and once
// the app says it is set up, the map, its data and what the app pushes.
import './boot.ts';
import 'ol/ol.css';
import './style.css';
import { effect } from '@preact/signals';
import { render } from 'preact';
import { getJSON } from './api.ts';
import { IN_APP, REMOTE } from './env.ts';
import { loadGames } from './games.ts';
import { t, tMsg } from './i18n.ts';
import { COARSE_MEDIA, DRAWER_MEDIA, drawer, followLayout, followPointer, followSheet, SHEET_MEDIA, sheet, sheetFull } from './layout.ts';
import { loadGame, showLive, watchLive } from './live.ts';
import { startMap } from './map/index.ts';
import { keepMini } from './map/mini.ts';
import { loadMine } from './mine.ts';
import { Panel } from './panel/Panel.tsx';
import { connectPush, onPushed, watchChanges } from './push.ts';
import { Bye, Setup } from './settings/Setup.tsx';
import { onJob, openSetup, setupOpen } from './settings/setup.ts';
import { data, mini, outfits, outfitStamp, panelHidden, panelOpen, quests, slot, status, tab } from './state.ts';
import { applyProgress, applySlots, type Slots } from './sync.ts';
import { watchArrival } from './target.ts';
import { exposeForTests } from './testing.ts';
import type { MapData, OutfitSet, Progress, Quest } from './types.ts';
import { MapChrome } from './ui/MapChrome.tsx';
import { watchUpdates } from './update.ts';

const $ = (id: string) => document.getElementById(id) as HTMLElement;
followLayout(matchMedia(DRAWER_MEDIA));
followPointer(matchMedia(COARSE_MEDIA));
followSheet(matchMedia(SHEET_MEDIA));
render(<Panel />, $('panel'));
render(<MapChrome />, $('chrome'));
render(<><Setup /><Bye /></>, $('dialogs'));
// style.css shows the tab's sections, the open panel on a small screen and the mini map from the body's classes
effect(() => {
  const body = document.body.classList;
  body.toggle('tab-quests', tab.value === 'quests');
  body.toggle('tab-outfits', tab.value === 'outfits');
  body.toggle('panel-open', panelOpen.value);
  body.toggle('drawer', drawer.value);
  body.toggle('sheet', sheet.value);
  body.toggle('sheet-full', sheetFull.value);
  body.toggle('panel-hidden', !drawer.value && panelHidden.value);
  body.toggle('mini', mini.value);
});
window.addEventListener('keydown', (e) => { if (e.key === 'Escape') panelOpen.value = false; });

onPushed('slots', applySlots);
onPushed('progress', applyProgress);
onPushed('live', showLive);
onPushed('job', onJob);
onPushed<{ error: string }>('error', (m) => { status.value = { text: t('status.cannotRead', { error: tMsg(m.error) }), cls: 'err' }; });
onPushed('setup', () => {
  if (REMOTE || setupOpen.value) return;
  status.value = { text: t('status.setup') };
  void openSetup(true);
});

async function loadLists(): Promise<void> {
  quests.value = await getJSON<{ quests: Quest[] }>('/data/quests.json').then((r) => r.quests, () => null);
  const o = await getJSON<{ sets: OutfitSet[]; built?: number }>('/data/outfits.json').catch(() => null);
  outfitStamp.value = o?.built ?? 0;
  outfits.value = o?.sets ?? null;
}
async function waitForSetup(): Promise<void> {
  status.value = REMOTE ? { text: t('status.remoteNotSetUp'), cls: 'err' } : { text: t('status.setup') };
  if (!REMOTE) await openSetup(true);
}
async function loadProgress(): Promise<void> {
  applySlots(await getJSON<Slots>('/api/slots'));
  applyProgress(await getJSON<Progress>(`/api/progress?slot=${encodeURIComponent(slot.value)}`));
}
async function loadMap(): Promise<void> {
  await startMap();
  data.value = await getJSON<MapData>('/data/map_data.json');
  await loadLists();
  await loadMine();
  await loadProgress();
  if (IN_APP && !REMOTE) await keepMini();
}
// false: not set up yet (the setup dialog is open, or the phone says so)
async function load(): Promise<boolean> {
  const st = await getJSON<{ ready: boolean }>('/api/setup');
  if (!st.ready) {
    await waitForSetup();
    return false;
  }
  await loadMap();
  return true;
}

exposeForTests();
void loadGames();
load().then((ready) => {
  if (!ready) return;
  connectPush();
  watchChanges();
  watchLive();
  watchArrival();
  void loadGame();
  watchUpdates();
}, (e: Error) => {
  status.value = { text: t('status.error', { error: tMsg(e.message) }), cls: 'err' };
  connectPush();
});
