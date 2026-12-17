// A click on a marker: one alone opens its own popup, several drawn near it open one list (StackList.tsx).
import { Fragment, h } from 'preact';
import { distance } from '../coords.ts';
import { iconScale, pixelOf } from './view.ts';
import { type Item, itemRadius, stackLists } from './items.ts';
import { PlaceActions } from './PlaceActions.tsx';
import { openPopup } from './popup.ts';
import { StackList } from './StackList.tsx';
import { WithPicture } from './WithPicture.tsx';

const NEAR_PX = 16; // at scale 1
const LIST = { maxHeight: 360, minWidth: 220, className: 'stack-popup' };
const TIP_INSET = 7;

function single(m: Item) {
  const st = m.st;
  if (!st) return h(Fragment, null);
  if (st.pop) return h(Fragment, null, st.pop(), h(PlaceActions, { st }));
  return h('div', { class: 'pop' }, h(WithPicture, { src: st.image }, h('h3', null, st.name), st.body(), h(PlaceActions, { st })));
}

// every marker drawn near this one: it first, then the nearest
function nearby(m: Item): Item[] {
  const c = pixelOf(m.xy);
  const r = NEAR_PX * iconScale();
  const hits: [number, Item][] = [];
  for (const list of stackLists()) {
    for (const o of list) {
      const d = distance(pixelOf(o.xy), c);
      if (o.st && d <= r) hits.push([o === m ? -1 : d, o]);
    }
  }
  return hits.sort((a, b) => a[0] - b[0]).map((x) => x[1]);
}

const aboveOf = (m: Item) => itemRadius(m) - TIP_INSET;
// one marker's own popup (a place picked in the search: on its own even where others are drawn near it)
export const openItem = (m: Item): void => openPopup(m.xy, single(m), { above: aboveOf(m) });

export function stackClick(m: Item): void {
  const hits = nearby(m);
  if (hits.length < 2) openItem(m);
  else openPopup(m.xy, h(StackList, { ms: hits }), { above: aboveOf(m), ...LIST });
}
