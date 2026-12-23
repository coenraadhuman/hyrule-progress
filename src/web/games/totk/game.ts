// Tears of the Kingdom's part of the page (core/game.ts says what each field is), built into its own game.js that
// the server sends when it is the game shown.
import type { Game } from '../../core/game.ts';

const SKY_Y = 750, DEPTHS_Y = -50;   // heights where the sky starts and the Depths end
const game: Game = {
  id: 'totk',
  port: 'TotK Recomp',
  live: false,
  storage: 'totkp.',
  layers: ['sky', 'surface', 'depths'],
  layerOf: (y) => (y >= SKY_Y ? 'sky' : y < DEPTHS_Y ? 'depths' : 'surface'),
  // key must match completion.CATEGORIES; data = map_data.json key; label t('cat.<key>'), group t('group.<group>'). `on`:
  // shown the first time (showing all ~2,000 markers at once is slow); the rest is a click away in the legend, or
  // "Show all". `phone`: the even smaller first set on phones and tablets opening the map over the network. `find`: a
  // place worth going to, which the search suggests by name.
  cats: [
    { key: 'shrine', data: 'shrines', icon: 'shrine', group: 'shrines', on: true, phone: true, find: true },
    { key: 'lightroot', data: 'lightroots', icon: 'lightroot', group: 'shrines', on: true, phone: true, find: true },
    { key: 'hidden_korok', data: 'hidden_koroks', icon: 'korok_hidden', group: 'shrines', size: 20 },
    { key: 'carry_korok', data: 'carry_koroks', icon: 'korok_carry', group: 'shrines', size: 22 },
    { key: 'cave', data: 'caves', icon: 'cave', group: 'places', on: true, phone: true, find: true },
    { key: 'bubbul', data: 'bubbuls', icon: 'bubbul', group: 'places', on: true, phone: true },
    { key: 'well', data: 'wells', icon: 'well', group: 'places', find: true },
    { key: 'chasm', data: 'chasms', icon: 'chasm', group: 'places', find: true },
    { key: 'location', data: 'locations', icon: 'location', group: 'places', find: true },
    { key: 'skyview_tower', data: 'skyview_towers', icon: 'skyview_tower', group: 'places', on: true, phone: true, added: 1, find: true },
    { key: 'great_fairy', data: 'great_fairies', icon: 'great_fairy', group: 'places', on: true, added: 1, find: true },
    { key: 'stable', data: 'stables', icon: 'stable', group: 'places', on: true, added: 1, find: true },
    { key: 'tech_lab', data: 'tech_labs', icon: 'tech_lab', group: 'places', on: true, added: 1, find: true },
    // Malanya brings back a horse that died: a place to go, nothing to complete
    { key: 'horse_god', data: 'horse_gods', icon: 'horse_god', group: 'places', on: true, track: false, note: 'pop.horse_god', added: 1, find: true },
    // the dragons on the surface map, where their routes start, with the routes they fly (build_mapdata: dragons.py)
    { key: 'dragon', data: 'dragons', icon: 'dragon', group: 'places', on: true, track: false, note: 'pop.dragon', added: 1 },
    // The same bosses as in the other game's table by chance: each game's table is its own (snoozed in habit-hooks)
    { key: 'hinox', data: 'hinoxes', icon: 'hinox', group: 'bosses' },
    { key: 'talus', data: 'taluses', icon: 'talus', group: 'bosses' },
    { key: 'molduga', data: 'moldugas', icon: 'molduga', group: 'bosses' },
    { key: 'flux_construct', data: 'flux_constructs', icon: 'flux_construct', group: 'bosses' },
    { key: 'frox', data: 'froxes', icon: 'frox', group: 'bosses' },
    { key: 'gleeok', data: 'gleeoks', icon: 'gleeok', group: 'bosses' },
    // Lynels come back after every Blood Moon, so the game keeps no lasting record: where they are, not tracked
    { key: 'lynel', data: 'lynels', icon: 'lynel', group: 'bosses', track: false, added: 1 },
    { key: 'sages_will', data: 'sages_wills', icon: 'sages_will', group: 'collectibles', on: true },
    { key: 'old_map', data: 'old_maps', icon: 'old_map', group: 'collectibles', on: true },
    { key: 'addison_sign', data: 'addison_signposts', icon: 'addison_sign', group: 'collectibles' },
    { key: 'schema_stone', data: 'schema_stones', icon: 'schema_stone', group: 'collectibles', on: true },
    { key: 'yiga_schematic', data: 'yiga_schematics', icon: 'yiga_schematic', group: 'collectibles', on: true },
    { key: 'dragon_tear', data: 'dragon_tears', icon: 'dragon_tear', group: 'collectibles', on: true, added: 1 },
    { key: 'armor_chest', data: 'armor_chests', icon: 'armor_chest', group: 'chests', on: true, looksLike: 'treasure_chest', added: 1 },
    // ~1,200 chests: off unless asked for
    { key: 'treasure_chest', data: 'treasure_chests', icon: 'treasure_chest', group: 'chests', size: 20, added: 1 },
    // places to use, not to find: nothing to track, never a ? in spoiler-free mode (the stables are Places: visited)
    { key: 'goddess_statue', data: 'goddess_statues', icon: 'goddess_statue', group: 'services', track: false, service: true, added: 1 },
    { key: 'cooking_pot', data: 'cooking_pots', icon: 'cooking_pot', group: 'services', size: 20, track: false, service: true, added: 1 },
  ],
  singular: ['hidden_korok', 'carry_korok', 'hinox', 'talus', 'molduga', 'flux_construct', 'frox', 'gleeok', 'sages_will',
    'old_map', 'addison_sign', 'lynel', 'armor_chest', 'treasure_chest'],
  doneWords: ['skyview_tower', 'great_fairy', 'armor_chest', 'treasure_chest', 'dragon_tear'],
  doneAs: {},
  // place names: locations by their kind (build_mapdata: the LocationArea category). Towns, temples and sky
  // archipelagos first; stables, Tech Labs, the big spots (Great Plateau, the Depths' mines and groves) and Skyview
  // Towers next; then shrines, lightroots and the middle spots; Bargainer Statues and Forge Constructs last. Device
  // Dispensers all have the same name, so none.
  labelCats: {
    skyview_tower: 2, stable: 2, tech_lab: 2, shrine: 3, lightroot: 3,
    location: (o) => (/^(City|Dungeon|SkyArchipelago)$/.test(o.kind ?? '') ? 1 : /^SpotBig/.test(o.kind ?? '') ? 2
      : /^SpotMiddle/.test(o.kind ?? '') ? 3 : o.kind === 'Marker' ? 4 : 0),
  },
  // names the map data has in English with a number in them (build_mapdata.py)
  dataPatterns: [[/^Old map \((\d+)\)$/, 'data.oldMap'], [/^Dragon's Tear (\d+)$/, 'data.dragonTear']],
  routeColors: { Electric: '#d6e34a', Fire: '#ef6a3a', Ice: '#7cc8f2', Light: '#f6e7a1' },
  qcats: ['main', 'side_adventure', 'side_quest', 'shrine'],
  towers: 'skyview_tower',
  outfitQuests: false,
  summary: (done, all) => [
    ['cat.shrine', done('shrine'), all('shrines')],
    ['cat.lightroot', done('lightroot'), all('lightroots')],
    ['cat.hidden_korok', done('hidden_korok'), all('hidden_koroks')],
    ['cat.carry_korok', done('carry_korok'), all('carry_koroks')],
    ['cat.skyview_tower', done('skyview_tower'), all('skyview_towers')],
    ['cat.dragon_tear', done('dragon_tear'), all('dragon_tears')],
  ],
};

globalThis.HYRULE_GAME = game;
