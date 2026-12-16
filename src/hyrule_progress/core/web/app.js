'use strict';

// The map library is bundled from package.json (docs/development.md): a source run without it says so.
if (typeof ol === 'undefined') throw new Error('vendor/ol.js is missing: run bun install, then bun run build:web');

// ---------- the app's own words ----------
// In the same language as the game text (Settings -> Language; follows the PC port by default). The server merges
// web/i18n/<code>.json over English (USen.json), the source and the fallback for anything missing, and the shown
// game's own words (games/<id>/web/i18n) over the core's.
const I18N = (() => {
  try {
    const x = new XMLHttpRequest();
    x.open('GET', '/api/i18n', false);
    x.send();
    if (x.status === 200) return JSON.parse(x.responseText);
  } catch {}
  return { lang: 'USen', locale: 'en-US', strings: {} };
})();
const LOCALE = I18N.locale || 'en-US';
const STR = I18N.strings || {};
const fill = (s, vars) => (vars ? s.replace(/\{(\w+)\}/g, (m, k) => (k in vars ? vars[k] : m)) : s);
// t('key', {n: 3}): the text for `key` with {n} filled in. Values may hold markup (only from our own files);
// callers escape what they fill in when the result goes into innerHTML.
const t = (key, vars) => fill(typeof STR[key] === 'string' ? STR[key] : key, vars);
// tn('badge.slots', 2): the plural form for that number (`key.one`, `key.few`, ... `key.other`)
const plural = new Intl.PluralRules(LOCALE);
const tn = (key, n, vars) => {
  const k = `${key}.${plural.select(n)}`;
  return t(k in STR ? k : `${key}.other`, { n, ...vars });
};
// Messages the server sends in English (setup notes, progress, errors): looked up by their English text.
const SERVER_PATTERNS = [
  [/^Drawing the (\w+) map… (\d+)\/(\d+)$/, m => t('msg.drawing', { layer: t('layer.' + m[1]), i: m[2], n: m[3] })],
  [/^Quest list not built: (.*)$/s, m => t('msg.noQuests', { error: m[1] })],
  [/^Could not open port (\d+) on ([^:]+): (.*)$/s, m => t('msg.port', { port: m[1], ip: m[2], error: m[3] })],
  [/^RuntimeError: (.*)$/s, m => tMsg(m[1])],
  [/^map data: /, () => tMsg('Finding shrines, Koroks and everything else in your game files…')],
  [/^outfits: /, () => tMsg('Finding every outfit and where to get it…')],
  [/^could not read slot (\d+): (.*)$/s, m => t('msg.slot', { n: m[1], error: m[2] })],
];
function tMsg(s) {
  if (!s) return s;
  const table = STR.server || {};
  if (typeof table[s] === 'string') return table[s];
  for (const [rx, f] of SERVER_PATTERNS) { const m = rx.exec(s); if (m) return f(m); }
  return s;
}
// Labels the map data has in English (Korok hints, fallback names, numbered names): see build_mapdata.py.
function tData(s) {
  if (!s) return s;
  const table = STR.data || {};
  if (typeof table[s] === 'string') return table[s];
  for (const [rx, key] of GAME.dataPatterns || []) { const m = rx.exec(s); if (m) return t(key, { n: m[1] }); }
  return s;
}
function applyI18n() {
  document.documentElement.lang = LOCALE;
  document.querySelectorAll('[data-i18n]').forEach(el => { el.textContent = t(el.dataset.i18n); });
  document.querySelectorAll('[data-i18n-html]').forEach(el => { el.innerHTML = t(el.dataset.i18nHtml); });
  for (const a of ['title', 'placeholder', 'aria-label']) {
    document.querySelectorAll(`[data-i18n-${a}]`).forEach(el => el.setAttribute(a, t(el.getAttribute(`data-i18n-${a}`))));
  }
}
applyI18n();
const layerName = l => t('layer.' + l);

// The shown game's map layers (games/<id>/web/game.js, loaded before this page), named in the game text's language.
// groupKey: the group's own key ('places'), group its name.
const CATS = GAME.cats.map(c => ({ ...c, label: t('cat.' + c.key), group: t('group.' + c.group), groupKey: c.group }));
// Not a marker layer, but switched on and off in the legend the same way (its key in state.off): place names
const NAMES = 'names';
const LEGEND = [...CATS, { key: NAMES, on: true, phone: true }];
const SIZE = 1500;

