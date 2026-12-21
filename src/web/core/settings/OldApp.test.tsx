import { afterEach, beforeEach, expect, test } from 'bun:test';
import { fireEvent, render, screen, waitFor } from '@testing-library/preact';
import { asked, fakeApi } from '../../test/fake-api.ts';
import { setWords } from '../i18n.ts';
import { mine } from '../mine.ts';
import { loadOldApp, oldApp, oldAppMsg } from './oldapp.ts';
import { OldAppStep } from './OldApp.tsx';

const BOTW = { available: true, name: 'BotW Progress Map', folder: '/data/BotWProgressMap', found: true, markers: 3, settings: false };
const MARKER = { id: 'a', x: 1, y: null, z: 2, color: 'red', icon: 'star', title: 'a', note: '' };

beforeEach(() => {
  fakeApi({ '/api/oldapp': [200, BOTW] });
  oldApp.value = BOTW;
  oldAppMsg.value = '';
  mine.value = [];
});

afterEach(() => {
  setWords({ lang: 'USen', locale: 'en-US', strings: {} });
});

const importing = (markers: object[], settings: boolean) =>
  fakeApi({
    'POST /api/oldapp/import': [200, { ok: true, markers: markers.length, settings }],
    '/api/markers': [200, { markers }],
    '/api/oldapp': [200, BOTW],
    '/api/setup': [200, { job: { running: true, progress: 0.1 } }],
  });
const button = (id: string) => document.querySelector(`#${id}`) as HTMLButtonElement | null;

test('the step is not there without old apps to look for', () => {
  fakeApi({ '/api/oldapp': [200, { available: false }] });
  oldApp.value = { available: false };
  const { container } = render(<OldAppStep />);
  expect(container.innerHTML).toBe('');
});

test('at the first setup there is no step for an old app that can only give markers', () => {
  const { container } = render(<OldAppStep first />);
  expect(container.innerHTML).toBe('');
});

test('at the first setup the step offers to set the game up from the old app', async () => {
  fakeApi({ '/api/oldapp': [200, { ...BOTW, settings: true }] });
  render(<OldAppStep first />);

  await waitFor(() => expect(screen.getByText('oldapp.settings')).toBeTruthy());
});

test('at the first setup the step stays to say the game is being set up from the old app', async () => {
  importing([], true);
  oldApp.value = { ...BOTW, settings: true };
  render(<OldAppStep first />);

  fireEvent.click(button('oldapp-import') as HTMLButtonElement);

  await waitFor(() => expect(asked.filter((a) => a.url === '/api/oldapp').length).toBe(2));
  expect(screen.getByText('oldapp.importedSetup')).toBeTruthy();
});

test('the step names the old app whose settings it would take', () => {
  setWords({ lang: 'USen', locale: 'en-US', strings: { 'oldapp.settings': "From {name}'s settings" } });
  oldApp.value = { ...BOTW, settings: true };
  render(<OldAppStep />);

  expect(screen.getByText("From BotW Progress Map's settings")).toBeTruthy();
});

test('importing markers and settings says both', async () => {
  importing([MARKER, { ...MARKER, id: 'b' }], true);
  render(<OldAppStep />);

  fireEvent.click(button('oldapp-import') as HTMLButtonElement);

  await waitFor(() => expect(oldAppMsg.value).toBe('oldapp.imported.other oldapp.importedSetup'));
});

test('the step says where the old app is and what it kept', () => {
  render(<OldAppStep />);

  expect(screen.getByText('oldapp.title')).toBeTruthy();
  expect(screen.getByText('oldapp.found.other')).toBeTruthy();
  expect(button('oldapp-import')?.disabled).toBe(false);
  expect(button('oldapp-export')).toBeTruthy();
});

test('without the old app there is nothing to import, but the markers can still go to it', () => {
  oldApp.value = { ...BOTW, found: false, markers: 0 };
  fakeApi({ '/api/oldapp': [200, oldApp.value] });
  render(<OldAppStep />);

  expect(screen.getByText('oldapp.missing')).toBeTruthy();
  expect(button('oldapp-import')?.disabled).toBe(true);
  expect(button('oldapp-export')?.disabled).toBe(false);
});

test('an old app without markers has no export, and says when it brings the settings', () => {
  oldApp.value = { ...BOTW, name: 'TotK Progress Map', markers: null, settings: true };
  fakeApi({ '/api/oldapp': [200, oldApp.value] });
  render(<OldAppStep />);

  expect(screen.getByText('oldapp.foundSettings')).toBeTruthy();
  expect(screen.getByText('oldapp.settings')).toBeTruthy();
  expect(button('oldapp-export')).toBeNull();
});

test('importing adds the markers, shows them and says how many', async () => {
  importing([MARKER], false);
  render(<OldAppStep />);

  fireEvent.click(button('oldapp-import') as HTMLButtonElement);

  await waitFor(() => expect(oldAppMsg.value).toBe('oldapp.imported.other'));
  expect(mine.value).toEqual([MARKER]);
  expect(asked.map((a) => `${a.method} ${a.url}`).slice(-3)).toEqual(['POST /api/oldapp/import', 'GET /api/markers', 'GET /api/oldapp']);
});

test('importing the settings sets the game up and follows that', async () => {
  importing([], true);
  render(<OldAppStep />);

  fireEvent.click(button('oldapp-import') as HTMLButtonElement);

  await waitFor(() => expect(oldAppMsg.value).toBe('oldapp.importedSetup'));
  expect(asked.some((a) => a.url === '/api/setup')).toBe(true);
});

test('exporting gives the old app these markers and says how many', async () => {
  fakeApi({ 'POST /api/oldapp/export': [200, { ok: true, markers: 2 }], '/api/oldapp': [200, BOTW] });
  render(<OldAppStep />);

  fireEvent.click(button('oldapp-export') as HTMLButtonElement);

  await waitFor(() => expect(oldAppMsg.value).toBe('oldapp.exported.other'));
});

test('a refused import or export says why', async () => {
  fakeApi({ 'POST /api/oldapp/export': [400, { error: 'at most 2000 markers' }], '/api/oldapp': [200, BOTW] });
  render(<OldAppStep />);

  fireEvent.click(button('oldapp-export') as HTMLButtonElement);

  await waitFor(() => expect(screen.getByText('at most 2000 markers')).toBeTruthy());
});

test('the step asks the app about the old app when it appears', async () => {
  oldApp.value = { available: false };
  fakeApi({ '/api/oldapp': [200, BOTW] });

  render(<OldAppStep />);

  await waitFor(() => expect(screen.getByText('oldapp.title')).toBeTruthy());
});

test('the status is loaded from the app, and nothing when it can not be', async () => {
  fakeApi({ '/api/oldapp': [200, BOTW] });
  await loadOldApp();
  expect(oldApp.value).toEqual(BOTW);

  fakeApi({ '/api/oldapp': [403, { error: 'not available on other devices' }] });
  await loadOldApp();
  expect(oldApp.value).toEqual({ available: false });
});
