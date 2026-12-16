// Where the page runs. Opened from another device on the network (Settings -> Open on your phone): a read-only view.
export const REMOTE = !['localhost', '127.0.0.1', '[::1]'].includes(location.hostname);
// Inside the app's own window (server.run_window opens /?app=1): closing the window quits, and it can shrink to the
// mini map.
export const IN_APP = new URLSearchParams(location.search).has('app');
