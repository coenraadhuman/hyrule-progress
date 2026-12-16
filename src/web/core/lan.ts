// Open on your phone: the app also answers on the network (core/api/settings.py /api/lan), shown in Settings and
// the phone button's popup alike.
import { signal } from '@preact/signals';
import { getJSON, post } from './api.ts';
import { tMsg } from './i18n.ts';

export interface Lan {
  enabled: boolean;
  url?: string;
  qr?: string; // an SVG the app makes
  error?: string;
  markers?: boolean; // other devices can add and edit my markers
}
export const lan = signal<Lan>({ enabled: false });
export const lanBusy = signal(false);

const failed = (e: unknown): Lan => ({ ...lan.value, error: tMsg((e as Error).message) });
export async function loadLan(): Promise<void> {
  lan.value = await getJSON<Lan>('/api/lan').catch((e) => ({ enabled: false, error: tMsg((e as Error).message) }));
}
export async function setLan(enabled: boolean): Promise<void> {
  lanBusy.value = true;
  lan.value = await post<Lan>('/api/lan', { enabled }).catch((e) => ({ enabled: false, error: tMsg((e as Error).message) }));
  lanBusy.value = false;
}
export async function setLanMarkers(enabled: boolean): Promise<void> {
  lan.value = await post<Lan>('/api/lan/markers', { enabled }).catch(failed);
}
export const sharePop = signal(false); // the phone button's popup is open
