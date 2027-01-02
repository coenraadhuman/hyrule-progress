// A made-up game for the page's tests: its own categories, nothing from a real one.
import type { Game } from '../core/game.ts';

export const fakeGame: Game = {
  id: 'fake',
  port: 'Fake Port',
  live: true,
  teleport: true,
  storage: 'fake.',
  layers: ['surface', 'below'],
  layerOf: (y) => (y < 0 ? 'below' : 'surface'),
  cats: [
    { key: 'gem', data: 'gems', icon: 'gem', group: 'finds', size: 20, on: true, phone: true },
    // with Hide Loot, an unopened crate looks like a gem (like an armor chest among the treasure chests)
    { key: 'crate', data: 'crates', icon: 'crate', group: 'finds', looksLike: 'gem' },
    { key: 'beacon', data: 'beacons', icon: 'beacon', group: 'places', on: true, find: true },
    { key: 'camp', data: 'camps', icon: 'camp', group: 'places', find: true },
    { key: 'beast', data: 'beasts', icon: 'beast', group: 'foes', track: false, note: 'pop.beast' },
    { key: 'well', data: 'wells', icon: 'well', group: 'services', track: false, service: true, added: 1 },
    { key: 'memory', data: 'memories', icon: 'memory', group: 'finds', finale: true, on: true },
  ],
  singular: ['gem', 'beast'],
  doneWords: ['gem', 'camp'],
  doneAs: { beacon: 'camp' },
  labelCats: { beacon: 2, camp: (o) => (o.kind === 'Town' ? 1 : 3) },
  dataPatterns: [[/^Stone (\d+)$/, 'data.stone']],
  routeColors: { Fire: '#ff0000' },
  qcats: ['main', 'side'],
  outfitQuests: true,
  towers: 'beacon',
  lit: { layer: 'below', cat: 'camp' },
  summary: (done, all) => [['sum.gems', done('gem'), all('gems')]],
};
