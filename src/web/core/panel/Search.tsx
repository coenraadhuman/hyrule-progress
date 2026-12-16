// The search under the filters. On the map tab: the places with that name in a list under it, one picked shown on the
// map. On the quests and outfits tabs: their lists filtered by it, once the typing stops (emptied when the tab changes).
import { useEffect, useState } from 'preact/hooks';
import { oneOf } from '../cats.ts';
import { commands } from '../commands.ts';
import { GAME } from '../game.ts';
import { layerName, t } from '../i18n.ts';
import { iconSrc } from '../icons.ts';
import { findPlaces, MIN_LETTERS, type PlaceHit } from '../places.ts';
import { search, tab } from '../state.ts';

const SEARCH_AFTER_MS = 150;
const PLACEHOLDER: Record<string, string> = { quests: 'search.quests', outfits: 'search.outfits' };

function useTyped(): [string, (s: string) => void] {
  const [text, setText] = useState(search.value);
  useEffect(() => setText(search.value), [search.value]);
  useEffect(() => {
    const timer = setTimeout(() => { search.value = text; }, SEARCH_AFTER_MS);
    return () => clearTimeout(timer);
  }, [text]);
  return [text, setText];
}

const kindOf = (h: PlaceHit) => (GAME.layers.length > 1 ? `${oneOf(h.cat)} · ${layerName(h.layer)}` : oneOf(h.cat));
function Hit({ h, on, pick }: { h: PlaceHit; on: boolean; pick: (h: PlaceHit) => void }) {
  // (mousedown kept from the box: it stays focused, so the list is still there for the click)
  return (
    <li>
      <button type="button" class={on ? 'hit on' : 'hit'} onMouseDown={(e) => e.preventDefault()} onClick={() => pick(h)}>
        <img src={iconSrc(h.cat.icon)} alt="" /><span class="name">{h.name}</span><span class="kind">{kindOf(h)}</span>
      </button>
    </li>
  );
}
function Hits({ hits, sel, pick }: { hits: PlaceHit[]; sel: number; pick: (h: PlaceHit) => void }) {
  if (!hits.length) return <div id="search-hits" class="search-hits empty">{t('search.none')}</div>;
  return <ul id="search-hits" class="search-hits" role="listbox">{hits.map((h, k) => <Hit key={`${h.cat.key}${h.i}`} h={h} on={k === sel} pick={pick} />)}</ul>;
}

interface KeyActions { step: (by: number) => void; pick: (h: PlaceHit) => void; close: () => void; }

// the list's choice: the arrow keys move it, Enter shows it (the first when none is chosen), Escape closes the list
const placeKeys = (hits: PlaceHit[], sel: number, act: KeyActions): Record<string, () => void> => ({
  ArrowDown: () => act.step(1), ArrowUp: () => act.step(-1), Escape: act.close,
  Enter: () => { if (hits.length) act.pick(hits[Math.max(sel, 0)]); },
});

const onlyThese = (keys: Record<string, () => void>) => (e: KeyboardEvent) => {
  const run = keys[e.key];
  if (!run) return;
  e.preventDefault();
  run();
};

function usePlaceKeys(hits: PlaceHit[], pick: (h: PlaceHit) => void, close: () => void) {
  const [sel, setSel] = useState(-1);
  useEffect(() => setSel(-1), [hits.length, hits[0]?.name]);
  const step = (by: number) => setSel((k) => Math.max(0, Math.min(hits.length - 1, k + by)));
  return { sel, onKeyDown: onlyThese(placeKeys(hits, sel, { step, pick, close })) };
}

// the typed text, whether its list is open, and what a pick does: show the place and empty the box
function useMapSearch() {
  const [text, setText] = useTyped();
  const [open, setOpen] = useState(false);
  const hits = open ? findPlaces(text) : [];
  const pick = (h: PlaceHit) => { commands.showPlace(h.cat.key, h.i); setText(''); };
  const type = (typed: string) => { setText(typed); setOpen(true); };
  const close = () => setOpen(false);
  const shown = open && text.trim().length >= MIN_LETTERS;
  return { text, hits, pick, type, close, shown, ...usePlaceKeys(hits, pick, close) };
}

function MapSearch() {
  const s = useMapSearch();
  return (
    <div class="search-box">
      <input id="search" type="search" autocomplete="off" placeholder={t('search.map')} value={s.text} aria-controls="search-hits"
        onInput={(e) => s.type(e.currentTarget.value)} onKeyDown={s.onKeyDown} onBlur={s.close} />
      {s.shown && <Hits hits={s.hits} sel={s.sel} pick={s.pick} />}
    </div>
  );
}

function ListSearch() {
  const [text, setText] = useTyped();
  return (
    <input id="search" type="search" autocomplete="off" placeholder={t(PLACEHOLDER[tab.value])} value={text}
      onInput={(e) => setText(e.currentTarget.value)} />
  );
}

export function Search() {
  return tab.value === 'map' ? <MapSearch /> : <ListSearch />;
}
