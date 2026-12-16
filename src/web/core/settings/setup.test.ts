import { afterEach, beforeEach, describe, expect, spyOn, test } from 'bun:test';
import { asked, fakeApi } from '../../test/fake-api.ts';
import { page } from '../page.ts';
import { status } from '../state.ts';
import { apply, firstRun, info, job, onJob, openSetup, rebuild, scanError, selected, setupError, setupOpen, showJob, watchJob } from './setup.ts';

const FOLDER = { path: '/made/up', ok: true };
const ready = { ready: true, data_dir: '/data', version: '1.0.0', install: FOLDER, candidates: [], job: { running: false, progress: 1 } };
let reloads: ReturnType<typeof spyOn>;
class Socket {
  static OPEN = 1;
  readyState = 0;
  onclose = () => {};
}

beforeEach(() => {
  reloads = spyOn(page, 'reload').mockImplementation(() => {});
  globalThis.WebSocket = Socket as unknown as typeof WebSocket;
});
afterEach(() => {
  reloads.mockRestore();
});

describe('opening', () => {
  test('looks for game folders and picks the one set up', async () => {
    fakeApi({ '/api/setup?scan=1': [200, ready] });

    await openSetup(false);

    expect([setupOpen.value, firstRun.value, selected.value?.path, info.value?.version]).toEqual([true, false, '/made/up', '1.0.0']);
    expect(asked.map((a) => a.url)).toContain('/api/lan');
  });

  test('picks the first one found when none is set up, and says why it could not look', async () => {
    fakeApi({ '/api/setup?scan=1': [200, { ...ready, ready: false, install: null, candidates: [{ path: '/found' }] }] });
    await openSetup(true);
    expect(selected.value?.path).toBe('/found');

    fakeApi({});
    await openSetup(true);
    expect(scanError.value).toBe('not found');
  });

  test('watches a job already running', async () => {
    fakeApi({ '/api/setup?scan=1': [200, { ...ready, job: { running: true, progress: 0.5 } }], '/api/setup': [200, { ...ready, job: { running: true, progress: 0.5 } }] });

    await openSetup(false);
    await Bun.sleep(0);

    expect(job.value?.progress).toBe(0.5);
  });
});

describe('setting up', () => {
  test('starts the job with the folder chosen', async () => {
    fakeApi({ '/api/setup/apply': [200, { ok: true }], '/api/setup': [200, { ...ready, job: { running: true, progress: 0 } }] });
    firstRun.value = true;
    selected.value = FOLDER;

    await apply();

    expect(asked[0]).toEqual({ url: '/api/setup/apply', method: 'POST', body: { path: '/made/up' } });
    expect(job.value?.running).toBe(true);
  });

  test('just closes Settings when the folder is the one already set up', async () => {
    fakeApi({ '/api/setup?scan=1': [200, ready] });
    await openSetup(false);

    await apply();

    expect(setupOpen.value).toBe(false);
  });

  test('does nothing without a folder, and says why a job could not start', async () => {
    fakeApi({ '/api/setup/rebuild': [409, { error: 'busy' }] });
    selected.value = null;
    await apply();
    expect(asked).toEqual([]);

    await rebuild();
    expect(setupError.value).toBe('busy');
  });
});

describe('the job', () => {
  test('reloads the page once it is done, later after a warning', async () => {
    showJob({ running: false, progress: 1, done: true, warning: 'some icons missing' });
    showJob({ running: false, progress: 1, done: true });
    await Bun.sleep(800);
    expect(reloads).toHaveBeenCalledTimes(1);
  });

  test('says why it failed', () => {
    showJob({ running: false, progress: 0.2, error: 'no files' });
    expect(setupError.value).toBe('no files');
  });

  test('pushed while watched, is shown', () => {
    fakeApi({ '/api/setup': [200, ready] });
    watchJob();

    onJob({ running: true, progress: 0.3 });

    expect(job.value?.progress).toBe(0.3);
  });

  test("a background update shows in the status line, and the page reloads when it's done", () => {
    onJob({ running: true, progress: 0.5, message: 'Updating', upgrade: true });
    expect(status.value.text).toBe('Updating 50%');

    onJob({ running: false, progress: 1, done: true, upgrade: true });
    expect(reloads).toHaveBeenCalledTimes(1);
  });
});
