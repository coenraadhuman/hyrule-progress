import { expect, test } from 'bun:test';
import { answerAll as answer } from '../test/fake-api.ts';
import { lan, lanBusy, loadLan, setLan, setLanMarkers } from './lan.ts';


test('shows what the app says about the network view', async () => {
  answer(200, { enabled: true, url: 'http://made.up:1' });
  await loadLan();
  expect(lan.value.url).toBe('http://made.up:1');

  answer(500, { error: 'no network' });
  await loadLan();
  expect(lan.value).toEqual({ enabled: false, error: 'no network' });
});

test("is switched on or off, and says why it couldn't be", async () => {
  answer(200, { enabled: true });
  await setLan(true);
  expect([lan.value.enabled, lanBusy.value]).toEqual([true, false]);

  answer(500, { error: 'port taken' });
  await setLan(true);
  expect(lan.value).toEqual({ enabled: false, error: 'port taken' });
});

test("lets other devices change the markers, or keeps the setting and says why it couldn't", async () => {
  answer(200, { enabled: true, markers: true });
  await setLanMarkers(true);
  expect(lan.value.markers).toBe(true);

  answer(500, { error: 'refused' });
  await setLanMarkers(false);
  expect([lan.value.markers, lan.value.error]).toEqual([true, 'refused']);
});
