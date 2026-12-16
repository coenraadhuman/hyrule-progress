// Before anything else on the page (main.tsx imports it first): the app's words and the view settings it keeps, read
// once and at once, so the state starts from them (prefs.ts, state.ts).
import { HEADERS } from './api.ts';
import { REMOTE } from './env.ts';
import { GAME } from './game.ts';
import { setWords, type Words } from './i18n.ts';
import { createStore, setStore, store } from './prefs.ts';

// (a synchronous request: nothing can be drawn before these anyway, and they answer from this PC)
function readNow<T>(url: string, fallback: T): T {
  try {
    const x = new XMLHttpRequest();
    x.open('GET', url, false);
    x.send();
    if (x.status === 200) return (JSON.parse(x.responseText) as T) ?? fallback;
  } catch {
    // the app not answering: the page says so once it starts
  }
  return fallback;
}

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
