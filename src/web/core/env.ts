// Where the page runs. Opened from another device on the network (Settings -> Open on your phone): a read-only view,
// as the app says (remote.ts).
import { readNow } from './api.ts';
import { remoteOf } from './remote.ts';

export const REMOTE = remoteOf(readNow<{ remote?: boolean } | null>('/api/ping', null), location.hostname);
// Inside the app's own window (appwindow.AppWindow.open opens /?app=1): closing the window quits, and it can shrink to the
// mini map.
export const IN_APP = new URLSearchParams(location.search).has('app');
