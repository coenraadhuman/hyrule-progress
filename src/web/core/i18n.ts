// The app's words, in the game text's language (Settings -> Language; follows the PC port by default): i18n/<code>.json
// over English (USen.json, the fallback), the game's own over the core's (/api/i18n, read once by boot.ts). Dates and
// times follow the computer's own format instead (its clock); on a phone on the network, the phone's.
import { GAME } from './game.ts';

type Strings = Record<string, unknown> & { server?: Record<string, string>; data?: Record<string, string> };
export interface Words {
  lang: string;
  locale: string;
  clock?: string | null;
  strings: Strings;
}
type Vars = Record<string, string | number>;

let words: Words = { lang: 'USen', locale: 'en-US', strings: {} };
let plural = new Intl.PluralRules('en-US');
let numbers = new Intl.NumberFormat('en-US'); // made once: toLocaleString makes one for every number

export function setWords(w: Words): void {
  words = w;
  plural = new Intl.PluralRules(w.locale);
  numbers = new Intl.NumberFormat(w.locale);
  document.documentElement.lang = w.locale;
}
export const clock = (): string | undefined => words.clock ?? undefined;
export const lang = (): string => words.lang;
export const num = (n: number): string => numbers.format(n);

const fill = (s: string, vars?: Vars) => (vars ? s.replace(/\{(\w+)\}/g, (m, k) => (k in vars ? String(vars[k]) : m)) : s);
// t('key', {n: 3}): the text for `key` with {n} filled in (the key itself while there is none). Values may hold
// markup (only from our own files): only Html (ui/Html.tsx) shows it as markup.
export function t(key: string, vars?: Vars): string {
  const s = words.strings[key];
  return fill(typeof s === 'string' ? s : key, vars);
}
// tn('badge.slots', 2): the plural form for that number (`key.one`, `key.few`, ... `key.other`)
export function tn(key: string, n: number, vars?: Vars): string {
  const k = `${key}.${plural.select(n)}`;
  return t(k in words.strings ? k : `${key}.other`, { n, ...vars });
}
export const layerName = (l: string): string => t(`layer.${l}`);

// Messages the server sends in English (setup notes, progress, errors): looked up by their English text.
const SERVER_PATTERNS: [RegExp, (m: RegExpExecArray) => string][] = [
  [/^Drawing the (\w+) map… (\d+)\/(\d+)$/, (m) => t('msg.drawing', { layer: layerName(m[1]), i: m[2], n: m[3] })],
  [/^Quest list not built: (.*)$/s, (m) => t('msg.noQuests', { error: m[1] })],
  [/^Could not open port (\d+) on ([^:]+): (.*)$/s, (m) => t('msg.port', { port: m[1], ip: m[2], error: m[3] })],
  [/^RuntimeError: (.*)$/s, (m) => tMsg(m[1])],
  [/^map data: /, () => tMsg('Finding shrines, Koroks and everything else in your game files…')],
  [/^outfits: /, () => tMsg('Finding every outfit and where to get it…')],
  [/^could not read slot (\d+): (.*)$/s, (m) => t('msg.slot', { n: m[1], error: m[2] })],
];

function lookUp(s: string, table: Record<string, string> | undefined, patterns: [RegExp, (m: RegExpExecArray) => string][]) {
  if (!s) return s;
  const known = table?.[s];
  if (typeof known === 'string') return known;
  for (const [rx, f] of patterns) {
    const m = rx.exec(s);
    if (m) return f(m);
  }
  return s;
}
export const tMsg = (s: string): string => lookUp(s, words.strings.server, SERVER_PATTERNS);
// Labels the map data has in English (Korok hints, fallback names, numbered names): see build_mapdata.py.
export const tData = (s: string): string =>
  lookUp(s, words.strings.data, (GAME.dataPatterns ?? []).map(([rx, key]) => [rx, (m) => t(key, { n: m[1] })]));
