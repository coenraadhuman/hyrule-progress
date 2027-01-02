// A game's part of the page (src/web/games/<id>/game.ts), built into its own game.js that the server sends for the
// shown game, before app.js: it sets HYRULE_GAME. Words are keys in i18n/, looked up when used, in the language of
// the game text.
import type { Place } from './types.ts';

export interface Cat {
  key: string; // as in savefile.CATEGORIES
  data: string; // its list in map_data.json
  icon: string;
  group: string; // t('group.<group>')
  size?: number; // px across at scale 1 (24)
  on?: boolean; // shown the first time
  phone?: boolean; // shown the first time on a phone (the network view)
  track?: false; // where they are, nothing to complete
  note?: string; // what a popup says instead of done / not yet, for track: false
  service?: true; // a place to use, never a ? in spoiler-free mode
  finale?: true; // its `last` one shows once all the others are done
  added?: number; // came in a later version: starts as a new user would see it
  find?: true; // a place worth going to: the search suggests it by name
  looksLike?: string; // with Hide Loot, an unopened one looks like this kind (an armor chest like any chest)
}

type LabelTier = number | ((o: Place) => number);
// [the label's key, how many done, of how many] for the map tab's summary
type SummaryRow = [string, number, number];

export interface Game {
  id: string;
  port: string; // the PC port, as the setup page's badge names it
  live: boolean; // the port says where Link is: live position and Play
  teleport: boolean; // and moves him: the Teleport buttons
  storage: string; // the browser's own copy of the view settings
  layers: string[];
  layerOf: (y: number) => string;
  cats: Cat[];
  singular: string[]; // t('one.<key>')
  doneWords: string[]; // t('done.<key>.yes' / '.no')
  doneAs: Record<string, string>; // borrows another's done words
  labelCats: Record<string, LabelTier>;
  dataPatterns?: [RegExp, string][];
  routeColors: Record<string, string>;
  qcats: string[];
  outfitQuests: boolean;
  towers?: string; // the category of the towers that uncover the map (reveal.ts)
  lit?: { layer: string; cat: string }; // a layer lit around the places of a category, as the Depths (reveal.ts)
  summary: (done: (key: string) => number, all: (data: string) => number) => SummaryRow[];
}

declare global {
  var HYRULE_GAME: Game;
}

export const GAME: Game = globalThis.HYRULE_GAME;
// what setup built from the shown game's files: per game, so the browser's cache keeps each game's own
export const ASSETS = `/assets/${GAME.id}`;
