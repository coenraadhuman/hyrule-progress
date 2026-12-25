import { expect, test } from 'bun:test';

test('a request no test answers never leaves for the network: the made-up app says it is not there', async () => {
  const answer = await fetch('/assets/fake/tiles/reveal/surface/Tower01.png');

  expect(answer.status).toBe(503);
});
