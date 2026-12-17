// Before anything else on the page (main.tsx imports it first): the app's words and the view settings it keeps, read
// once and at once, so the state starts from them (prefs.ts, state.ts).
import { HEADERS, readNow } from './api.ts';
import { REMOTE } from './env.ts';
import { GAME } from './game.ts';
import { setWords, type Words } from './i18n.ts';
import { createStore, setStore, store } from './prefs.ts';

setWords(readNow<Words>('/api/i18n', { lang: 'USen', locale: 'en-US', strings: {} }));
setStore(createStore({
  prefs: REMOTE ? {} : readNow<Record<string, unknown>>('/api/prefs', {}),
  prefix: REMOTE ? `${GAME.storage}phone.` : GAME.storage,
  remote: REMOTE,
  send: (body) => { fetch('/api/prefs', { method: 'POST', headers: HEADERS, body: JSON.stringify(body), keepalive: true }).catch(() => {}); },
  schedule: (run, ms) => {
    const timer = setTimeout(run, ms);
    return () => clearTimeout(timer);
  },
}));
addEventListener('pagehide', () => store.flush());
