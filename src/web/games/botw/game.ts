// Breath of the Wild's part of the page (core/game.ts says what each field is), built into its own game.js that
// the server sends when it is the game shown.
import type { Game } from '../../core/game.ts';

// a location's name tier by its kind (build_mapdata.place_kind): from which zoom it shows
const PLACE_TIERS: Record<string, number> = { Village: 1, Castle: 1, Hatago: 2, Labo: 2, CheckPoint: 2, StartPoint: 2, Spot: 3, Detail: 4 };

const game: Game = {
  id: 'botw',
  port: 'Savage Wind',   // the PC port, as the setup page's badge names it
  live: true,            // Savage Wind's control port: live position, Play and teleport
  storage: 'botwp.',     // the browser's own copy of the view settings (a phone keeps its own)
  layers: ['surface'],   // BotW's Hyrule is one map (shrine interiors aren't on it)
  layerOf: () => 'surface',
  // key must match savefile.CATEGORIES; data = map_data.json key; label t('cat.<key>'), group t('group.<group>'). `on`:
  // shown the first time (all ~2,500 markers at once are slow); the rest is a click away in the legend, or "Show all".
  // `phone`: the even smaller first set on phones and tablets opening the map over the network. `find`: a place worth
  // going to, which the search suggests by name.
  cats: [
    { key: 'korok', data: 'koroks', icon: 'korok', group: 'collectibles', size: 20, on: true },
    { key: 'shrine', data: 'shrines', icon: 'shrine', group: 'collectibles', on: true, phone: true, find: true },
    { key: 'tower', data: 'towers', icon: 'tower', group: 'places', on: true, phone: true, find: true },
    { key: 'divine_beast', data: 'divine_beasts', icon: 'divine_beast', group: 'places', on: true, phone: true, find: true },
    { key: 'great_fairy', data: 'great_fairies', icon: 'great_fairy', group: 'places', on: true, find: true },
    { key: 'location', data: 'locations', icon: 'location', group: 'places', find: true },
    { key: 'stable', data: 'stables', icon: 'stable', group: 'places', on: true, find: true },
    { key: 'tech_lab', data: 'tech_labs', icon: 'tech_lab', group: 'places', on: true, find: true },
    // Malanya brings back a horse that died: a place to go, nothing to complete
    { key: 'horse_god', data: 'horse_gods', icon: 'horse_god', group: 'places', on: true, track: false, note: 'pop.horse_god', find: true },
    // Farosh, Dinraal and Naydra where they rise, with the routes they fly (build_mapdata.dragons)
    { key: 'dragon', data: 'dragons', icon: 'dragon', group: 'places', on: true, track: false, note: 'pop.dragon' },
    // the 13th memory (`last`) is the one the twelve lead to: shown once they're all recalled, like in the game
    { key: 'memory', data: 'memories', icon: 'memory', group: 'memories', on: true, finale: true },
    { key: 'zora_monument', data: 'zora_monuments', icon: 'zora_monument', group: 'memories' },
    // The same bosses as in the other game's table by chance: each game's table is its own (snoozed in habit-hooks)
    { key: 'hinox', data: 'hinoxes', icon: 'hinox', group: 'bosses' },
    { key: 'talus', data: 'taluses', icon: 'talus', group: 'bosses' },
    { key: 'molduga', data: 'moldugas', icon: 'molduga', group: 'bosses' },
    // Lynels come back after every Blood Moon, so the game keeps no lasting record: where they are, not tracked
    { key: 'lynel', data: 'lynels', icon: 'lynel', group: 'bosses', track: false },
    { key: 'armor_chest', data: 'armor_chests', icon: 'armor_chest', group: 'chests', on: true },
    // ~1,300 chests: off unless asked for
    { key: 'treasure_chest', data: 'treasure_chests', icon: 'treasure_chest', group: 'chests', size: 20 },
    // places to use, not to find: nothing to track, never a ? in spoiler-free mode (the stables are Places: discovered)
    { key: 'goddess_statue', data: 'goddess_statues', icon: 'goddess_statue', group: 'services', track: false, service: true },
    { key: 'cooking_pot', data: 'cooking_pots', icon: 'cooking_pot', group: 'services', size: 20, track: false, service: true },
  ],
  // one of a kind, for names of markers without one of their own (Korok seed: Lift the rock, ...): t('one.<key>')
  singular: ['korok', 'hinox', 'talus', 'molduga', 'lynel', 'armor_chest', 'treasure_chest', 'memory', 'zora_monument'],
  // what "done" means, per layer: t('done.<key>.yes' / '.no') (default: Done / Not yet); `doneAs` borrows another's
  doneWords: ['korok', 'tower', 'divine_beast', 'location', 'great_fairy', 'hinox', 'talus', 'molduga', 'armor_chest',
    'treasure_chest', 'memory', 'zora_monument'],
  doneAs: { tech_lab: 'location', stable: 'location' },
  // place names (tier n shows from the page's LABEL_ZOOM[n - 1]): locations by their kind (build_mapdata.place_kind),
  // plus shrines, towers and Divine Beasts
  labelCats: {
    divine_beast: 1, tower: 2, stable: 2, tech_lab: 2, shrine: 3,
    location: (o) => (PLACE_TIERS[o.kind ?? ''] ?? 0),
  },
  // a dragon's route colour, by the kind in its actor's name (Enemy_Dragon_Fire)
  routeColors: { Electric: '#d6e34a', Fire: '#ef6a3a', Ice: '#7cc8f2' },
  qcats: ['main', 'side_quest', 'shrine'],
  outfitQuests: true,   // the DLC's EX treasure quests are named after the outfit piece they lead to
  // [label's key, done, of how many] for the summary at the top of the map tab
  summary: (done, all) => [
    ['sum.korokSeeds', done('korok'), all('koroks') || 900],
    ['sum.shrines', done('shrine'), all('shrines') || 120],
    ['sum.towers', done('tower'), all('towers') || 15],
    ['sum.beasts', done('divine_beast'), all('divine_beasts') || 4],
  ],
};

globalThis.HYRULE_GAME = game;
