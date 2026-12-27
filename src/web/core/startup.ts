import { getBuilt, getJSON } from './api.ts';
import { askMarkers, loadMine } from './mine.ts';
import { data, outfits, outfitStamp, quests, slot } from './state.ts';
import { applyProgress, applySlots, type Slots } from './sync.ts';
import type { MapData, Mine, OutfitSet, Progress, Quest } from './types.ts';

interface Asked {
  data: Promise<MapData>;
  quests: Promise<Quest[] | null>;
  outfits: Promise<{ sets: OutfitSet[]; built?: number } | null>;
  markers: Promise<Mine[]>;
  slots: Promise<Slots>;
  slot: string;
  progress: Promise<Progress>;
}

const quietUntilAwaited = <T>(answer: Promise<T>): Promise<T> => (answer.catch(() => {}), answer);

const progressOf = (shown: string) => getJSON<Progress>(`/api/progress?slot=${encodeURIComponent(shown)}`);

export function askData(): Asked {
  return {
    data: quietUntilAwaited(getBuilt<MapData>('/data/map_data.json')),
    quests: getBuilt<{ quests: Quest[] }>('/data/quests.json').then((r) => r.quests, () => null),
    outfits: getBuilt<{ sets: OutfitSet[]; built?: number }>('/data/outfits.json').catch(() => null),
    markers: askMarkers(),
    slots: quietUntilAwaited(getJSON<Slots>('/api/slots')),
    slot: slot.value,
    progress: quietUntilAwaited(progressOf(slot.value)),
  };
}

export async function applyData(asked: Asked): Promise<void> {
  data.value = await asked.data;
  quests.value = await asked.quests;
  const o = await asked.outfits;
  outfitStamp.value = o?.built ?? 0;
  outfits.value = o?.sets ?? null;
  await loadMine(asked.markers);
  applySlots(await asked.slots);
  applyProgress(await (slot.value === asked.slot ? asked.progress : progressOf(slot.value)));
}
