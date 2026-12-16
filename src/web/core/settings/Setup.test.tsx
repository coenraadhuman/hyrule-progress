import { afterEach, beforeEach, describe, expect, spyOn, test } from 'bun:test';
import { fireEvent, render, screen, waitFor } from '@testing-library/preact';
import { asked, fakeApi } from '../../test/fake-api.ts';
import { setWords } from '../i18n.ts';
import { lan } from '../lan.ts';
import { gameInfo, gameMsg, liveOn } from '../live.ts';
import { page } from '../page.ts';
import { bye } from '../state.ts';
import { update } from '../update.ts';
import { firstRun, info, job, selected, setupError, setupOpen } from './setup.ts';
import { Bye, Setup } from './Setup.tsx';

const FOUND = [{ path: '/one', ok: true, exe: true, slots: 2, game: true }, { path: '/two', slots: 0 }];
const STATE = {
  ready: true, data_dir: '/data <dir>', portable: true, version: '1.0.0', install: FOUND[0], candidates: FOUND,
  lang: { options: [['USen', 'English'], ['EUnl', 'Nederlands']], setting: 'auto', game: 'USen', effective: 'USen' },
  games: [{ id: 'a', name: 'Game A', set_up: true, shown: true }, { id: 'b', name: 'Game B', set_up: false, shown: false }],
  job: { running: false, progress: 1 },
};
let reloads: ReturnType<typeof spyOn>;

beforeEach(() => {
  reloads = spyOn(page, 'reload').mockImplementation(() => {});
  setupOpen.value = true;
  firstRun.value = false;
  info.value = STATE as never;
  selected.value = FOUND[0];
  job.value = null;
  setupError.value = '';
  lan.value = { enabled: false };
  update.value = null;
});
afterEach(() => {
  reloads.mockRestore();
});

describe('the dialog', () => {
  test('is not there while closed', () => {
    setupOpen.value = false;
    const { container } = render(<Setup />);
    expect(container.innerHTML).toBe('');
  });

  test('lists the folders found, with what is in each, and picks one with a click', () => {
    render(<Setup />);

    expect(screen.getByText('/one').closest('button')?.classList.contains('sel')).toBe(true);
    expect(screen.getByText('badge.noSaves')).toBeTruthy();
    fireEvent.click(screen.getByText('/two'));
    expect(selected.value?.path).toBe('/two');
    expect((document.querySelector('#setup-go') as HTMLButtonElement).disabled).toBe(true);
  });

  test("says where the data is kept, its folder's name shown as it is", () => {
    setWords({ lang: 'USen', locale: 'en-US', strings: { 'setup.dataNote': 'Kept in {dir}' } });
    render(<Setup />);

    expect(document.querySelector('#data-dir')?.textContent).toBe('/data <dir>');
    setWords({ lang: 'USen', locale: 'en-US', strings: {} });
  });

  test('shows the job, and Retry after it failed', () => {
    job.value = { running: true, progress: 0.4, message: 'Working' };
    setupError.value = 'broke';
    render(<Setup />);

    expect((document.querySelector('#job-bar') as HTMLElement).style.width).toBe('40%');
    expect(screen.getByText('Working')).toBeTruthy();
    expect(screen.getByText('setup.retry')).toBeTruthy();
  });

  test('at the first setup has no Close, no live position and no phone step', () => {
    firstRun.value = true;
    render(<Setup />);

    expect(document.querySelector('#setup-close')).toBeNull();
    expect(document.querySelector('#live-step')).toBeNull();
    expect(document.querySelector('#lan-step')).toBeNull();
    expect(document.querySelector('#rebuild-row')).toBeNull();
  });
});

describe('the steps', () => {
  test('show the other game, and reload with it', async () => {
    fakeApi({ '/api/games/show': [200, { ok: true }] });
    render(<Setup />);

    fireEvent.change(document.querySelector('#game-sel') as HTMLSelectElement, { target: { value: 'b' } });

    await waitFor(() => expect(reloads).toHaveBeenCalled());
    expect(asked[0].body).toEqual({ id: 'b' });
  });

  test('change the language, and say why one could not be', async () => {
    fakeApi({ '/api/lang': [400, { error: 'unknown language' }] });
    render(<Setup />);

    fireEvent.change(document.querySelector('#lang-sel') as HTMLSelectElement, { target: { value: 'EUnl' } });

    await waitFor(() => expect(screen.getByText('unknown language')).toBeTruthy());
  });

  test('switch live position, and say which game Play starts', () => {
    gameInfo.value = { exe: '/games/port' };
    gameMsg.value = '';
    render(<Setup />);

    fireEvent.click(document.querySelector('#live-on') as HTMLInputElement);

    expect(liveOn.value).toBe(false);
    expect(screen.getByText('game.exe')).toBeTruthy();
    liveOn.value = true;
  });

  test('show the address for phones while it is on', () => {
    lan.value = { enabled: true, url: 'http://made.up:1', qr: '<svg id="qr"></svg>' };
    render(<Setup />);

    expect(screen.getByText('http://made.up:1')).toBeTruthy();
    expect(document.querySelector('#qr')).toBeTruthy();
  });

  test('say whether a newer version is out', () => {
    update.value = { enabled: true, newer: true, current: '1.0.0', latest: { version: '2.0.0', url: 'u' } };
    render(<Setup />);

    expect(document.querySelector('#update-msg')?.textContent).toBe('update.available update.current');
  });
});

describe('quitting', () => {
  test('stops the app and says so', async () => {
    fakeApi({ '/api/quit': [200, { ok: true }] });
    render(<><Setup /><Bye /></>);

    fireEvent.click(screen.getByText('quit'));

    await waitFor(() => expect(bye.value).toBe(true));
    expect(screen.getByText('bye.title')).toBeTruthy();
  });
});
