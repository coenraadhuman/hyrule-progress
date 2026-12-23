// Which places the map names, and at what tier (the game's own, game.ts labelCats): only on their own layer, like the
// markers, and not where the towers haven't uncovered the map yet. Unfound as ? leaves them: a town's name on the
// game's map is no spoiler, and it turns only the markers into ?.
import { layerOfPlace, placesOf } from '../cats.ts';
import { type Cat, GAME } from '../game.ts';
import { beyondTowers } from '../reveal.ts';
import { data, layer } from '../state.ts';
import type { Pos } from '../types.ts';

export type Named = { at: Pos; name: string; tier: number };

export function namedPlaces(cat: Cat): Named[] {
  const tier = GAME.labelCats[cat.key];
  if (!tier) return [];
  return placesOf(data.value, cat).flatMap((o, i) => {
    const n = typeof tier === 'function' ? tier(o) : tier;
    const hiddenHere = layerOfPlace(o) !== layer.value || beyondTowers(cat.key, i, o);
    return n && o.display_name && !hiddenHere ? [{ at: o.position, name: o.display_name, tier: n }] : [];
  });
}