// View settings (legend, filters, layer, tab, ...) are kept by the app in config.json (/api/prefs), so they
// survive restarts and a port change, and are the same in the app window and the browser. Read once,
// synchronously, before the page sets itself up; localStorage is only a fallback.
// Opened from another device on the network (Settings -> Open on your phone): a read-only view.
const REMOTE = !['localhost', '127.0.0.1', '[::1]'].includes(location.hostname);
// Adding and editing your own markers: always on the PC; in the network view only when the PC allows it (Settings ->
// Open on your phone, from /api/ping in loadMine).
let MINE_EDIT = !REMOTE;
const PREFS = REMOTE ? {} : (() => {
  try {
    const x = new XMLHttpRequest();
    x.open('GET', '/api/prefs', false);
    x.send();
    return x.status === 200 ? JSON.parse(x.responseText) || {} : {};
  } catch { return {}; }
})();
let prefsTimer = null, prefsPending = {};
// A phone keeps its own settings in its browser, under their own names (never mixed with the PC's).
const LS = REMOTE ? GAME.storage + 'phone.' : GAME.storage;
const store = {
  get(k, d) {
    if (k in PREFS) return PREFS[k];
    try { const v = localStorage.getItem(LS + k); return v == null ? d : JSON.parse(v); } catch { return d; }
  },
  set(k, v) {
    PREFS[k] = v;
    try { localStorage.setItem(LS + k, JSON.stringify(v)); } catch {}
    if (REMOTE) return;   // a phone keeps its own view settings
    prefsPending[k] = v;
    clearTimeout(prefsTimer);
    prefsTimer = setTimeout(() => {
      const body = JSON.stringify(prefsPending);
      prefsPending = {};
      fetch('/api/prefs', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Hyrule-Progress': '1' }, body, keepalive: true })
        .catch(() => {});
    }, 300);
  },
  flush() {   // closing the window right after a click: send what's still waiting
    if (!Object.keys(prefsPending).length) return;
    clearTimeout(prefsTimer);
    const body = JSON.stringify(prefsPending);
    prefsPending = {};
    fetch('/api/prefs', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Hyrule-Progress': '1' }, body, keepalive: true })
      .catch(() => {});
  },
};
addEventListener('pagehide', () => store.flush());

const state = {
  data: null,
  progress: null,
  slot: store.get('slot', 'latest'),
  layer: GAME.layers.includes(store.get('layer')) ? store.get('layer') : 'surface',
  mode: store.get('mode', 'missing'),
  off: new Set(store.get('off', LEGEND.filter(c => !(REMOTE ? c.phone : c.on)).map(c => c.key))),
  known: new Set(store.get('known', LEGEND.filter(c => !c.added).map(c => c.key))),
  search: '',
  lastMtime: null,
  tab: store.get('tab', 'map'),
  qmode: store.get('qmode', 'active'),
  qtargets: store.get('qtargets', true),
  qstarts: store.get('qstarts', false),
  qsecrets: store.get('qsecrets', false),   // hidden quest goals: spoilers, off until asked for
  // Spoiler-free: everything not found yet is a plain "?" (no type, name or Korok route), see render()
  mystery: store.get('mystery', false),
  quests: null,      // definitions from /data/quests.json
  openQuest: null,
  omode: store.get('omode', 'missing'),
  outfits: null,     // definitions from /data/outfits.json
  openOutfit: null,
};
// Layers added after the legend was saved start the way a new user would see them (most are on, the
// ~1,200 treasure chests are off), instead of all showing because they aren't in the saved "off" list.
if (LEGEND.some(c => !state.known.has(c.key))) {
  for (const c of LEGEND) if (!state.known.has(c.key) && !(REMOTE ? c.phone : c.on)) state.off.add(c.key);
  store.set('off', [...state.off]);
  store.set('known', LEGEND.map(c => c.key));
}
const QCATS = GAME.qcats.map(k => [k, t('qcat.' + k)]);
const QSTATUS = Object.fromEntries(['active', 'available', 'queued', 'locked', 'done'].map(k => [k, t('qs.' + k)]));

const $ = s => document.querySelector(s);
const layerOf = y => GAME.layerOf(y);   // the game's map layer (surface, sky, depths) at a height
// " · Sky": which layer, in a popup, for a game with more than one
const layerNote = y => (GAME.layers.length > 1 ? ` · ${esc(layerName(layerOf(y)))}` : '');
// what setup built from the shown game's files (core/server.py asset_file): per game, so the browser's cache keeps
// each game's own tiles and icons
const ASSETS = `/assets/${GAME.id}`;
const fmtTime = s => { const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60); return h ? t('time.hm', { h, m }) : t('time.m', { m }); };
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
// A button per map layer (sky, surface, depths), for a game with more than one
if (GAME.layers.length > 1) $('#play-game').insertAdjacentHTML('beforebegin', GAME.layers.map(l =>
  `<button data-layer="${l}"><img src="/icons/${l}.svg" data-icon="${l}" alt=""><span>${esc(layerName(l))}</span></button>`).join(''));

// ---------- map ----------
// OpenLayers, bundled by bun from tools/ol_bundle.js into vendor/ol.js (the global `ol`). The map is a SIZE x SIZE
// square of map units: the game's x and z divided by 8 around its middle, north up (OpenLayers' y grows up, so a
// point's y is minus its row). Zooms here are powers of two of screen pixels per map unit (0: a pixel a unit, 3: 8
// pixels a unit), the view's resolution being map units per pixel: zoom = -log2(resolution).
const toXY = p => [SIZE / 2 + p.x / 8, -(SIZE / 2 + p.z / 8)];
const fromXY = c => ({ x: (c[0] - SIZE / 2) * 8, z: (-c[1] - SIZE / 2) * 8 });
const ZOOM_MIN = -1.5;
const resOf = z => 2 ** -z;
const BOUNDS = [0, -SIZE, SIZE, 0];
const PROJ = new ol.Projection({ code: 'hyrule', units: 'pixels', extent: BOUNDS });
// (made again once the tiles say how far in the map can zoom: setupBaseMaps)
const makeView = (maxZoom, center = [SIZE / 2, -SIZE / 2], resolution = resOf(ZOOM_MIN)) => new ol.View({
  projection: PROJ, center, resolution, maxResolution: resOf(ZOOM_MIN), minResolution: resOf(maxZoom),
  constrainResolution: false, enableRotation: false, extent: ol.buffer(BOUNDS, SIZE * 0.2), showFullExtent: true });
let view = makeView(3);
// Every tile on screen asked for at once, as the app serves them itself and quickly (OpenLayers' default is 16 at a
// time, more between frames: the map took a second longer to fill).
const MAX_TILES_LOADING = 128;
const map = new ol.Map({ target: 'map', view, controls: ol.defaultControls({ attribution: false, rotate: false }),
  interactions: ol.defaultInteractions({ altShiftDragRotate: false, pinchRotate: false }), maxTilesLoading: MAX_TILES_LOADING });
const mapEl = map.getTargetElement();
const getZoom = () => -Math.log2(view.getResolution());
const pixelOf = xy => map.getPixelFromCoordinate(xy);
const flyTo = (xy, z, seconds) => view.animate({ center: xy, resolution: resOf(z), duration: seconds * 1000 });
// What Leaflet called zoomend and dragstart / dragend: OpenLayers says moveend after every move and pointerdrag at
// every step of a drag.
const onZoomEnd = [], onDragStart = [], onDragEnd = [];
let endZoom = null, dragging = false;
map.on('moveend', () => {
  if (dragging) { dragging = false; onDragEnd.forEach(f => f()); }
  const z = getZoom();
  if (z !== endZoom) { endZoom = z; onZoomEnd.forEach(f => f(z)); }
});
map.on('pointerdrag', () => { if (!dragging) { dragging = true; onDragStart.forEach(f => f()); } });
const overlays = {};
// The game's own map tiles, cut at setup (maptiles.py): 12 x 10 tiles of 1000 world units (125 map units here), rows
// starting 125 units down (z -5000), at three detail levels: 300 px tiles, 840 px tiles and the game's own 3000 px
// tiles cut into 4 x 4 pieces of 750 px (maptiles.PIECES). One tile grid has a level for each: OpenLayers takes the
// next sharper level as soon as the one shown would be stretched (zDirection -1: 840 px from zoom 1.27, 3000 px from
// 2.75), and keeps the blurrier tiles on screen while the sharper ones load.
const TILE_PX = { '02': 300, '01': 840, '00': 750 };
const TILE_LEVELS = ['02', '01', '00'];   // blurriest first
const TILE_AREA = [0, -1375, SIZE, -125];
// The 3000 px level is sharp to zoom log2(3000 / 125) = 4.6; without it (tiles from an older version) the map stops at 3
const MAX_ZOOM = { withFinest: 5, without: 3 };
function gameTileLayer(name, meta) {
  const lods = TILE_LEVELS.filter(l => ((meta && meta.lods) || ['02', '01']).includes(l));
  const pieces = (meta && meta.pieces) || {};
  const span = lod => 125 / (pieces[lod] || 1);   // map units across one tile (or piece)
  const tileGrid = new ol.TileGrid({ origin: [0, TILE_AREA[3]], extent: TILE_AREA,
    resolutions: lods.map(l => span(l) / TILE_PX[l]), tileSizes: lods.map(l => TILE_PX[l]) });
  const source = new ol.TileImage({ projection: PROJ, tileGrid, zDirection: -1,
    // ?v=: a new URL after the tiles are redrawn, so the browser doesn't keep showing cached old tiles
    tileUrlFunction: ([z, x, y]) => `${ASSETS}/tiles/${name}/${lods[z]}/${x}-${y}.webp?v=${state.tileStamp}` });
  const layer = new ol.TileLayer({ source, preload: 1, visible: false, zIndex: 0 });
  layer.maxZoom = lods.includes('00') ? MAX_ZOOM.withFinest : MAX_ZOOM.without;
  return layer;
}
async function setupBaseMaps() {
  let meta = null;
  try { meta = await getJSON(`${ASSETS}/tiles/meta.json`); } catch {}
  state.tileStamp = meta ? (meta.built || meta.version || 1) : 1;
  // tiles drawn from the player's game files at setup; without them the map stays blank but markers still work
  for (const l of GAME.layers) { overlays[l] = gameTileLayer(l, meta); map.addLayer(overlays[l]); }
  view = makeView(overlays.surface.maxZoom, view.getCenter(), view.getResolution());
  map.setView(view);
  state.mapSource = meta ? 'game' : 'none';
  // Icons taken from the player's own game files (build_icons.py); the app's own SVGs otherwise.
  try {
    const m = await getJSON(`${ASSETS}/gameicons/meta.json`);
    state.gameIcons = new Set(m.icons);
    state.iconStamp = m.built || 0;   // new URL after a rebuild, so the browser doesn't keep old cached icons
  } catch {}
  document.querySelectorAll('#layers img[data-icon]').forEach(img => { img.src = iconSrc(img.dataset.icon); });
  await buildSprites();
}
const iconSrc = name => (state.gameIcons && state.gameIcons.has(name)
  ? `${ASSETS}/gameicons/${name}.png?v=${state.iconStamp}` : `/icons/${name}.svg`);
view.fit(BOUNDS);
// the markers' size at this zoom: -1.5 (whole map) .. 5 (3 with tiles from an older version); also --s for the HTML ones
const scaleAt = z => (z <= -1 ? 0.5 : z <= 0 ? 0.65 : z <= 1 ? 0.85 : z <= 2 ? 1 : 1.15);
const iconScale = () => scaleAt(getZoom());
const FONT = getComputedStyle(document.body).fontFamily;

// ---------- place names ----------
// Text on the map, like the game's own map: the big places from mid zoom, the rest as you zoom in (tier n shows from
// LABEL_ZOOM[n - 1] on): which places and at what tier, the game's own (game.js labelCats).
const LABEL_ZOOM = [-0.75, 0.5, 1.5, 2.5];
const LABEL_CATS = GAME.labelCats;
// The game map's names for regions, lakes, mountains and forests (build_mapdata.region_names), by the game's ShowLevel:
// [from, below] this map's zoom. The 8 regions only on the zoomed-out map, like the game; they win over other names
// there (rank 0), the rest give way to the place names (rank 5).
const REGION_ZOOM = { 1: [-Infinity, 0.5], 2: [-0.75, 1.5], 4: [0.5, Infinity], 8: [1.5, Infinity] };
// How each kind of name looks: [weight, size in px at --s 1 (size + grow * --s), colour, italic].
const LABEL_LOOK = {
  t1: [700, 11, 3, '#fff6dd'], t2: [600, 10, 2, '#f6efdc'], t3: [600, 9, 2, '#f6efdc'], t4: [500, 9, 2, '#e2dccb'],
  r1: [700, 17, 0, '#f3dfa8'], r2: [600, 11, 2, '#f3dfa8'], region: [500, 9, 2, '#ece3c8'],
};
const LABEL_HALO = new ol.Stroke({ color: 'rgba(0, 0, 0, 0.85)', width: 3 });
// Places close together (Rito Village and its stable, Voo Lota Shrine by Warbler's Nest) would print their names on
// top of each other: OpenLayers leaves out a name that overlaps one of a bigger tier (a higher zIndex), or an earlier
// one of its own.
// (The canvas layers here, names, paths and your own markers, are drawn again when a drag or zoom ends, as OpenLayers
// does by default; meanwhile their last picture moves with the map. Drawing them at every frame, deciding again which
// of ~700 names fit, made dragging slower on a slow processor than Leaflet's.)
const labelSource = new ol.VectorSource();
const labelLayer = new ol.VectorLayer({ source: labelSource, declutter: true, zIndex: 5, style: labelStyle });
map.addLayer(labelLayer);
function labelStyle(f, resolution) {
  const lb = f.get('label'), z = -Math.log2(resolution);
  if (lb.zoom ? !(z >= lb.zoom[0] && z < lb.zoom[1]) : z < LABEL_ZOOM[lb.tier - 1]) return null;
  const s = scaleAt(z);
  lb.styles = lb.styles || {};
  if (!lb.styles[s]) {
    const [weight, size, grow, color] = LABEL_LOOK[lb.look];
    const italic = lb.kind === 'water' || lb.kind === 'lava';
    const fill = lb.kind === 'water' ? '#a9d4f5' : lb.kind === 'lava' ? '#ffb38a' : color;
    lb.styles[s] = new ol.Style({ zIndex: 10 - lb.tier, text: new ol.Text({
      text: lb.look === 'r1' ? lb.text.toUpperCase() : lb.text, fill: new ol.Fill({ color: fill }), stroke: LABEL_HALO,
      font: `${italic ? 'italic ' : ''}${weight} ${size + grow * s}px ${FONT}`,
      // a place's name just under its marker (which grows with the zoom); a region's centred on its spot
      textBaseline: lb.zoom ? 'middle' : 'top', offsetY: lb.zoom ? 0 : 11 * s + 1 }) });
  }
  return lb.styles[s];
}
let labelKey = null;
function renderLabels() {
  const on = !!state.data && !state.off.has(NAMES);
  const key = on ? `${state.layer}|${state.mystery}|${state.progress ? `${state.progress.slot}:${state.progress.mtime}` : ''}` : 'off';
  if (key === labelKey) return;
  labelKey = key;
  labelSource.clear();
  if (!on) return;
  const done = state.progress ? state.progress.done : {};
  const found = (state.progress && state.progress.found) || {};
  const out = [];
  for (const cat of CATS) {
    const tier = LABEL_CATS[cat.key];
    if (!tier) continue;
    const d = done[cat.key] || [], f = found[cat.key] || [];
    (state.data[cat.data] || []).forEach((o, i) => {
      const n = typeof tier === 'function' ? tier(o) : tier;
      // only on its own layer (sky / surface / depths), like the markers; spoiler-free: a place not visited or
      // found yet keeps its name to itself, like its ? marker
      if (!n || !o.display_name || layerOf(o.position.y) !== state.layer || (state.mystery && !d[i] && !f[i])) return;
      out.push(new ol.Feature({ geometry: new ol.Point(toXY(o.position)),
        label: { text: tData(o.display_name), tier: n, look: 't' + n } }));
    });
  }
  for (const r of state.data.region_names || []) {
    out.push(new ol.Feature({ geometry: new ol.Point(toXY(r.position)), label: { text: r.name, kind: r.kind,
      zoom: REGION_ZOOM[r.level] || REGION_ZOOM[4], tier: r.level === 1 ? 0 : 5,
      look: r.level === 1 ? 'r1' : r.level === 2 ? 'r2' : 'region' } }));
  }
  labelSource.addFeatures(out);
}
const pathSource = new ol.VectorSource();
map.addLayer(new ol.VectorLayer({ source: pathSource, zIndex: 4 }));
// a dashed line, as Leaflet's polylines were: [colour, width, opacity, dash]
function line(xys, color, width, opacity, dash) {
  const f = new ol.Feature(new ol.LineString(xys));
  f.setStyle(new ol.Style({ stroke: new ol.Stroke({ color: withAlpha(color, opacity), width, lineDash: dash }) }));
  return f;
}
// a dot on a Korok's flower trail
const FLOWER = new ol.Style({ image: new ol.CircleStyle({ radius: 2.5, fill: new ol.Fill({ color: '#f5a3d0' }) }) });
function flower(xy) {
  const f = new ol.Feature(new ol.Point(xy));
  f.setStyle(FLOWER);
  return f;
}
const withAlpha = (hex, a) => `rgba(${parseInt(hex.slice(1, 3), 16)}, ${parseInt(hex.slice(3, 5), 16)}, ${parseInt(hex.slice(5, 7), 16)}, ${a})`;
// In spoiler-free mode all ? markers are shown or hidden together, under this key in state.off: one filter per
// category would tell which ? is a Korok and which a chest. The category filters then only apply to what's found.
const UNK = 'undiscovered';

// ---------- markers ----------
// All collectible markers (icons and ? alike) are drawn by the GPU (a WebGL layer), each a picture from one sprite
// sheet made here from the icons: every icon as it is, faded with a ✓ badge when done, and with a … badge when found,
// plus the ? of spoiler-free mode. Above the place names, under your own markers and the HTML ones (quest steps,
// outfit sources, Link, the target). A marker's size is its icon's (cat.size) times the zoom's scale (scaleAt).
const SPRITE = 64, SPRITE_ICON = 48, SPRITE_COLS = 16;   // a picture's cell, the icon in it, cells per row
const UNK_SIZE = 20;   // a ? marker is this size at scale 1
const SPRITE_KINDS = ['plain', 'done', 'found'];
const sprites = { canvas: null, at: {}, url: null };   // at: 'icon|kind' or '?' -> [x, y] in the sheet
const DONE_COLOR = getComputedStyle(document.documentElement).getPropertyValue('--done').trim() || '#7ccf7a';
const loadImage = src => new Promise(ok => { const im = new Image(); im.onload = () => ok(im); im.onerror = () => ok(null); im.src = src; });
async function buildSprites() {
  const icons = [...new Set(CATS.map(c => c.icon))];
  const images = await Promise.all(icons.map(i => loadImage(iconSrc(i))));
  const cells = icons.flatMap(i => SPRITE_KINDS.map(k => `${i}|${k}`)).concat('?');
  const cv = document.createElement('canvas');
  cv.width = SPRITE * SPRITE_COLS;
  cv.height = SPRITE * Math.ceil(cells.length / SPRITE_COLS);
  const ctx = cv.getContext('2d');
  cells.forEach((cell, n) => {
    const x = (n % SPRITE_COLS) * SPRITE, y = Math.floor(n / SPRITE_COLS) * SPRITE;
    sprites.at[cell] = [x, y];
    if (cell === '?') return drawUnk(ctx, x + SPRITE / 2, y + SPRITE / 2, SPRITE_ICON / 2);
    const [icon, kind] = cell.split('|');
    drawIcon(ctx, images[icons.indexOf(icon)], x + SPRITE / 2, y + SPRITE / 2, kind);
  });
  sprites.canvas = cv;
  sprites.url = cv.toDataURL();
  markerLayer = makeMarkerLayer();
}
function drawIcon(ctx, im, cx, cy, kind) {
  const s = SPRITE_ICON, k = s / 24;   // (the badge was drawn for a 24 px icon)
  if (im) {
    ctx.globalAlpha = kind === 'done' ? 0.5 : 1;
    ctx.drawImage(im, cx - s / 2, cy - s / 2, s, s);
    ctx.globalAlpha = 1;
  }
  if (kind === 'plain') return;
  const done = kind === 'done', bx = cx + s / 2 - 2 * k, by = cy + s / 2 - 2 * k;
  ctx.beginPath();
  ctx.arc(bx, by, 6 * k, 0, 2 * Math.PI);
  ctx.fillStyle = done ? DONE_COLOR : '#6fd3c2';
  ctx.fill();
  ctx.fillStyle = '#0b1a0b';
  ctx.font = `700 ${(done ? 9 : 10) * k}px system-ui, sans-serif`;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(done ? '✓' : '…', bx, done ? by + 0.5 * k : by - 2 * k);
}
function drawUnk(ctx, cx, cy, r) {
  ctx.beginPath();
  ctx.arc(cx, cy, r - 2, 0, 2 * Math.PI);
  ctx.fillStyle = '#3a3f46';
  ctx.fill();
  ctx.lineWidth = 1.5 * r / 10;
  ctx.strokeStyle = '#c9c2ae';
  ctx.stroke();
  ctx.fillStyle = '#f1ead6';
  ctx.font = `800 ${Math.round(r * 1.25)}px system-ui, sans-serif`;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText('?', cx, cy + r / 10);
}
const markerSource = new ol.VectorSource();
let markerLayer = null;
function makeMarkerLayer() {
  if (markerLayer) map.removeLayer(markerLayer);
  const scale = ['*', ['var', 's'], ['get', 'k']];
  const layer = new ol.WebGLVectorLayer({ source: markerSource, zIndex: 6, disableHitDetection: true,
    variables: { s: iconScale() }, style: {
      'icon-src': sprites.url, 'icon-width': sprites.canvas.width, 'icon-height': sprites.canvas.height,
      'icon-size': [SPRITE, SPRITE], 'icon-offset': ['array', ['get', 'ax'], ['get', 'ay']],
      'icon-scale': ['array', scale, scale] } });
  map.addLayer(layer);
  return layer;
}
// a marker's picture in the sheet and its size: what its feature carries for the WebGL layer
function spriteFeature(xy, cell, size) {
  const [ax, ay] = sprites.at[cell] || sprites.at['?'];
  return new ol.Feature({ geometry: new ol.Point(xy), ax, ay, k: size / SPRITE_ICON });
}
const unkRows = o => `<div class="row">${esc(t('mystery.pop'))}${layerNote(o.position.y)}</div>
  <div class="row">x ${Math.round(o.position.x)} · y ${Math.round(o.position.y)} · z ${Math.round(o.position.z)}</div>`;
// the size markers grow to under the mouse or when lit up from a stacked-marker list
const HOVER = 1.35;
// The marker under the mouse and the one lit up from a stacked-marker list, drawn again bigger on top (the lit one
// with a white ring): a small canvas layer, so the GPU's marker layer never has to change for a hover.
const hiSource = new ol.VectorSource();
map.addLayer(new ol.VectorLayer({ source: hiSource, zIndex: 8 }));
let hovered = null, lit = null;
function renderHighlight() {
  hiSource.clear();
  for (const it of new Set([hovered, lit])) {
    if (!it || !it.picture) continue;
    const r = it.size * iconScale() * HOVER / 2, f = new ol.Feature(new ol.Point(it.xy));
    const styles = [new ol.Style({ image: it.picture(it.size * iconScale() * HOVER) })];
    if (it === lit) styles.unshift(new ol.Style({ image: new ol.CircleStyle({ radius: r + 3, stroke: new ol.Stroke({ color: '#fff', width: 2 }) }) }));
    f.setStyle(styles);
    hiSource.addFeature(f);
  }
}
// a picture from the sprite sheet at `px` pixels across
const spritePicture = cell => px => new ol.Icon({ img: sprites.canvas, size: [SPRITE, SPRITE],
  offset: sprites.at[cell] || sprites.at['?'], scale: px / SPRITE_ICON });

// one of a kind, for names of markers without one of their own (Korok seed: Lift the rock, ...)
const SINGULAR = Object.fromEntries(GAME.singular.map(k => [k, t('one.' + k)]));
// what "done" means, per layer (default: Done / Not yet)
const DONE_WORDS = Object.fromEntries(GAME.doneWords.map(k => [k, [t(`done.${k}.yes`), t(`done.${k}.no`)]]));
for (const [k, as] of Object.entries(GAME.doneAs)) DONE_WORDS[k] = DONE_WORDS[as];
function objName(cat, o) {
  if (o.drop) return SINGULAR[cat.key] || cat.label;   // chests: named by what's inside, in the popup
  // memories and monuments: numbered in the game's order (the album's, the monuments' own)
  if (o.number) return t('name.numbered', { n: o.number, name: o.display_name || SINGULAR[cat.key] || cat.label });
  if (o.display_name) return tData(o.display_name);
  const one = SINGULAR[cat.key] || cat.label;
  return o.type ? t('name.typed', { name: one, type: tData(o.type) }) : one;
}

// what tells a marker apart from another of its kind in the same spot: a chest's contents, else its height
const stackNote = o => o.drop ? o.display_name || o.drop : t('stack.height', { h: Math.round(o.position.y) });

function popupRows(cat, o, done, found) {
  const p = o.position;
  const [yes, no] = DONE_WORDS[cat.key] || [t('done.yes'), t('done.no')];
  const status = cat.service ? '' : cat.track === false
    ? `<div class="row">${esc(t(cat.note || 'pop.lynel'))}</div>`
    : `<div class="row">${esc(t('pop.status'))} <span class="st ${done ? 'yes' : found ? 'found' : 'no'}">${esc(done ? yes : found ? t('pop.found') : no)}</span></div>`;
  let extra = o.drop ? `<div class="row">${esc(t('pop.contains', { item: o.display_name || o.drop }))}</div>`
    : o.subtitle ? `<div class="row"><i>${esc(o.subtitle)}</i></div>` : '';
  // a Captured Memory: its photo from the Sheikah Slate album (copied from the game files at setup)
  if (o.photo) extra += `<img class="pop-photo" src="${ASSETS}/memories/${encodeURIComponent(o.photo)}?v=${(state.data.meta || {}).built || 0}" alt="" loading="lazy">`
    + (o.place ? `<div class="row">${esc(t('pop.photo', { place: o.place }))}</div>` : '');
  // how to get at it, from the game files (build_mapdata.chest_hint, ShrineSeals): only while it's still to do
  if (o.hint && !done) extra += `<div class="row hint">${esc(t('hint.chest.' + o.hint))}</div>`;
  if (o.seal && !done) extra += `<div class="row hint">${esc(t('hint.shrine.' + o.seal, { quest: o.seal_quest || '' }))}</div>`;
  if (o.necklace) extra += `<div class="row">${esc(t('pop.necklace', { items: o.necklace.join(', ') }))}</div>`;
  // a dragon: the spring or lake it rises from, the parts it drops, and a tip
  if (o.drops) extra += (o.place ? `<div class="row">${esc(t('pop.dragonRises', { place: o.place }))}</div>` : '')
    + (o.drops.length ? `<div class="row">${esc(t('pop.dragonDrops', { items: o.drops.join(', ') }))}</div>` : '')
    + `<div class="row hint">${esc(t('hint.dragon'))}</div>`;
  return `<div class="row">${esc(cat.label)}${layerNote(p.y)}</div>${extra}
    ${status}
    <div class="row">x ${Math.round(p.x)} · y ${Math.round(p.y)} · z ${Math.round(p.z)}</div>`;
}

// ---------- popups ----------
// One popup at a time, as Leaflet had, in an OpenLayers overlay (style.css: .popup). It closes with its ×, a click on
// the map or another popup, and then lets go of the marker a stacked-marker list lit up.
const popupEl = document.createElement('div');
popupEl.innerHTML = '<button type="button" class="popup-close" aria-label="×">×</button><div class="popup-body"></div><div class="popup-tip"></div>';
const popupBody = popupEl.querySelector('.popup-body');
const popup = new ol.Overlay({ element: popupEl, positioning: 'bottom-center', stopEvent: true,
  autoPan: { animation: { duration: 250 }, margin: 20 } });
map.addOverlay(popup);
let popupOwner = null;   // what it shows, to keep up to date: 'player' (Link's, while he moves)
popupEl.querySelector('.popup-close').onclick = () => closePopup();
// `above`: how far above the spot the tip ends (a marker's radius); maxHeight scrolls a long list
function openPopup(xy, content, { above = 0, className = '', maxHeight = 0, minWidth = 50, closeButton = true, owner = null } = {}) {
  closePopup();
  popupOwner = owner;
  popupEl.className = `popup ${className}`;
  popupEl.querySelector('.popup-close').hidden = !closeButton;
  if (typeof content === 'string') popupBody.innerHTML = content; else popupBody.replaceChildren(content);
  popupBody.style.maxHeight = maxHeight ? `${maxHeight}px` : '';
  popupBody.style.minWidth = `${minWidth}px`;
  popup.setOffset([0, -above - 1]);
  popup.setPosition(xy);
}
function closePopup() {
  if (!popup.getPosition()) return;
  popup.setPosition(undefined);
  popupOwner = null;
  lightMarker(null);
}
// your own markers' titles, under the mouse
const tipEl = document.createElement('div');
tipEl.className = 'map-tip';
const tip = new ol.Overlay({ element: tipEl, positioning: 'bottom-center', stopEvent: false });
map.addOverlay(tip);
function showTip(it) {
  if (!it || !it.tip) { tip.setPosition(undefined); return; }
  tipEl.textContent = it.tip;
  tip.setOffset([0, -itemRadius(it) - 4]);
  tip.setPosition(it.xy);
}

// ---------- stacked markers ----------
// Markers that sit on top of each other (a chest on a Korok's rock, a side quest next to a shrine) can't all be
// clicked. So a click looks for every marker drawn near the clicked one: one alone opens its own popup, several open
// one list, a row per marker that expands to that marker's details. Every marker is an item:
// { xy, size: px across at scale 1, st, picture?: px => its image (drawn on a canvas: the collectibles and your own
//   markers), el?: its HTML element (quest steps, outfit sources), tip?: text under the mouse }.
// st is what the list needs: { icon: html, name, st: 'yes' | 'found' | 'no' | '' (status dot), body: () => html
//   (details), pop?: () => html, kind?: what it is (Treasure chest), note?: what sets it apart from others of its kind
//   (Bomb Arrow x5), at?: {x, y, z} where it is in the game (else worked out from the marker, without a height),
//   start?: {x, y, z} where its puzzle starts (a Korok race or flower trail) }.
const items = { markers: [], mine: [], quests: [], outfits: [] };
const stackLists = () => [items.markers, items.quests, items.outfits, items.mine];
function stackable(it, st) {
  if (!st.at) { const g = fromXY(it.xy); st.at = { x: g.x, y: null, z: g.z }; }
  it.st = st;
  return it;
}
const itemRadius = it => (it.el ? it.size / 2 : it.size * iconScale() / 2);
const distance = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
// The drawn marker on top at a pixel: your own markers over the collectibles, and of those the last drawn (the
// furthest south). (The HTML ones take their own clicks.)
function itemAt(px) {
  for (const list of [items.mine, items.markers]) {
    for (let i = list.length - 1; i >= 0; i--) if (distance(pixelOf(list[i].xy), px) <= itemRadius(list[i])) return list[i];
  }
  return null;
}
const openAt = (m, content, opts) => openPopup(m.xy, content, { above: itemRadius(m) - 7, ...opts });
function stackClick(m) {
  const c = pixelOf(m.xy), r = 16 * iconScale();
  const hits = [];
  for (const list of stackLists()) for (const o of list) {
    if (!o.st) continue;
    const d = distance(pixelOf(o.xy), c);
    if (d <= r) hits.push([o === m ? -1 : d, o]);
  }
  if (hits.length < 2) return openAt(m, m.st.pop ? m.st.pop() + placeActions(m.st) : `<div class="pop"><h3>${esc(m.st.name)}</h3>${m.st.body()}${placeActions(m.st)}</div>`);
  hits.sort((a, b) => a[0] - b[0]);
  openAt(m, stackList(hits.map(h => h[1])), { maxHeight: 360, minWidth: 220, className: 'stack-popup' });
}
// Hover a row (or open it) and its marker lights up on the map, so it's clear which icon the row is.
function lightMarker(m) {
  if (lit === m) return;
  if (lit && lit.el) { lit.el.classList.remove('stack-hl'); lit.el.parentElement.style.zIndex = lit.z; }
  lit = m;
  if (m && m.el) { m.el.classList.add('stack-hl'); m.el.parentElement.style.zIndex = 20000; }
  renderHighlight();
}
// The mouse over a drawn marker: it grows (renderHighlight), shows its title if it has one, and the pointer says it
// can be clicked. Looked up once a frame at most.
let hoverFrame = 0, hoverPx = null;
map.on('pointermove', e => {
  if (e.dragging) return;
  hoverPx = e.pixel;
  if (hoverFrame) return;
  hoverFrame = requestAnimationFrame(() => {
    hoverFrame = 0;
    setHovered(itemAt(hoverPx));
  });
});
map.getViewport().addEventListener('pointerleave', () => setHovered(null));
function setHovered(it) {
  mapEl.classList.toggle('over-marker', !!it);
  if (it === hovered) return;
  hovered = it;
  renderHighlight();
  showTip(it);
}
// Rows that would read the same (two chests, two Koroks of one puzzle type) get a word after the name: the kind
// when the look-alikes are different kinds of thing, else the note (a chest's contents, a Korok's height), else a
// number. Rows with a name of their own get nothing.
function stackQualifiers(ms) {
  const out = ms.map(() => '');
  const groups = {};
  ms.forEach((m, i) => (groups[m.st.name] = groups[m.st.name] || []).push(i));
  for (const g of Object.values(groups)) {
    if (g.length < 2) continue;
    const kinds = new Set(g.map(i => ms[i].st.kind || ''));
    for (const i of g) out[i] = (kinds.size > 1 ? ms[i].st.kind : ms[i].st.note) || '';
    const seen = {};
    for (const i of g) seen[out[i]] = (seen[out[i]] || 0) + 1;
    const n = {};
    for (const i of g) if (seen[out[i]] > 1) { n[out[i]] = (n[out[i]] || 0) + 1; out[i] = `${out[i]} #${n[out[i]]}`.trim(); }
  }
  return out;
}
function stackList(ms) {
  const el = document.createElement('div');
  const qual = stackQualifiers(ms);
  el.className = 'pop stack';
  el.innerHTML = `<h3>${esc(t('stack.title', { n: ms.length }))}</h3>` + ms.map((m, i) => `<details data-i="${i}">
    <summary><span class="si">${m.st.icon}</span><span class="nm">${esc(m.st.name)}${qual[i] ? ` <span class="nq">· ${esc(qual[i])}</span>` : ''}</span>${m.st.st ? `<i class="sd ${m.st.st}"></i>` : ''}</summary>
    <div class="sb"></div></details>`).join('');
  const rows = [...el.querySelectorAll('details')];
  const openRow = () => rows.find(d => d.open);
  rows.forEach(d => {
    const m = ms[d.dataset.i];
    d.addEventListener('toggle', () => {
      if (!d.open) { if (!openRow()) lightMarker(null); return; }
      d.querySelector('.sb').innerHTML = m.st.body() + placeActions(m.st);
      rows.forEach(o => o !== d && (o.open = false));   // one open at a time
      lightMarker(m);
    });
    d.querySelector('summary').addEventListener('mouseenter', () => lightMarker(m));
  });
  el.addEventListener('mouseleave', () => { const o = openRow(); lightMarker(o ? ms[o.dataset.i] : null); });
  return el;
}

// ---------- render ----------
function render() {
  pathSource.clear();
  if (!state.data) return;
  const q = state.tab === 'map' ? state.search.trim().toLowerCase() : '';
  const done = state.progress ? state.progress.done : {};
  const foundAll = (state.progress && state.progress.found) || {};
  const unkOff = state.off.has(UNK);
  const ms = [];
  for (const cat of CATS) {
    const catOff = state.off.has(cat.key);
    if (catOff && (!state.mystery || unkOff)) continue;
    const list = state.data[cat.data] || [];
    const flags = done[cat.key] || [];
    const found = foundAll[cat.key] || [];
    // a finale (the 13th memory) is the one the others lead to: shown once they're all done, like in the game
    const twelve = cat.finale && list.every((o, i) => o.last || flags[i]);
    list.forEach((o, i) => {
      if (o.last && !twelve && !flags[i]) return;
      const isDone = !!flags[i];
      const isFound = !isDone && !!found[i];
      const hidden = state.mystery && !cat.service && !isDone && !isFound;
      if (hidden ? unkOff : catOff) return;
      if (state.mode === 'missing' && isDone) return;
      if (state.mode === 'done' && !isDone) return;
      if (layerOf(o.position.y) !== state.layer) return;
      // a ? never matches a search: typing "Korok" would show which ones are Koroks
      if (q && (hidden || !`${objName(cat, o)} ${o.display_name || ''}`.toLowerCase().includes(q))) return;
      const xy = toXY(o.position);
      const m = hidden ? { xy, size: UNK_SIZE, cell: '?' }
        : { xy, size: cat.size || 24, cell: `${cat.icon}|${isDone ? 'done' : isFound ? 'found' : 'plain'}` };
      m.picture = spritePicture(m.cell);
      stackable(m, hidden
        ? { icon: '<b class="unk">?</b>', name: t('mystery.label'), st: '', body: () => unkRows(o), at: o.position }
        : { icon: `<img src="${iconSrc(cat.icon)}" alt="">`, name: objName(cat, o), st: cat.track === false ? '' : isDone ? 'yes' : isFound ? 'found' : 'no',
            body: () => popupRows(cat, o, isDone, isFound), kind: SINGULAR[cat.key] || cat.label, note: stackNote(o),
            at: o.position, start: o.path && (o.path.start || (o.path.flowers && o.path.flowers[0].position)),
            // a memory's photo needs the wider popup
            pop: o.photo ? () => `<div class="pop wide"><h3>${esc(objName(cat, o))}</h3>${popupRows(cat, o, isDone, isFound)}</div>` : undefined });
      ms.push(m);
      // a Korok's puzzle: the flowers to follow, a race from its start, or the loop a moving light flies
      const path = o.path && (o.path.flowers ? o.path.flowers.map(f => f.position) : o.path.loop || (o.path.start && [o.path.start, o.path.end]));
      // a dragon's routes, in its own colour
      if (o.route && !hidden) for (const r of o.route)
        pathSource.addFeature(line(r.map(([x, z]) => toXY({ x, z })), GAME.routeColors[o.kind] || '#9fd3b4', 2, 0.7, [6, 6]));
      if (path && !isDone && !hidden) {
        pathSource.addFeature(line(path.map(toXY), o.path.loop ? '#f3e39a' : cat.key === 'carry_korok' ? '#e3c27a' : '#6fd3c2', 2, 0.8, [4, 4]));
        if (o.path.flowers) pathSource.addFeatures(path.map(flower));
      }
    });
  }
  // drawn north to south, so a marker further down the map is on top, as HTML markers were
  items.markers = ms.sort((a, b) => b.xy[1] - a.xy[1]);
  markerSource.clear();
  if (sprites.canvas) markerSource.addFeatures(ms.map(m => spriteFeature(m.xy, m.cell, m.size)));
  hovered = null;
  if (lit && !lit.el) lit = null;   // (it's gone: drawn again)
  renderHighlight();
  renderMine();
  renderLabels();
  renderPlayer();
}

// Link's position: live from a running Savage Wind when its control port answers (pushed, see watchLive), else
// where the game last saved (PlayerStatus.SavePos).
// One HTML marker (style.css: .mk.player), in an overlay that keeps it on its spot as the map moves; live, it glides
// between the 4-a-second updates (.player-pin.live).
const playerEl = document.createElement('div');
playerEl.innerHTML = '<img alt="">';
const playerPin = new ol.Overlay({ element: playerEl, positioning: 'center-center', stopEvent: true });
map.addOverlay(playerPin);
playerEl.parentElement.classList.add('player-pin');
playerEl.parentElement.style.zIndex = 10000;
const PLAYER_SIZE = 30;
const openPlayerPopup = () => { const p = playerPos(); if (p && playerMarkerKey) openPopup(toXY(p), playerPopup(p), { above: PLAYER_SIZE / 2, owner: 'player' }); };
playerEl.addEventListener('click', openPlayerPopup);
let playerMarkerKey = '';
const playerPos = () => state.live || (state.progress && state.progress.player) || null;
function playerPopup(p) {
  const when = !state.live && state.progress && state.progress.mtime ? new Date(state.progress.mtime * 1000).toLocaleString(LOCALE) : '';
  return `<div class="pop"><h3>${esc(t('link'))}</h3><div class="row">${esc(t(state.live ? 'player.whereLive' : 'player.where'))}${layerNote(p.y)}</div>
    ${when ? `<div class="row">${esc(t('player.saved', { when }))}</div>` : ''}<div class="row">x ${Math.round(p.x)} · y ${Math.round(p.y)} · z ${Math.round(p.z)}</div></div>`;
}
function renderPlayer() {
  if (miniTrack()) return;   // the mini map went to Link's layer, which drew him already
  const p = playerPos();
  $('#find-link').hidden = !p;
  const key = p && layerOf(p.y) === state.layer ? (state.live ? 'live' : 'saved') : '';
  if (!state.live) setFollow(false);
  renderTarget();
  if (key && key === playerMarkerKey) {   // same marker: just move it (live updates, 4 a second)
    playerPin.setPosition(toXY(p));
    if (popupOwner === 'player') { popupBody.innerHTML = playerPopup(p); popup.setPosition(toXY(p)); }
    turnPlayer(p);
    if (state.follow) view.animate({ center: toXY(p), duration: 250, easing: ol.linear });
    return;
  }
  playerMarkerKey = key;
  if (popupOwner === 'player') closePopup();
  if (!key) { playerPin.setPosition(undefined); return; }
  playerEl.className = 'mk player' + (state.live ? ' live' : '');
  playerEl.parentElement.classList.toggle('live', !!state.live);
  playerEl.querySelector('img').src = iconSrc('player');
  playerPin.setPosition(toXY(p));
  playerTurn = null;
  turnPlayer(p);
}
// The arrow points up (north) in the icon. Live, it turns the way the camera looks (heading: degrees clockwise from
// north, from the yaw of Savage Wind's `pos`), which while playing is the way Link goes. The angle is kept unwrapped
// so the short glide between updates never spins the long way round (359 -> 1 turns by 2 degrees). A save has no
// facing: the arrow then points north.
let playerTurn = null;
function turnPlayer(p) {
  if (!playerMarkerKey) return;
  const img = playerEl.querySelector('img');
  if (typeof p.heading !== 'number') { img.style.transform = ''; playerTurn = null; return; }
  if (playerTurn === null) playerTurn = p.heading;
  else playerTurn += ((p.heading - playerTurn) % 360 + 540) % 360 - 180;
  img.style.transform = `rotate(${playerTurn}deg)`;
}

// ---------- Target (from Hyrule Compass): pick any place (a popup's "Set as target", or a right-click on the map)
// and a dashed line from Link plus an arrow at the top (also over the game in the mini map) show the way and how far.
// While the game is live the arrow turns with the camera, so straight up is straight ahead; from a save it points on
// the map (north up). Reached while live (within TARGET_REACHED m): gone, with a note.
const TARGET_REACHED = 15;
const TARGET_DY_SHOWN = 15;   // a height difference smaller than this isn't shown
const targetEl = document.createElement('div');
targetEl.className = 'tgt';
targetEl.innerHTML = '<i></i>';
const targetPin = new ol.Overlay({ element: targetEl, positioning: 'center-center', stopEvent: false });
map.addOverlay(targetPin);
const targetSource = new ol.VectorSource();
map.addLayer(new ol.VectorLayer({ source: targetSource, zIndex: 4 }));
state.target = store.get('target', null);
function setTarget(tg) {
  state.target = tg;
  store.set('target', tg);
  closePopup();
  renderTarget();
}
const fmtDist = d => d >= 1000 ? `${(d / 1000).toFixed(1)} km` : `${Math.round(d)} m`;
function renderTarget() {
  targetSource.clear();
  targetPin.setPosition(undefined);
  const hud = $('#target-hud'), tg = state.target;
  if (!hud) return;
  hud.hidden = !tg;
  if (!tg) return;
  targetPin.setPosition(toXY(tg));
  $('#target-name').textContent = tg.name || t('target.spot');
  const p = playerPos();
  if (!p) { $('#target-dist').textContent = $('#target-dy').textContent = ''; $('#target-arrow').style.transform = ''; return; }
  if (layerOf(p.y) === state.layer)
    targetSource.addFeature(line([toXY(p), toXY(tg)], '#ffd23f', 3, 0.9, [8, 7]));
  const dx = tg.x - p.x, dz = tg.z - p.z, d = Math.hypot(dx, dz);
  if (state.live && d < TARGET_REACHED) { toast(t('target.arrived', { name: tg.name || t('target.spot') })); setTarget(null); return; }
  const bearing = Math.atan2(dx, -dz) * 180 / Math.PI;   // clockwise from north (-z), like heading
  const live = !!state.live && typeof p.heading === 'number';
  $('#target-arrow').style.transform = `rotate(${live ? bearing - p.heading : bearing}deg)`;
  $('#target-dist').textContent = fmtDist(d);
  const dy = tg.y != null && p.y != null ? Math.round(tg.y - p.y) : 0;
  $('#target-dy').textContent = Math.abs(dy) >= TARGET_DY_SHOWN ? (dy > 0 ? `▲ ${dy} m` : `▼ ${-dy} m`) : '';
  hud.title = t(live ? 'target.hudLive' : 'target.hudMap');
}

// ---------- Teleport (from ali-ee's fork): with the game live on this PC, a popup's "Teleport here" (and "Teleport
// to the start" for a Korok race or flower trail) asks the server to send Savage Wind's `goto`. The buttons show only
// while the game answers live (body.game-live) and never on other devices (the server refuses them anyway).
async function teleport(at) {
  if (!state.live) { toast(t('tp.notLive')); return; }
  try {
    const r = await post('/api/teleport', { x: at.x, y: at.y, z: at.z });
    if (r.ok) { closePopup(); toast(t('tp.going')); if (!state.follow) setFollow(true); }
    else toast(r.error === 'not_running' ? t('tp.notLive') : t('tp.failed', { error: r.error || '' }));
  } catch { toast(t('tp.notLive')); }
}
// The buttons under a place's details. What they point at is kept in popActs under a number, so no position or name
// has to go through the HTML; only the last few hundred are kept (a popup's content is made when it opens).
const TGT_SVG = '<svg viewBox="0 0 16 16" width="12" height="12" aria-hidden="true"><circle cx="8" cy="8" r="5" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M8 0v4M8 12v4M0 8h4M12 8h4" stroke="currentColor" stroke-width="1.6"/></svg>';
const popActs = new Map();
let popActsN = 0;
function placeActions(st) {
  const i = ++popActsN;
  popActs.set(i, st);
  if (popActs.size > 300) popActs.delete(popActs.keys().next().value);
  const tp = st.at && st.at.y != null && !REMOTE;
  return `<div class="acts" data-a="${i}"><button type="button" class="tgt-btn">${TGT_SVG}${esc(t('target.set'))}</button>`
    + (tp ? `<button type="button" class="tp" data-tp="at" title="${esc(t('tp.warn'))}">${esc(t('tp.here'))}</button>` : '')
    + (tp && st.start ? `<button type="button" class="tp" data-tp="start" title="${esc(t('tp.warn'))}">${esc(t('tp.start'))}</button>` : '') + '</div>';
}
document.addEventListener('click', e => {
  const b = e.target.closest('.acts button');
  if (!b) return;
  const st = popActs.get(+b.closest('.acts').dataset.a);
  if (!st) return;
  e.stopPropagation();
  if (b.classList.contains('tgt-btn')) setTarget({ x: st.at.x, y: st.at.y, z: st.at.z, name: st.name });
  else teleport(b.dataset.tp === 'start' ? st.start : st.at);
});
$('#target-clear').onclick = () => setTarget(null);
renderTarget();

// ---------- My markers (#11): spots the player marks themselves, with a color, an icon, a title and a note. Kept
// by the app (usermarkers.py, /api/markers) in markers.json; the page sends the whole list after each change.
// Right-click the map to add one; its popup edits or deletes it. Shown on phones, but only changed on this PC.
// Their own switch in the legend (state.mineOff), apart from the other filters, Show all / Hide all and
// spoiler-free mode: they're the player's own notes.
const MARKER_COLORS = { red: '#e05a4f', orange: '#ef9a3c', yellow: '#e8cf4a', green: '#5fbf5a', blue: '#4f9be0',
  purple: '#a874e6', white: '#e8e4d8' };
const MARKER_DARK = new Set(['yellow', 'white']);   // a dark glyph on these
const ring = (cx, cy, r) => `M${cx - r} ${cy}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0z`;
// Glyphs drawn for this app in a 32 x 32 box (filled paths); the question mark is a character.
const MARKER_ICONS = {
  star: 'M16 5l3.4 7 7.6 1.1-5.5 5.4 1.3 7.6L16 22.5l-6.8 3.6 1.3-7.6L5 13.1l7.6-1.1z',
  mushroom: 'M5 17C5 10.5 10 6 16 6s11 4.5 11 11z M13 18.5h6v5.5a3 3 0 0 1-6 0z',
  plant: 'M15 15h2v12h-2z M16 17C10 17 6.5 13 6.5 7.5c6 0 9.5 3.5 9.5 9.5z M16 14c0-5 3.5-8.5 9.5-8.5 0 5-3.5 8.5-9.5 8.5z',
  animal: ring(9, 14.5, 2.6) + ring(13, 9.5, 2.6) + ring(19, 9.5, 2.6) + ring(23, 14.5, 2.6)
    + ' M16 16c-4 0-8 4-8 7.5 0 2 1.5 3.5 3.5 3.5 1.8 0 3-1 4.5-1s2.7 1 4.5 1c2 0 3.5-1.5 3.5-3.5 0-3.5-4-7.5-8-7.5z',
  ore: 'M10 7h12l5 6-11 14L5 13z',
  chest: 'M6 14.5h20V25a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1z M6 13a10 6.5 0 0 1 20 0z',
  weapon: 'M24 5h3v3L15.5 19.5l-3-3z M8 15l9 9-1.5 1.5-9-9z M11 20l1.5 1.5L7 27l-1.5-1.5z',
  question: null,
};
const MINE_SIZE = 24;
const glyphPaths = {};
const glyphPath = icon => glyphPaths[icon] || (glyphPaths[icon] = new Path2D(MARKER_ICONS[icon]));
// the same badge as HTML (legend, stacked lists, the editor's icon buttons)
function mineBadge(color, icon, size = 22) {
  const fill = MARKER_COLORS[color] || MARKER_COLORS.red, ink = MARKER_DARK.has(color) ? '#1b1b1b' : '#fff';
  const glyph = MARKER_ICONS[icon]
    ? `<path d="${MARKER_ICONS[icon]}" fill="${ink}" transform="translate(4.8 4.8) scale(.7)"/>`
    : `<text x="16" y="17" text-anchor="middle" dominant-baseline="central" font-size="19" font-weight="800" fill="${ink}" font-family="system-ui, sans-serif">?</text>`;
  return `<svg class="mine-badge" viewBox="0 0 32 32" width="${size}" height="${size}" aria-hidden="true"><circle cx="16" cy="16" r="14.5" fill="${fill}" stroke="#141414" stroke-width="1.5"/>${glyph}</svg>`;
}
// On the map: a badge drawn once per colour and icon on a canvas (MINE_PX across), in their own canvas layer above
// the collectibles.
const MINE_PX = 48;
const mineCanvases = {};
function mineCanvas(color, icon) {
  const key = `${color}|${icon}`;
  if (mineCanvases[key]) return mineCanvases[key];
  const cv = mineCanvases[key] = document.createElement('canvas');
  cv.width = cv.height = MINE_PX;
  const ctx = cv.getContext('2d'), r = MINE_PX / 2;
  ctx.beginPath();
  ctx.arc(r, r, r - 2, 0, 2 * Math.PI);
  ctx.fillStyle = MARKER_COLORS[color] || MARKER_COLORS.red;
  ctx.fill();
  ctx.lineWidth = 1.5 * MINE_PX / MINE_SIZE;
  ctx.strokeStyle = '#141414';
  ctx.stroke();
  ctx.fillStyle = MARKER_DARK.has(color) ? '#1b1b1b' : '#fff';
  if (MARKER_ICONS[icon]) {
    ctx.translate(r * 0.3, r * 0.3);
    ctx.scale(MINE_PX * 0.7 / 32, MINE_PX * 0.7 / 32);
    ctx.fill(glyphPath(icon));
  } else {
    ctx.font = `800 ${Math.round(MINE_PX * 0.6)}px system-ui, sans-serif`;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText('?', r, r + 1);
  }
  return cv;
}
const minePicture = mk => px => new ol.Icon({ img: mineCanvas(mk.color, mk.icon), scale: px / MINE_PX });
const mineSource = new ol.VectorSource();
const mineLayer = new ol.VectorLayer({ source: mineSource, zIndex: 7,
  style: f => new ol.Style({ image: f.get('item').picture(MINE_SIZE * iconScale()) }) });
map.addLayer(mineLayer);
// Every marker's size follows the zoom's scale (scaleAt), set when a zoom ends: the GPU's through a style variable
// (nothing to upload again), your own markers' and the highlight's by drawing them again, the HTML ones' through --s.
onZoomEnd.push(z => {
  const s = scaleAt(z);
  mapEl.style.setProperty('--s', s);
  if (markerLayer) markerLayer.updateStyleVariables({ s });
  mineLayer.changed();
  renderHighlight();
});
state.mine = [];
state.mineOff = store.get('mineOff', false);
const mineName = mk => mk.title || t('mine.untitled');
const mineAt = mk => ({ x: mk.x, y: mk.y, z: mk.z });
function mineRows(mk) {
  return `${mk.note ? `<div class="row mine-note">${esc(mk.note)}</div>` : ''}
    <div class="row">x ${Math.round(mk.x)}${mk.y != null ? ` · y ${Math.round(mk.y)}` : ''} · z ${Math.round(mk.z)}</div>
    ${!MINE_EDIT ? '' : `<div class="acts mine-acts" data-id="${esc(mk.id)}"><button type="button" class="mine-edit">${esc(t('mine.edit'))}</button>
      <button type="button" class="mine-del">${esc(t('mine.delete'))}</button></div>`}`;
}
function renderMine() {
  mineSource.clear();
  items.mine = [];
  if (lit && lit.mine) lit = null;
  if (state.mineOff) return;
  const q = state.tab === 'map' ? state.search.trim().toLowerCase() : '';
  for (const mk of state.mine) {
    if (q && !`${mk.title} ${mk.note}`.toLowerCase().includes(q)) continue;
    const m = { xy: toXY(mk), size: MINE_SIZE, picture: minePicture(mk), tip: mk.title, mine: true };
    stackable(m, { icon: mineBadge(mk.color, mk.icon), name: mineName(mk), st: '', kind: t('mine.kind'), at: mineAt(mk),
      body: () => mineRows(mk) });
    items.mine.push(m);
    mineSource.addFeature(new ol.Feature({ geometry: new ol.Point(m.xy), item: m }));
  }
  renderHighlight();
}
async function saveMine(list) {
  try {
    const r = await post('/api/markers', { markers: list });
    state.mine = r.markers;
  } catch (e) {
    toast(t('mine.saveFailed', { error: tMsg(e.message) }));
  }
  renderMine();
  renderLegend();
}
const newMineId = () => `m${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`;
// The editor, in a popup where the marker is (or will be): title, note, color, icon. A new marker is only kept on Save.
function editMine(mk) {
  const isNew = !state.mine.some(o => o.id === mk.id);
  const draft = { ...mk };
  const el = document.createElement('form');
  el.className = 'pop mine-form';
  el.innerHTML = `<h3>${esc(t(isNew ? 'mine.add' : 'mine.edit'))}</h3>
    <input name="title" maxlength="80" placeholder="${esc(t('mine.title'))}" value="${esc(draft.title)}" autocomplete="off">
    <textarea name="note" maxlength="500" rows="3" placeholder="${esc(t('mine.note'))}">${esc(draft.note)}</textarea>
    <div class="mine-pick colors" role="radiogroup" aria-label="${esc(t('mine.color'))}">${Object.keys(MARKER_COLORS).map(c =>
      `<button type="button" data-color="${c}" title="${esc(t('mine.color.' + c))}" style="--c:${MARKER_COLORS[c]}"></button>`).join('')}</div>
    <div class="mine-pick icons" role="radiogroup" aria-label="${esc(t('mine.icon'))}">${Object.keys(MARKER_ICONS).map(i =>
      `<button type="button" data-icon="${i}" title="${esc(t('mine.icon.' + i))}"></button>`).join('')}</div>
    <div class="acts"><button type="submit" class="mine-save">${esc(t('mine.save'))}</button>
      <button type="button" class="mine-cancel">${esc(t('mine.cancel'))}</button></div>`;
  // (the icons are drawn again only for a new color: a button whose content is replaced while it's being clicked
  // is no longer in the popup, and the click could then count as one somewhere else)
  const paint = recolor => {
    el.querySelectorAll('[data-color]').forEach(b => b.classList.toggle('on', b.dataset.color === draft.color));
    el.querySelectorAll('[data-icon]').forEach(b => {
      b.classList.toggle('on', b.dataset.icon === draft.icon);
      if (recolor) b.innerHTML = mineBadge(draft.color, b.dataset.icon, 24);
    });
  };
  el.querySelectorAll('[data-color]').forEach(b => b.onclick = () => { draft.color = b.dataset.color; paint(true); });
  el.querySelectorAll('[data-icon]').forEach(b => b.onclick = () => { draft.icon = b.dataset.icon; paint(false); });
  el.querySelector('.mine-cancel').onclick = () => closePopup();
  el.onsubmit = e => {
    e.preventDefault();
    draft.title = el.elements.title.value.trim();
    draft.note = el.elements.note.value.trim();
    closePopup();
    saveMine(isNew ? [...state.mine, draft] : state.mine.map(o => o.id === draft.id ? draft : o));
  };
  paint(true);
  openPopup(toXY(mk), el, { minWidth: 250, className: 'mine-popup' });
  setTimeout(() => el.elements.title.focus(), 50);
}
document.addEventListener('click', e => {
  const b = e.target.closest('.mine-acts button');
  if (!b) return;
  const mk = state.mine.find(o => o.id === b.closest('.mine-acts').dataset.id);
  if (!mk) return;
  e.stopPropagation();
  if (b.classList.contains('mine-edit')) editMine(mk);
  else if (confirm(t('mine.deleteConfirm', { name: mineName(mk) }))) { closePopup(); saveMine(state.mine.filter(o => o !== mk)); }
});
async function loadMine() {
  if (REMOTE) { try { MINE_EDIT = !!(await getJSON('/api/ping')).markers; } catch { MINE_EDIT = false; } }
  try { state.mine = (await getJSON('/api/markers')).markers || []; } catch { state.mine = []; }
  renderMine();
}
// Add a marker (the legend's button): the next click on the map places it, for a trackpad, touch screen or anyone
// who doesn't think of right-clicking. Esc or the button again cancels.
let placingMine = false;
function setPlacing(on) {
  placingMine = on;
  mapEl.classList.toggle('placing', on);
  renderLegend();
}
// A click on the map: placing a marker, else a marker's popup (stackClick), else closing the popup.
map.on('click', e => {
  if (placingMine) {
    setPlacing(false);
    const g = fromXY(e.coordinate);
    editMine({ id: newMineId(), x: g.x, y: null, z: g.z, color: 'red', icon: 'star', title: '', note: '' });
    return;
  }
  const it = itemAt(e.pixel);
  if (it) stackClick(it); else closePopup();
});
document.addEventListener('keydown', e => { if (e.key === 'Escape' && placingMine) setPlacing(false); });
// Right-click anywhere: a small menu there, to set a target (as before) or add a marker. A phone only reads, so
// there it sets the target straight away.
map.getViewport().addEventListener('contextmenu', e => {
  e.preventDefault();
  const xy = map.getEventCoordinate(e), g = fromXY(xy);
  const target = () => setTarget({ x: g.x, y: null, z: g.z, name: t('target.spot') });
  if (!MINE_EDIT) { target(); return; }
  const el = document.createElement('div');
  el.className = 'pop acts ctx';
  el.innerHTML = `<button type="button" class="tgt-btn">${TGT_SVG}${esc(t('target.set'))}</button>
    <button type="button" class="mine-new">${mineBadge('red', 'star', 14)}${esc(t('mine.add'))}</button>`;
  el.querySelector('.tgt-btn').onclick = target;
  el.querySelector('.mine-new').onclick = () =>
    editMine({ id: newMineId(), x: g.x, y: null, z: g.z, color: 'red', icon: 'star', title: '', note: '' });
  openPopup(xy, el, { className: 'ctx-popup', closeButton: false });
});

// Live position. Savage Wind started with SAVAGEWIND_CONTROL=7777 answers `pos` on a local port; the server asks it
// four times a second while a page watches it and pushes where Link is when it changes (see connectPush).
state.liveOn = store.get('live', true);
state.live = null;
state.liveReason = 'missing';
function setLive(p, reason) {
  const was = state.live;
  state.live = p;
  state.liveReason = p ? 'live' : reason || 'missing';
  document.body.classList.toggle('game-live', !!p && !REMOTE);   // (shows the Teleport buttons)
  if (!!was !== !!p || (was && p && (was.x !== p.x || was.y !== p.y || was.z !== p.z || was.heading !== p.heading))) renderPlayer();
  if (p && !was && isMini()) miniFollow();   // the game came up while the mini map is open
  renderLiveStatus();
}
function showLive(r) {
  if (!state.liveOn) return;   // (sent before the server heard it was switched off)
  setLive(r.live ? { x: r.x, y: r.y, z: r.z, heading: r.heading } : null, r.reason);
}
function watchLive() {   // switched on or off, or ▶ Play: the server sends where Link is while it's watched
  if (!GAME.live) return;   // the PC port doesn't say where Link is: the map shows where the game saved
  if (!state.liveOn) setLive(null, 'off');
  sendWatch();
}
function renderLiveStatus() {
  const el = $('#live-msg');
  if (el) el.textContent = t('live.status.' + state.liveReason);
  if (state.live) state.gameStarting = false;
  if (typeof renderGame === 'function') renderGame();
}

function renderLegend() {
  const done = state.progress ? state.progress.done : {};
  const el = $('#legend');
  el.innerHTML = `<label class="check mystery" title="${esc(t('mystery.hint'))}"><input type="checkbox" id="mystery" ${state.mystery ? 'checked' : ''}>
    <span>${esc(t('mystery.toggle'))}</span></label>`;
  el.querySelector('#mystery').onchange = e => { state.mystery = e.target.checked; store.set('mystery', state.mystery); renderLegend(); render(); };
  if (state.mystery) {
    const found = (state.progress && state.progress.found) || {};
    let left = 0;
    for (const cat of CATS) {
      if (cat.service) continue;
      const d = done[cat.key] || [], f = found[cat.key] || [];
      (state.data[cat.data] || []).forEach((o, i) => { if (!d[i] && !f[i]) left++; });
    }
    const b = document.createElement('button');
    b.className = 'cat' + (state.off.has(UNK) ? ' off' : '');
    b.title = state.off.has(UNK) ? t('legend.show') : t('legend.hide');
    b.innerHTML = `<span class="unk-ico">?</span><span>${esc(t('mystery.label'))}</span><span class="n">${left}</span>`;
    b.onclick = () => { state.off.has(UNK) ? state.off.delete(UNK) : state.off.add(UNK); store.set('off', [...state.off]); renderLegend(); render(); };
    el.appendChild(b);
    el.insertAdjacentHTML('beforeend', `<p class="mystery-note">${esc(t('mystery.note'))}</p>`);
  }
  let group = null;
  for (const cat of CATS) {
    if (cat.group !== group) {
      group = cat.group;
      el.insertAdjacentHTML('beforeend', `<h2>${esc(group)}</h2>`);
      if (cat.groupKey === 'places') el.appendChild(namesButton());   // first row of "Places"
    }
    const total = (state.data[cat.data] || []).length;
    const n = (done[cat.key] || []).filter(Boolean).length;
    const b = document.createElement('button');
    b.className = 'cat' + (state.off.has(cat.key) ? ' off' : '') + (total && n === total ? ' complete' : '');
    b.title = state.off.has(cat.key) ? t('legend.show') : t('legend.hide');
    b.innerHTML = cat.track === false
      ? `<img src="${iconSrc(cat.icon)}" alt=""><span>${esc(cat.label)}</span><span class="n">${total}</span>`
      : `<img src="${iconSrc(cat.icon)}" alt=""><span>${esc(cat.label)}</span><span class="n">${n} / ${total}</span>
      <span class="bar"><i style="width:${total ? (100 * n / total).toFixed(1) : 0}%"></i></span>`;
    b.onclick = () => { state.off.has(cat.key) ? state.off.delete(cat.key) : state.off.add(cat.key); store.set('off', [...state.off]); renderLegend(); render(); };
    el.appendChild(b);
  }
  // the player's own markers: their own switch (see My markers)
  el.insertAdjacentHTML('beforeend', `<h2>${esc(t('mine.group'))}</h2>`);
  const b = document.createElement('button');
  b.className = 'cat' + (state.mineOff ? ' off' : '');
  b.title = state.mineOff ? t('legend.show') : t('legend.hide');
  b.innerHTML = `${mineBadge('red', 'star', 24)}<span>${esc(t('mine.legend'))}</span><span class="n">${state.mine.length}</span>`;
  b.onclick = () => { state.mineOff = !state.mineOff; store.set('mineOff', state.mineOff); renderLegend(); renderMine(); };
  el.appendChild(b);
  if (!MINE_EDIT) return;
  const add = document.createElement('button');
  add.type = 'button';
  add.className = 'btn mine-place' + (placingMine ? ' on' : '');
  add.setAttribute('aria-pressed', placingMine);
  add.innerHTML = `${mineBadge('red', 'star', 14)}${esc(t('mine.add'))}`;
  add.onclick = () => setPlacing(!placingMine);
  el.appendChild(add);
  if (placingMine || !state.mine.length) el.insertAdjacentHTML('beforeend', `<p class="mystery-note">${esc(t(placingMine ? 'mine.place' : 'mine.addHint'))}</p>`);
}

function namesButton() {
  const off = state.off.has(NAMES);
  const b = document.createElement('button');
  b.className = 'cat' + (off ? ' off' : '');
  b.title = off ? t('legend.show') : t('legend.hide');
  b.innerHTML = `<span class="names-ico">Aa</span><span>${esc(t('legend.names'))}</span>`;
  b.onclick = () => { off ? state.off.delete(NAMES) : state.off.add(NAMES); store.set('off', [...state.off]); renderLegend(); renderLabels(); };
  return b;
}

function renderSummary() {
  const d = state.progress ? state.progress.done : {};
  const cnt = k => (d[k] || []).filter(Boolean).length;
  const all = k => ((state.data && state.data[k]) || []).length;
  const items = [
    ...GAME.summary(cnt, all),
    [t('sum.playtime'), state.progress ? fmtTime(state.progress.playtime) : '–', null],
  ];
  $('#summary').innerHTML = items.map(([l, n, t]) =>
    `<div class="big"><b>${t == null ? esc(n) : `${n}<small style="color:var(--muted);font-size:12px"> / ${t}</small>`}</b><span>${esc(l)}</span></div>`).join('');
}

// ---------- quests ----------
const ptXY = p => toXY({ x: p[0], z: p[2] });
// A few markers are HTML, styled in style.css (quest steps .qmk / .smk / .gmk, outfit sources .omk), each in an
// overlay that keeps it on its spot: an item (see stackable) that takes its own clicks. z: which is on top.
function pin(xy, className, html, size, z) {
  const el = document.createElement('div');
  el.className = className;
  el.innerHTML = html;
  const ov = new ol.Overlay({ element: el, position: xy, positioning: 'center-center', stopEvent: true });
  map.addOverlay(ov);
  el.parentElement.style.zIndex = z;
  const it = { xy, size, el, ov, z };
  el.addEventListener('click', () => stackClick(it));
  return it;
}
function clearPins(list) {
  if (list.includes(lit)) lightMarker(null);
  for (const it of list) map.removeOverlay(it.ov);
  list.length = 0;
}
// Fly to a few spots: the one, or all of them with room around.
function flyToPoints(pts, seconds) {
  if (pts.length === 1) { flyTo(ptXY(pts[0]), Math.max(getZoom(), 1.5), seconds); return; }
  const box = ol.boundingExtent(pts.map(ptXY));
  view.fit(ol.buffer(box, Math.max(box[2] - box[0], box[3] - box[1]) * 0.3), { duration: seconds * 1000, minResolution: resOf(1.5) });
}
const ptPos = p => ({ x: p[0], y: p[1], z: p[2] });
const rawStatus = q => (state.progress && state.progress.quests && state.progress.quests[q.id]) || ['locked', 'NotReady'];
// "queued": unlocked, but its giver hands out the previous quest of the series first
function qStatus(q) {
  const s = rawStatus(q);
  if (s[0] === 'available' && q.after) {
    const prev = state.quests.find(x => x.id === q.after);
    if (prev && rawStatus(prev)[0] !== 'done') return ['queued', s[1], false];
  }
  return s;
}
const qStep = (q, name) => q.steps.find(s => s.name === name);
// where to go for an active quest: the places of the step after the one reached (BotW's save says which), else of
// the step it is at (TotK's)
const targetPoints = q => { const r = rawStatus(q); const s = qStep(q, r[3] ?? r[1]); return (s && s.points) || []; };
// Hidden goal of the step to do (build_quests.goal_finder): where the game sets what the step waits for but doesn't
// pin it (a riddle's treasure, a shrine that appears). Spoilers: only with the toggle on.
const secretPoints = q => {
  if (!state.qsecrets || qStatus(q)[0] !== 'active') return [];
  const s = qStep(q, rawStatus(q)[3]);
  return (s && s.goal) || [];
};
const humanize = s => s.replace(/_/g, ' ').replace(/([a-z])([A-Z0-9])/g, '$1 $2');

const questName = id => (state.quests.find(q => q.id === id) || {}).name || humanize(id);
const startPoints = q => (q.start && q.start.points) || [];
// "To start: talk to <giver> in <region>." (either part may be missing)
const startText = q => (q.giver && q.region ? t('quest.startBoth', { who: q.giver, region: q.region })
  : q.giver ? t('quest.startWho', { who: q.giver }) : q.region ? t('quest.startWhere', { region: q.region }) : '');

function questText(q) {
  const [st, step] = qStatus(q);
  const sp = startPoints(q), approx = q.start && !q.start.exact;
  if (st === 'locked') {
    const needs = ((q.requires && q.requires.quests) || []).filter(id => id !== q.id)
      .filter(id => { const s = state.quests.find(x => x.id === id); return !s || qStatus(s)[0] !== 'done'; });
    return {
      label: t('qs.locked'),
      need: needs.length ? t('quest.needs', { list: needs.map(questName).join(t('list.sep')) }) : t('quest.later'),
      points: sp, goto: sp.length ? (approx ? t('goto.area') : t('goto.giver')) : '', kind: 'start',
    };
  }
  if (st === 'queued') {
    return {
      label: t('qs.queued'),
      need: t('quest.queuedBy', { who: q.giver || t('quest.theGiver'), quest: questName(q.after) }),
      points: sp, goto: sp.length ? (approx ? t('goto.area') : t('goto.giver')) : '', kind: 'start',
    };
  }
  if (st === 'available') {
    return {
      label: q.category === 'main' ? t('quest.mainNotStarted') : t('qs.available'),
      need: startText(q),
      hint: q.category === 'main' ? '' : t('quest.appearHint'),
      points: sp, goto: sp.length ? (approx ? t('goto.startArea') : t('goto.giver')) : '', kind: 'start',
    };
  }
  const s = qStep(q, step);
  if (st === 'done') return { label: t('quest.completed'), text: s ? s.text : '' };
  const pts = targetPoints(q), goal = secretPoints(q);
  return { label: t('quest.inProgress'), text: (s && s.text) || '', points: pts, goto: pts.length ? t('goto.step') : '', kind: 'target',
    goal, gotoGoal: goal.length ? t('goto.goal') : '' };
}

function renderQuests() {
  const el = $('#quests');
  if (!state.quests) { el.innerHTML = `<div class="empty">${t('quests.noData')}</div>`; return; }
  const q = state.search.trim().toLowerCase();
  const counts = { active: 0, available: 0, queued: 0, done: 0, locked: 0 };
  for (const x of state.quests) counts[qStatus(x)[0]]++;
  $('#qsummary').innerHTML = [[t('qs.active'), counts.active], [t('qs.done'), `${counts.done}<small style="color:var(--muted);font-size:12px"> / ${state.quests.length}</small>`],
    [t('qsum.ready'), counts.available], [t('qsum.waiting'), `${counts.queued + counts.locked}`]]
    .map(([l, n]) => `<div class="big"><b>${n}</b><span>${esc(l)}</span></div>`).join('');
  const open = store.get('qopen', Object.fromEntries(GAME.qcats.map(k => [k, true])));
  let html = '', shown = 0;
  for (const [cat, label] of QCATS) {
    const all = state.quests.filter(x => x.category === cat);
    const list = all.filter(x => {
      const st = qStatus(x)[0];
      if (state.qmode === 'active' && st !== 'active') return false;
      if (state.qmode === 'available' && !['available', 'queued', 'locked'].includes(st)) return false;
      if (state.qmode === 'done' && st !== 'done') return false;
      return !q || `${x.name} ${x.giver} ${x.region}`.toLowerCase().includes(q);
    });
    if (!list.length) continue;
    shown += list.length;
    const done = all.filter(x => qStatus(x)[0] === 'done').length;
    html += `<details class="qgroup" data-cat="${cat}" ${open[cat] !== false ? 'open' : ''}><summary>${esc(label)}<span class="n">${esc(t('quests.groupDone', { done, all: all.length }))}</span></summary>`;
    for (const x of list) {
      const [st] = qStatus(x);
      const t = questText(x);
      html += `<div class="quest ${state.openQuest === x.id ? 'open' : ''}" data-id="${esc(x.id)}">
        <div class="t"><b>${esc(x.name)}</b><span class="chip ${st}">${QSTATUS[st]}</span></div>
        <div class="meta">${esc([x.giver, x.region].filter(Boolean).join(' · '))}</div>
        <div class="body"><div class="step">${esc(t.label)}</div>
        ${t.need ? `<div class="need">${esc(t.need)}</div>` : ''}${t.text ? `<div class="txt">${esc(t.text)}</div>` : ''}
        ${t.hint ? `<div class="hint">${esc(t.hint)}</div>` : ''}
        ${t.goto ? `<button class="goto" data-id="${esc(x.id)}">${esc(t.goto)}</button>` : ''}
        ${t.gotoGoal ? `<button class="goto goal" data-id="${esc(x.id)}" data-goal="1">${esc(t.gotoGoal)}</button>` : ''}</div></div>`;
    }
    html += '</details>';
  }
  el.innerHTML = shown ? html : `<div class="empty">${esc(q ? t('quests.noneSearch') : t('quests.none'))}</div>`;
}

function renderQuestTargets(focusId) {
  clearPins(items.quests);
  if (!state.quests || !state.progress) return;
  for (const x of state.quests) {
    const [st, step] = qStatus(x);
    const focus = x.id === focusId;
    for (const p of secretPoints(x)) {   // (none unless the hidden-goals toggle is on)
      if (layerOf(p[1]) !== state.layer) continue;
      const m = pin(ptXY(p), 'gmk' + (focus ? ' focus' : ''), '?', 22, 1050);
      stackable(m, { icon: '<b class="g">?</b>', name: x.name, st: '', at: ptPos(p), body: () => `<div class="row">${esc(t('quest.goal'))}</div>` });
      items.quests.push(m);
    }
    if (st === 'active' && (state.qtargets || focus)) {
      for (const p of targetPoints(x)) {
        if (layerOf(p[1]) !== state.layer) continue;
        const m = pin(ptXY(p), 'qmk' + (focus ? ' focus' : ''), '', 26, 1000);
        stackable(m, { icon: '<b class="q"></b>', name: x.name, st: '', at: ptPos(p), body: () => `<div class="row">${esc(t('quest.inProgress'))}</div>
          <div class="row">${esc([x.giver, x.region].filter(Boolean).join(' · '))}</div>` });
        items.quests.push(m);
      }
    } else if ((st === 'available' && state.qstarts) || (['available', 'queued', 'locked'].includes(st) && focus)) {
      const approx = x.start && !x.start.exact;
      for (const p of startPoints(x).slice(0, approx ? 1 : 4)) {
        if (layerOf(p[1]) !== state.layer) continue;
        const m = pin(ptXY(p), 'smk' + (approx ? ' approx' : '') + (focus ? ' focus' : ''), '!', 22, 900);
        stackable(m, { icon: '<b class="s">!</b>', name: x.name, st: '', at: ptPos(p), body: () => `
          <div class="row">${QSTATUS[st]}${x.giver ? ` · ${esc(x.giver)}` : ''}${x.region ? ` · ${esc(x.region)}` : ''}</div>
          <div class="row">${esc(approx ? t('quest.approx') : t('quest.giverSpot'))}</div>` });
        items.quests.push(m);
      }
    }
  }
}

function showQuestOnMap(id, goal) {
  const x = state.quests.find(q => q.id === id);
  const t = x && questText(x);
  const pts = t && (goal ? t.goal : t.points);
  if (!pts || !pts.length) return;
  const p = pts[0];
  if (layerOf(p[1]) !== state.layer) setLayer(layerOf(p[1]));
  renderQuestTargets(id);
  flyTo(ptXY(p), Math.max(getZoom(), 1.5), 0.6);
  if (window.innerWidth <= 760) document.body.classList.remove('panel-open');
}

$('#quests').addEventListener('click', e => {
  const go = e.target.closest('.goto');
  if (go) { e.stopPropagation(); showQuestOnMap(go.dataset.id, !!go.dataset.goal); return; }
  const card = e.target.closest('.quest');
  if (card) { state.openQuest = state.openQuest === card.dataset.id ? null : card.dataset.id; renderQuests(); }
});
$('#quests').addEventListener('toggle', e => {
  const d = e.target.closest('.qgroup');
  if (!d) return;
  const open = store.get('qopen', {}); open[d.dataset.cat] = d.open; store.set('qopen', open);
}, true);

// ---------- outfits ----------
// Definitions from /data/outfits.json (build_outfits.py): sets of pieces, each with its upgrade levels (one actor
// and IsGet flag per level, the materials and rupees each takes) and where to get it. The save gives, per piece,
// [best level ever had, level carried now] (-1: none) and the material counts in the inventory.
const pieces = () => (state.outfits || []).flatMap(s => s.pieces);
const oState = p => (state.progress && state.progress.outfits && state.progress.outfits[p.id]) || [-1, -1];
const maxLevel = p => p.levels.length - 1;
const fairiesRestored = () => ((state.progress && state.progress.done.great_fairy) || []).filter(Boolean).length;
function oStatus(p) {
  const [ever, now] = oState(p);
  if (ever < 0) return 'missing';
  if (ever >= maxLevel(p) && maxLevel(p) > 0) return 'max';
  return now < 0 ? 'stored' : 'have';
}
const OSTATUS = Object.fromEntries(['missing', 'have', 'stored', 'max'].map(k => [k, t('ost.' + k)]));
const stars = (n, max) => max > 0 ? `<span class="stars">${'★'.repeat(Math.max(n, 0))}<i>${'★'.repeat(max - Math.max(n, 0))}</i></span>` : '';
// The Adventure Log quest named after the piece (the DLC's EX treasure quests), if there is one
// the piece's inventory picture from the game files (build_outfits.write_icons); ?v= changes after a rebuild
const outfitImg = (p, cls) => p.icon ? `<img class="${cls}" src="${ASSETS}/outfiticons/${encodeURIComponent(p.id)}.webp?v=${state.outfitStamp || 0}" alt="" loading="lazy">` : `<span class="${cls} noimg"></span>`;
const outfitQuest = p => GAME.outfitQuests && (state.quests || []).find(q => q.name.includes(p.name) && q.category === 'side_quest');
// where a source is: a shop and its keeper, a chest, a shrine, an amiibo, or the game's own words
const sourceWhere = s => s.type === 'shop' ? (s.place ? t('outfit.shop', { who: s.who, place: s.place }) : t('outfit.shopNoPlace', { who: s.who }))
  : s.type === 'chest' ? t('outfit.chest', { place: s.place }) : s.type === 'shrine' ? t('outfit.shrine', { place: s.place })
  : s.type === 'amiibo' ? t('outfit.amiibo', { name: s.text }) : (s.place || s.text || '');

function sourceHtml(p, s, i) {
  const go = s.points && s.points.length ? `<button class="goto" data-id="${esc(p.id)}" data-src="${i}">${esc(t('goto.outfit'))}</button>` : '';
  const sub = [];
  if (s.type === 'shop') {
    // the same goods in many places (TotK's Bargainer Statues): how many
    if (s.points && s.points.length > 1 && !s.place) sub.push(tn('outfit.spots', s.points.length));
    if (s.price) sub.push(t(s.currency === 'poe' ? 'outfit.poes' : 'outfit.price', { n: s.price.toLocaleString(LOCALE) }));
    if (s.rebuy) sub.push(t('outfit.rebuy'));
    if (s.later) sub.push(t('outfit.later'));
  }
  return `<div class="src"><span>${esc(sourceWhere(s))}${sub.length ? `<br><span class="sub">${esc(sub.join(' · '))}</span>` : ''}</span>${go}</div>`;
}

function upgradesHtml(p) {
  if (maxLevel(p) < 1) return '';
  const [ever] = oState(p);
  const have = (state.progress && state.progress.materials) || {};
  const fairies = fairiesRestored();
  let html = `<div class="sec">${esc(t('outfit.upgrades'))}</div>`;
  p.levels.forEach((lv, i) => {
    if (!i) return;
    const done = ever >= i;
    const mats = lv.mats.map(([id, name, n]) => {
      const c = have[id] || 0;
      return done ? `${esc(name)} ×${n}` : `<span class="${c >= n ? 'ok' : 'short'}">${esc(name)} ${c}/${n}</span>`;
    });
    if (lv.rupees) mats.push(esc(t('outfit.price', { n: lv.rupees.toLocaleString(LOCALE) })));
    const fairy = done ? '' : `<span class="fairy">${esc(tn('outfit.fairiesNeeded', i, { have: fairies }))}</span>`;
    html += `<div class="lv ${done ? 'done' : ''}"><b>${esc(t('outfit.level', { n: i }))}</b>${done ? `${esc(t('outfit.levelDone'))} · ` : ''}${mats.join(', ')}${fairy}</div>`;
  });
  return html;
}

function renderOutfits() {
  const el = $('#outfits');
  if (!state.outfits) { el.innerHTML = `<div class="empty">${t('outfits.noData')}</div>`; $('#osummary').innerHTML = ''; return; }
  const all = pieces();
  const q = state.tab === 'outfits' ? state.search.trim().toLowerCase() : '';
  const haveN = all.filter(p => oState(p)[0] >= 0).length;
  const upg = all.filter(p => maxLevel(p) > 0);
  const setsDone = state.outfits.filter(s => s.pieces.every(p => oState(p)[0] >= 0)).length;
  const small = n => `<small style="color:var(--muted);font-size:12px"> / ${n}</small>`;
  $('#osummary').innerHTML = [[t('osum.have'), `${haveN}${small(all.length)}`], [t('osum.sets'), `${setsDone}${small(state.outfits.length)}`],
    [t('osum.max'), `${upg.filter(p => oStatus(p) === 'max').length}${small(upg.length)}`], [t('osum.fairies'), `${fairiesRestored()}${small(4)}`]]
    .map(([l, n]) => `<div class="big"><b>${n}</b><span>${esc(l)}</span></div>`).join('');
  const open = store.get('oopen', {});
  let html = '', shown = 0;
  for (const set of state.outfits) {
    const list = set.pieces.filter(p => {
      const st = oStatus(p);
      if (state.omode === 'missing' && st !== 'missing') return false;
      if (state.omode === 'have' && st === 'missing') return false;
      if (state.omode === 'upgrade' && !((st === 'have' || st === 'stored') && maxLevel(p) > 0)) return false;
      if (!q) return true;
      const hay = [p.name, set.name, p.effect, ...p.sources.map(s => `${s.who || ''} ${s.place || ''} ${s.text || ''}`)].join(' ');
      return hay.toLowerCase().includes(q);
    });
    if (!list.length) continue;
    shown += list.length;
    const got = set.pieces.filter(p => oState(p)[0] >= 0).length;
    html += `<details class="qgroup" data-set="${esc(set.name)}" ${open[set.name] !== false ? 'open' : ''}><summary>${esc(set.name)}<span class="n">${esc(t('outfits.groupHave', { have: got, all: set.pieces.length }))}</span></summary>`;
    for (const p of list) {
      const st = oStatus(p), [ever, now] = oState(p);
      const quest = outfitQuest(p);
      const meta = [t('oslot.' + p.slot), p.effect, p.bonus ? t('outfit.bonus') : ''].filter(Boolean).join(' · ');
      const carried = now > 0 ? t('outfit.carried', { n: now }) : st === 'stored' && maxLevel(p) > 0 ? t('outfit.everHad', { n: ever }) : '';
      html += `<div class="quest outfit ${st} ${state.openOutfit === p.id ? 'open' : ''}" data-id="${esc(p.id)}">
        <div class="orow">${outfitImg(p, 'oimg')}<div class="ocol">
        <div class="t"><b>${esc(p.name)}</b>${stars(Math.max(ever, 0), maxLevel(p))}<span class="chip ${st}">${esc(OSTATUS[st])}</span></div>
        <div class="meta">${esc(meta)}</div></div></div>
        <div class="body">${p.icon ? outfitImg(p, 'obig') : ''}${carried ? `<div class="need">${esc(carried)}</div>` : ''}
          <div class="sec">${esc(t('outfit.howTo'))}</div>
          ${p.sources.length ? p.sources.map((s, i) => sourceHtml(p, s, i)).join('') : `<div class="src">${esc(t('outfit.unknown'))}</div>`}
          ${quest ? `<div class="src">${esc(t('outfit.quest', { quest: quest.name, status: QSTATUS[qStatus(quest)[0]] }))}</div>` : ''}
          ${upgradesHtml(p)}</div></div>`;
    }
    html += '</details>';
  }
  el.innerHTML = shown ? html : `<div class="empty">${esc(q ? t('outfits.noneSearch') : t('outfits.none'))}</div>`;
}

// The source picked with "Show on map": its markers on the layer shown (sky, surface or depths)
let outfitShown = null;
function renderOutfitMarkers() {
  clearPins(items.outfits);
  const p = outfitShown && pieces().find(x => x.id === outfitShown.id);
  const s = p && p.sources[outfitShown.i];
  if (!s) return;
  for (const pt of s.points || []) {
    if (layerOf(pt[1]) !== state.layer) continue;
    const m = pin(ptXY(pt), 'omk', '★', 22, 1100);
    stackable(m, { icon: '<b class="o">★</b>', name: p.name, kind: t('tab.outfits'), st: '', at: ptPos(pt), body: () => `<div class="row">${esc(sourceWhere(s))}</div>`,
      pop: () => `<div class="pop opop">${outfitImg(p, 'pimg')}<div><h3>${esc(p.name)}</h3><div class="row">${esc(sourceWhere(s))}</div></div></div>` });
    items.outfits.push(m);
  }
}

function showOutfitSource(id, i) {
  const p = pieces().find(x => x.id === id);
  const s = p && p.sources[i];
  if (!s || !s.points || !s.points.length) return;
  outfitShown = { id, i };
  // the layer with most of the spots (TotK's Bargainer Statues: one at Lookout Landing, six in the Depths), and only
  // the spots on it; the others show when you switch layers
  const count = {};
  for (const pt of s.points) count[layerOf(pt[1])] = (count[layerOf(pt[1])] || 0) + 1;
  const layer = Object.keys(count).sort((a, b) => count[b] - count[a] || (b === state.layer) - (a === state.layer))[0];
  const pts = s.points.filter(pt => layerOf(pt[1]) === layer);
  if (layer !== state.layer) setLayer(layer); else renderOutfitMarkers();
  flyToPoints(pts, 0.6);
  if (window.innerWidth <= 760) document.body.classList.remove('panel-open');
}

$('#outfits').addEventListener('click', e => {
  const go = e.target.closest('.goto');
  if (go) { e.stopPropagation(); showOutfitSource(go.dataset.id, Number(go.dataset.src)); return; }
  const card = e.target.closest('.outfit');
  if (card) { state.openOutfit = state.openOutfit === card.dataset.id ? null : card.dataset.id; renderOutfits(); }
});
$('#outfits').addEventListener('toggle', e => {
  const d = e.target.closest('.qgroup');
  if (!d) return;
  const open = store.get('oopen', {}); open[d.dataset.set] = d.open; store.set('oopen', open);
}, true);

function setTab(tab) {
  state.tab = tab; store.set('tab', tab);
  document.body.classList.toggle('tab-quests', tab === 'quests');
  document.body.classList.toggle('tab-outfits', tab === 'outfits');
  document.querySelectorAll('#tabs button').forEach(b => b.classList.toggle('on', b.dataset.tab === tab));
  $('#search').placeholder = t(tab === 'quests' ? 'search.quests' : tab === 'outfits' ? 'search.outfits' : 'search.map');
  $('#search').value = '';
  state.search = '';
  render();
  renderQuests();
  renderOutfits();
}

function setStatus(text, cls) { const s = $('#status'); s.textContent = text; s.className = 'status' + (cls ? ' ' + cls : ''); }

// ---------- data ----------
async function getJSON(url) {
  const r = await fetch(url, { cache: 'no-store' });
  const j = await r.json();
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j;
}

async function loadSlots() {
  renderSlots(await getJSON('/api/slots'));
}
function renderSlots(s) {
  const sel = $('#slot');
  const cur = state.slot;
  sel.innerHTML = `<option value="latest">${esc(t('slot.latest', { n: s.latest ?? '–' }))}</option>` +
    s.slots.map(x => `<option value="${x.slot}" ${x.error ? 'disabled' : ''}>${esc(t('slot.item', { n: x.slot,
      info: x.error ? t('slot.unreadable') : fmtTime(x.playtime), date: new Date(x.mtime * 1000).toLocaleString(LOCALE) }))}</option>`).join('');
  sel.value = [...sel.options].some(o => o.value === String(cur)) ? String(cur) : 'latest';
  if (state.slot !== sel.value) { state.slot = sel.value; sendWatch(); }   // (its save is gone)
}

async function loadProgress() {
  showProgress(await getJSON('/api/progress?slot=' + encodeURIComponent(state.slot)));
}
function showProgress(p) {
  const same = state.progress && p.slot === state.progress.slot && p.mtime === state.lastMtime;
  if (!same) {   // (sent again on reconnecting)
    state.progress = p;
    state.lastMtime = p.mtime;
    renderSummary(); renderLegend(); render(); renderQuests(); renderQuestTargets(); renderOutfits();
  }
  setStatus(t('status.live', { n: p.slot, time: new Date(p.mtime * 1000).toLocaleTimeString(LOCALE) }), 'live');
}

// What the page shows is pushed over one WebSocket (/ws, core/api/push.py) as it changes: the save slots, the
// progress in the chosen slot, Link's live position and the setup job. The page says what it watches: in the address
// as it connects, then in a message whenever that changes. Gone (the app closed or restarting): try again, slower.
const RECONNECT_MS = [500, 1000, 2000, 4000];
const push = { socket: null, tries: 0 };
const watching = () => ({ slot: state.slot, live: !!(state.liveOn && GAME.live) });
function sendWatch() {
  if (push.socket && push.socket.readyState === WebSocket.OPEN) push.socket.send(JSON.stringify(watching()));
}
function connectPush() {
  const w = watching();
  const ws = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws?` +
    new URLSearchParams({ slot: w.slot, live: w.live ? '1' : '0' }));
  push.socket = ws;
  ws.onopen = () => { push.tries = 0; };
  ws.onmessage = e => onPush(JSON.parse(e.data));
  ws.onclose = () => {
    push.socket = null;
    setStatus(t('status.notRunning'), 'err');
    if (GAME.live && state.liveOn) setLive(null, 'missing');
    setTimeout(connectPush, RECONNECT_MS[Math.min(push.tries++, RECONNECT_MS.length - 1)]);
  };
}
const PUSHED = {
  slots: renderSlots,
  progress: showProgress,
  live: showLive,
  job: onJob,
  error: m => setStatus(t('status.cannotRead', { error: tMsg(m.error) }), 'err'),
  setup: () => { if (!REMOTE && $('#setup').hidden) { setStatus(t('status.setup')); openSetup(true); } },
};
function onPush(m) {
  const show = PUSHED[m.type];
  if (show) show(m);
}
function onJob(j) {
  if (setup.watching) { setup.pushed = true; showJob(j); }
  if (!j.upgrade) return;   // a background update of the map data (e.g. first start after an app update)
  if (j.running) setStatus(`${tMsg(j.message)} ${Math.round(j.progress * 100)}%`);
  else if (state.upgrading && j.done) { location.reload(); return; }
  state.upgrading = j.running;
}

// ---------- UI wiring ----------
function setLayer(l) {
  state.layer = l; store.set('layer', l);
  for (const k in overlays) overlays[k].setVisible(k === l);
  document.querySelectorAll('#layers button[data-layer]').forEach(b => b.classList.toggle('on', b.dataset.layer === l));
  render();
  renderQuestTargets();
  renderOutfitMarkers();
}

document.querySelectorAll('#layers button[data-layer]').forEach(b => b.onclick = () => setLayer(b.dataset.layer));
// Link button: fly to Link. While the game is live it also keeps the map on him as he moves (the button stays lit),
// until it is clicked again, the map is dragged, or the live position ends.
function setFollow(on) {
  state.follow = on;
  $('#find-link').classList.toggle('on', on);
  $('#find-link').title = t(on ? 'link.following' : state.live ? 'link.titleLive' : 'link.title');
}
function focusLink() {
  const p = playerPos();
  if (!p) return;
  if (state.follow) { setFollow(false); return; }
  if (layerOf(p.y) !== state.layer) setLayer(layerOf(p.y));
  flyTo(toXY(p), Math.max(getZoom(), 1.5), 0.8);
  if (state.live) map.once('moveend', () => { if (state.live) setFollow(true); });
  else setTimeout(openPlayerPopup, 900);
}
$('#find-link').onclick = focusLink;
onDragStart.push(() => setFollow(false));
// (style.css: the live arrow's glide is off while the map moves, so it doesn't trail behind during a fly or zoom)
map.on('movestart', () => mapEl.classList.add('map-moving'));
map.on('moveend', () => mapEl.classList.remove('map-moving'));
document.querySelectorAll('#mode button').forEach(b => {
  b.classList.toggle('on', b.dataset.mode === state.mode);
  b.onclick = () => {
    state.mode = b.dataset.mode; store.set('mode', state.mode);
    document.querySelectorAll('#mode button').forEach(x => x.classList.toggle('on', x === b));
    render();
  };
});
$('#slot').onchange = e => { state.slot = e.target.value; store.set('slot', state.slot); sendWatch(); };   // (its progress comes at once)
let searchTimer;
$('#search').oninput = e => { clearTimeout(searchTimer); searchTimer = setTimeout(() => { state.search = e.target.value; render(); renderQuests(); renderOutfits(); }, 150); };
document.querySelectorAll('#tabs button').forEach(b => b.onclick = () => setTab(b.dataset.tab));
document.querySelectorAll('#qmode button').forEach(b => {
  b.classList.toggle('on', b.dataset.q === state.qmode);
  b.onclick = () => {
    state.qmode = b.dataset.q; store.set('qmode', state.qmode);
    document.querySelectorAll('#qmode button').forEach(x => x.classList.toggle('on', x === b));
    renderQuests();
  };
});
document.querySelectorAll('#omode button').forEach(b => {
  b.classList.toggle('on', b.dataset.o === state.omode);
  b.onclick = () => {
    state.omode = b.dataset.o; store.set('omode', state.omode);
    document.querySelectorAll('#omode button').forEach(x => x.classList.toggle('on', x === b));
    renderOutfits();
  };
});
$('#qtargets').checked = state.qtargets;
$('#qtargets').onchange = e => { state.qtargets = e.target.checked; store.set('qtargets', state.qtargets); renderQuestTargets(); };
$('#qstarts').checked = state.qstarts;
$('#qstarts').onchange = e => { state.qstarts = e.target.checked; store.set('qstarts', state.qstarts); renderQuestTargets(); };
$('#qsecrets').checked = state.qsecrets;
$('#qsecrets').onchange = e => { state.qsecrets = e.target.checked; store.set('qsecrets', state.qsecrets); renderQuests(); renderQuestTargets(); };
$('#all-on').onclick = () => { state.off.clear(); store.set('off', []); renderLegend(); render(); };
$('#all-off').onclick = () => { LEGEND.forEach(c => state.off.add(c.key)); state.off.add(UNK); store.set('off', [...state.off]); renderLegend(); render(); };
$('#panel-toggle').onclick = () => document.body.classList.toggle('panel-open');
// On small screens the open panel covers the ☰ button: close with ×, by tapping the map beside it, or Esc.
const closePanel = () => document.body.classList.remove('panel-open');
$('#panel-close').onclick = closePanel;
$('#panel-scrim').onclick = closePanel;
addEventListener('keydown', e => { if (e.key === 'Escape') closePanel(); });

// ---------- setup / settings ----------
async function post(url, body) {
  const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Hyrule-Progress': '1' }, body: JSON.stringify(body || {}) });
  const j = await r.json();
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j;
}

const setup = { selected: null, candidates: [], firstRun: false, watching: false, pushed: false };

function badgeHtml(info) {
  const b = [];
  b.push(info.exe || info.game ? `<span class="badge ok">${esc(info.game_name || GAME.port)}</span>` : `<span class="badge warn">${esc(t('badge.saveOnly'))}</span>`);
  b.push(info.slots ? `<span class="badge ok">${esc(tn('badge.slots', info.slots))}</span>` : `<span class="badge warn">${esc(t('badge.noSaves'))}</span>`);
  b.push(info.game ? `<span class="badge ok">${esc(t('badge.quests'))}</span>` : `<span class="badge warn">${esc(t('badge.noQuests'))}</span>`);
  return `<div class="badges">${b.join('')}</div>`;
}

function renderCandidates() {
  const el = $('#cands');
  const list = [...setup.candidates];
  if (setup.selected && !list.some(c => c.path.toLowerCase() === setup.selected.path.toLowerCase())) list.unshift(setup.selected);
  if (!list.length) {
    el.innerHTML = `<div class="muted">${t('setup.noneFound')}</div>`;
  } else {
    el.innerHTML = list.map((c, i) => `<button class="cand ${setup.selected && setup.selected.path === c.path ? 'sel' : ''}" data-i="${i}">
      <span class="radio"></span><span><div class="p">${esc(c.path)}</div>${badgeHtml(c)}</span></button>`).join('');
    el.querySelectorAll('.cand').forEach(b => b.onclick = () => { selectFolder(list[+b.dataset.i]); });
  }
}

function selectFolder(info) {
  setup.selected = info;
  renderCandidates();
  const ch = $('#choice');
  ch.hidden = !(info && info.notes && info.notes.length);
  ch.innerHTML = info && info.notes ? info.notes.map(n => `<div class="note">${esc(tMsg(n))}</div>`).join('') : '';
  $('#setup-go').disabled = !(info && info.ok);
}

// ---------- new versions (the server asks GitHub; see server.Updates)
function renderUpdate(u) {
  const v = u.latest && u.latest.version;
  $('#update').hidden = !(u.newer && store.get('updateSkip', null) !== v);
  if (v) {
    $('#update-text').textContent = t('update.available', { v });
    $('#update-link').href = u.latest.url;
  }
  $('#update-on').checked = !!u.enabled;
  $('#update-msg').textContent = !u.enabled ? ''
    : u.newer ? t('update.available', { v }) + ' ' + t('update.current', { v: u.current })
    : v ? t('update.latest', { v: u.current })
    : u.error ? t('update.failed') : t('update.checking');
}
async function checkUpdate() {
  if (REMOTE) return;
  try { renderUpdate(await getJSON('/api/update')); } catch {}
}
$('#update-skip').onclick = () => {   // hidden until a version newer than this one
  getJSON('/api/update').then(u => { if (u.latest) store.set('updateSkip', u.latest.version); $('#update').hidden = true; }).catch(() => {});
};
$('#update-on').onchange = async e => {
  try { renderUpdate(await post('/api/update', { enabled: e.target.checked })); } catch {}
  setTimeout(checkUpdate, 4000);   // the check itself runs in the background
};
if (!REMOTE) { setTimeout(checkUpdate, 4000); setInterval(checkUpdate, 30 * 60 * 1000); }

// ---------- Play: start Savage Wind with its control port (server.Game); the page never says which file
state.game = null;
async function loadGame() {
  if (REMOTE || !GAME.live) return;
  try { state.game = await getJSON('/api/game'); } catch { state.game = null; }
  renderGame();
}
// The game chip at the top of the map, next to Link: ▶ Play (asks for savagewind.exe first when it isn't known yet),
// Starting…, Load a save (the game answers, no save loaded) or Live (following; a click centres on Link).
function gameChip() {
  if (state.live) return 'live';
  if (state.liveOn && state.liveReason === 'not_in_world') return 'open';
  if (state.gameStarting) return 'starting';
  return 'play';
}
function renderGame() {
  const g = state.game;
  const chip = gameChip(), b = $('#play-game');
  b.hidden = REMOTE || !GAME.live;
  b.dataset.state = chip;
  b.disabled = chip === 'starting';
  b.querySelector('span').textContent = t('game.chip.' + chip);
  b.title = t('game.chipTitle.' + chip);
  $('#game-play').disabled = !g || !!state.gameStarting;
  if (state.gameMsg) $('#game-msg').textContent = state.gameMsg;
  else $('#game-msg').textContent = !g ? '' : g.exe ? t('game.exe', { path: g.exe }) : t('game.none');
}
let toastTimer = null;
function toast(msg) {
  const el = $('#toast');
  el.textContent = msg; el.hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { el.hidden = true; }, 8000);
}
async function chooseGame() {
  state.gameMsg = t('setup.browseNote'); renderGame();
  try { state.game = await post('/api/game/choose', {}); state.gameMsg = ''; }
  catch (e) { state.gameMsg = tMsg(e.message); toast(state.gameMsg); }
  renderGame();
  return state.game && state.game.exe;
}
async function playGame() {
  if (!state.game) await loadGame();
  if (!(state.game && state.game.exe)) {   // not known yet: pick it once, then start
    toast(t('game.pickFirst'));
    if (!await chooseGame()) return;
  }
  state.gameStarting = true; state.gameMsg = t('game.starting'); renderGame();
  try {
    state.game = await post('/api/game/start', {});
    if (!state.liveOn) { state.liveOn = true; store.set('live', true); $('#live-on').checked = true; }
    toast(t('game.starting'));
    watchLive();
    setTimeout(() => { state.gameStarting = false; state.gameMsg = ''; renderGame(); }, 20000);   // time to load
  } catch (e) {
    state.gameStarting = false; state.gameMsg = tMsg(e.message); toast(state.gameMsg);
  }
  renderGame();
}
$('#play-game').onclick = () => {
  const chip = gameChip();
  if (chip === 'live') { if (!state.follow) focusLink(); }
  else if (chip === 'open') toast(t('game.chipTitle.open'));
  else if (chip === 'play') playGame();
};
$('#game-play').onclick = playGame;
$('#game-choose').onclick = chooseGame;
if (REMOTE) $('#game-play').closest('.game-row').hidden = true;

// ---------- Live position switch (Settings)
$('#live-on').checked = state.liveOn;
$('#live-on').onchange = e => {
  state.liveOn = e.target.checked;
  store.set('live', state.liveOn);
  watchLive();
};
renderLiveStatus();

// ---------- Open on your phone
function renderLan(st) {
  // Settings section and the floating phone button's popup show the same thing
  $('#share-btn').classList.toggle('on', !!st.enabled);
  $('#share-off').hidden = !!st.enabled;
  $('#share-box').hidden = !st.enabled;
  $('#share-qr').innerHTML = st.qr || '';
  $('#share-url').textContent = st.url || '';
  $('#share-msg').hidden = !st.error;
  $('#share-msg').textContent = tMsg(st.error) || '';
  $('#lan-on').checked = !!st.enabled;
  $('#lan-box').hidden = !st.enabled;
  $('#lan-qr').innerHTML = st.qr || '';
  $('#lan-url').textContent = st.url || '';
  $('#lan-msg').hidden = !st.error;
  $('#lan-msg').textContent = tMsg(st.error) || '';
  $('#lan-markers').checked = !!st.markers;
}
$('#lan-markers').onchange = async e => {
  try { renderLan(await post('/api/lan/markers', { enabled: e.target.checked })); }
  catch (err) { e.target.checked = !e.target.checked; $('#lan-msg').hidden = false; $('#lan-msg').textContent = tMsg(err.message); }
};
async function setLan(enabled) {
  const btn = enabled ? $('#share-on') : $('#share-stop'), label = btn.textContent;
  btn.disabled = true;
  btn.textContent = enabled ? t('share.turningOn') : t('share.turningOff');
  try { renderLan(await post('/api/lan', { enabled })); }
  catch (err) { renderLan({ enabled: false, error: err.message }); }
  finally { btn.disabled = false; btn.textContent = label; }
}
$('#lan-on').onchange = e => setLan(e.target.checked);
$('#share-on').onclick = () => setLan(true);
$('#share-stop').onclick = () => setLan(false);
function showShare(open) {
  $('#share-pop').hidden = !open;
  $('#share-btn').setAttribute('aria-expanded', String(open));
  if (open) getJSON('/api/lan').then(renderLan).catch(e => renderLan({ enabled: false, error: e.message }));
}
$('#share-btn').onclick = () => showShare($('#share-pop').hidden);
$('#share-close').onclick = () => showShare(false);
addEventListener('keydown', e => { if (e.key === 'Escape' && !$('#share-pop').hidden) showShare(false); });
$('#share-btn').hidden = REMOTE;   // the phone itself doesn't need it
if (!REMOTE) getJSON('/api/lan').then(st => $('#share-btn').classList.toggle('on', !!st.enabled)).catch(() => {});

async function openSetup(firstRun) {
  setup.firstRun = firstRun;
  $('#setup').hidden = false;
  $('#setup-close').hidden = firstRun;
  $('#setup-go').textContent = firstRun ? t('setup.go') : t('setup.save');
  $('#setup-title').textContent = firstRun ? t('setup.title') : t('settings');
  $('#setup-error').hidden = true;
  $('#job').hidden = true;
  $('#cands').innerHTML = `<div class="muted">${esc(t('setup.looking'))}</div>`;
  const dataNote = (dir, portable) => { $('#data-note').innerHTML = t('setup.dataNote', { dir: `<code id="data-dir">${esc(dir)}</code>` + (portable ? ' ' + esc(t('setup.portable')) : '') }); };
  dataNote('');
  try {
    const st = await getJSON('/api/setup?scan=1');
    dataNote(st.data_dir, st.portable);
    $('#setup-foot').textContent = t('setup.version', { v: st.version }) + (st.install ? t('setup.folder', { path: st.install.path }) : '');
    setup.candidates = st.candidates || [];
    setup.current = st.ready && st.install ? st.install.path : null;
    $('#rebuild-row').hidden = firstRun || !setup.current;
    $('#lan-step').hidden = firstRun;
    $('#live-step').hidden = firstRun || !GAME.live;
    if (!firstRun) loadGame();
    if (!firstRun) getJSON('/api/lan').then(renderLan).catch(() => {});
    checkUpdate();
    renderLang(st.lang);
    if (st.games) renderGames(st.games);
    selectFolder(st.install && st.install.ok ? st.install : (setup.candidates[0] || null));
    if (st.job.running) watchJob();
  } catch (e) {
    $('#cands').innerHTML = `<div class="err">${esc(tMsg(e.message))}</div>`;
  }
}

// The game shown (Settings): each game keeps its own map, markers and settings, so the page reloads with the other.
function renderGames(games) {
  $('#game-step').hidden = games.length < 2;
  $('#game-sel').innerHTML = games.map(g =>
    `<option value="${esc(g.id)}">${esc(g.set_up ? g.name : t('games.notSetUp', { name: g.name }))}</option>`).join('');
  $('#game-sel').value = (games.find(g => g.shown) || games[0]).id;
  $('#games-msg').hidden = true;
}
$('#game-sel').onchange = async e => {
  $('#games-msg').hidden = true;
  try {
    await post('/api/games/show', { id: e.target.value });
    location.reload();
  } catch (err) {
    $('#games-msg').hidden = false;
    $('#games-msg').textContent = tMsg(err.message);
  }
};

// Language of the game text (names, quests): built from the game files in that language.
function renderLang(l) {
  if (!l) return;
  const name = code => (l.options.find(o => o[0] === code) || [code, code])[1];
  $('#lang-sel').innerHTML = [`<option value="auto">${esc(t('lang.auto', { name: name(l.game) }))}</option>`,
    ...l.options.map(([code, label]) => `<option value="${esc(code)}">${esc(label)}</option>`)].join('');
  $('#lang-sel').value = l.setting;
  $('#lang-msg').hidden = true;
}
$('#lang-sel').onchange = async e => {
  $('#lang-msg').hidden = true;
  try {
    await post('/api/lang', { lang: e.target.value });
    const st = await getJSON('/api/setup');
    if (st.job.running) watchJob();   // rebuilding names and quests in the new language, then reloads
    else if (st.lang && st.lang.effective !== I18N.lang) location.reload();   // nothing to rebuild (e.g. not set up yet)
  } catch (err) {
    $('#lang-msg').hidden = false;
    $('#lang-msg').textContent = tMsg(err.message);
  }
};

$('#browse').onclick = async () => {
  $('#browse-note').textContent = t('setup.browseNote');
  try {
    const r = await post('/api/setup/browse', { initial: setup.selected && setup.selected.path });
    if (r.info) selectFolder(r.info);
  } catch (e) {
    $('#browse-note').textContent = tMsg(e.message);
    return;
  }
  $('#browse-note').textContent = '';
};

function watchJob() {   // the setup dialog shows the job pushed (onJob) until it ends
  $('#job').hidden = false;
  $('#setup-go').disabled = true;
  $('#rebuild').disabled = true;
  setup.watching = true;
  setup.pushed = false;
  if (!push.socket) connectPush();
  // where it is now, in case it ended before this was called (the socket sends a job only when it changes)
  getJSON('/api/setup').then(st => { if (setup.watching && !setup.pushed) showJob(st.job); }).catch(() => {});
}
function showJob(j) {
  $('#job-bar').style.width = `${Math.round(j.progress * 100)}%`;
  $('#job-msg').textContent = tMsg(j.message) || '';
  if (j.running) return;
  setup.watching = false;
  if (j.error) {
    $('#setup-error').hidden = false;
    $('#setup-error').textContent = tMsg(j.error);
    $('#setup-go').disabled = false;
    $('#setup-go').textContent = t('setup.retry');
    $('#rebuild').disabled = false;
  } else if (j.done) {
    $('#job-msg').textContent = j.warning ? t('setup.readyWarn', { warning: tMsg(j.warning) }) : t('setup.ready');
    setTimeout(() => location.reload(), j.warning ? 2500 : 700);
  }
}

// Rebuild: the whole setup again with the folder already set up (e.g. after the game files changed).
$('#rebuild').onclick = async () => {
  $('#setup-error').hidden = true;
  try {
    await post('/api/setup/rebuild', {});
    watchJob();
  } catch (e) {
    $('#setup-error').hidden = false;
    $('#setup-error').textContent = tMsg(e.message);
  }
};

$('#setup-go').onclick = async () => {
  if (!setup.selected) return;
  // Settings with the same, already set up folder: nothing to rebuild, just close.
  if (!setup.firstRun && setup.current && setup.selected.path === setup.current) { $('#setup').hidden = true; return; }
  $('#setup-error').hidden = true;
  try {
    await post('/api/setup/apply', { path: setup.selected.path });
    watchJob();
  } catch (e) {
    $('#setup-error').hidden = false;
    $('#setup-error').textContent = tMsg(e.message);
  }
};
$('#setup-close').onclick = () => { $('#setup').hidden = true; };
$('#open-settings').onclick = () => openSetup(false);
$('#open-settings').hidden = REMOTE;   // settings stay on the PC
// Inside the app's own window (server.run_window opens /?app=1) closing the window quits, so there's no
// Quit button; "Open in browser" shows the same map in the browser (e.g. on a second screen).
const IN_APP = new URLSearchParams(location.search).has('app');
$('#quit').hidden = IN_APP;
$('#open-browser').hidden = !IN_APP;
$('#open-browser').onclick = () => post('/api/open-browser').catch(() => {});
$('#quit').onclick = async () => {
  try { await post('/api/quit'); } catch {}
  document.body.insertAdjacentHTML('beforeend', `<div class="bye"><div><h2>${esc(t('bye.title'))}</h2><p>${esc(t('bye.text'))}</p></div></div>`);
};

// ---------- Mini map (#5, app window only): the window shrinks to a corner of the screen and stays on top of the
// game (server.Ui.set_view: size, place, on top), showing only the map following Link and the zoom buttons. Back to
// the full window with the button at the top right, or Esc. The browser (and the packaged Linux build, which always
// uses it) has no window to shrink: no button there.
const MINI_REFOLLOW_MS = 5000;   // dragged away in the mini map: back on Link after this long (or at the next save)
let miniBusy = false, miniTimer = null;
$('#mini-btn').hidden = !IN_APP || REMOTE;
function isMini() { return document.body.classList.contains('mini'); }
function showMini(on) {
  document.body.classList.toggle('mini', on);
  if (on) { closePanel(); showShare(false); }
}
async function setMini(on) {
  if (miniBusy || isMini() === on) return;
  miniBusy = true;
  clearTimeout(miniTimer);
  closePopup();
  showMini(on);
  try { await post('/api/window', { mode: on ? 'mini' : 'normal' }); }
  catch (e) { showMini(!on); toast(tMsg(e.message)); }
  finally { miniBusy = false; }
  // the window has its new size now: let the map fill it, then go to Link
  setTimeout(() => { map.updateSize(); if (isMini()) miniFollow(); }, 200);
}
const miniKey = p => `${p.x},${p.y},${p.z}`;
let miniAt = null, miniDragged = 0;
// Centre on Link (live, or where the game last saved), on his layer, and while the game is live keep following him.
// True if that changed the layer (setLayer draws everything again).
function miniFollow() {
  const p = playerPos();
  if (!isMini() || !p) return false;
  miniAt = miniKey(p);
  const moved = layerOf(p.y) !== state.layer;
  if (moved) setLayer(layerOf(p.y));
  view.setCenter(toXY(p));
  view.setResolution(resOf(Math.max(getZoom(), 1)));
  if (state.live) setFollow(true);
  return moved;
}
// Before each renderPlayer while the game isn't live: Link has moved (a new save), so follow him, unless the map was
// just dragged.
function miniTrack() {
  if (!isMini() || state.live) return false;
  const p = playerPos();
  if (!p || miniKey(p) === miniAt) return false;
  const wait = miniDragged + MINI_REFOLLOW_MS - Date.now();
  clearTimeout(miniTimer);
  if (wait > 0) { miniTimer = setTimeout(renderPlayer, wait); return false; }
  return miniFollow();
}
onDragStart.push(() => { miniDragged = Date.now(); });
onDragEnd.push(() => {
  miniDragged = Date.now();
  clearTimeout(miniTimer);
  if (isMini() && state.live) miniTimer = setTimeout(() => { if (isMini() && state.live && !state.follow) miniFollow(); }, MINI_REFOLLOW_MS);
});
$('#mini-btn').onclick = () => setMini(true);
$('#mini-back').onclick = () => setMini(false);
$('#mini-back').ondblclick = () => setMini(false);
addEventListener('keydown', e => { if (e.key === 'Escape' && isMini()) setMini(false); });

(async function init() {
  try {
    const st = await getJSON('/api/setup');
    if (!st.ready && REMOTE) { setStatus(t('status.remoteNotSetUp'), 'err'); return; }
    if (!st.ready) { setStatus(t('status.setup')); await openSetup(true); return; }
    await setupBaseMaps();
    state.data = await getJSON('/data/map_data.json');
    try { state.quests = (await getJSON('/data/quests.json')).quests; } catch { state.quests = null; }
    $('#qsecrets').closest('label').hidden = !(state.quests || []).some(q => q.steps.some(s => s.goal));
    try { const o = await getJSON('/data/outfits.json'); state.outfits = o.sets; state.outfitStamp = o.built || 0; } catch { state.outfits = null; }
    setTab(state.tab);
    setLayer(state.layer);
    await loadMine();
    renderLegend(); renderSummary();
    await loadSlots();
    await loadProgress();
    // reloaded while mini (e.g. a language change): stay mini
    if (IN_APP && !REMOTE && (await getJSON('/api/window')).view === 'mini') { showMini(true); miniFollow(); }
  } catch (e) {
    setStatus(t('status.error', { error: tMsg(e.message) }), 'err');
  }
  connectPush();
  watchLive();
  loadGame();
})();
