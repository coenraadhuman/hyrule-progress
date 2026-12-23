// Hide Hints, a spoiler-free setting: nothing of how to get at a place. A chest's or shrine's hint and the dragon tip
// (PlaceDetails.tsx), a Korok's route (map/paths.ts); its puzzle's kind and where it starts, here.
import { objName } from './cats.ts';
import type { Cat } from './game.ts';
import { hideHints } from './state.ts';
import type { Place, Pos } from './types.ts';

export const placeName = (cat: Cat, o: Place): string => objName(cat, hideHints.value ? { ...o, type: undefined } : o);

export const puzzleStart = (o: Place): Pos | undefined =>
  hideHints.value ? undefined : (o.path?.start ?? o.path?.flowers?.[0].position);
