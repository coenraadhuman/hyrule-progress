// The shapes of what the app sends the page: the map data, quests and outfits built at setup from the player's own
// game files (build_mapdata.py, build_quests.py, build_outfits.py), and a save's progress (core/progress.py).

export interface Pos {
  x: number;
  y: number;
  z: number;
}
// a spot that may have no height (picked on the map)
export interface Spot {
  x: number;
  y: number | null;
  z: number;
}
// a spot in the quest and outfit lists: [x, y, z]
export type Pt = [number, number, number];

interface KorokPath {
  start?: Pos;
  end?: Pos;
  loop?: Pos[];
  flowers?: { position: Pos }[];
}

// One marker's thing in map_data.json; most fields only on some kinds.
export interface Place {
  position: Pos;
  internal_name?: string;
  display_name?: string;
  type?: string;
  kind?: string;
  drop?: string;
  number?: number;
  subtitle?: string;
  photo?: string;
  place?: string;
  hint?: string;
  seal?: string;
  seal_quest?: string;
  necklace?: string[];
  drops?: string[];
  last?: boolean;
  route?: [number, number][][];
  layer?: string; // shown on this layer, whatever its height
  path?: KorokPath;
  dlc?: boolean; // only the DLC puts it there
}

export interface Region {
  position: Pos;
  name: string;
  kind?: string;
  level: number;
}

// map_data.json: a list of places per category (Cat.data), the region names and when it was built
export type MapData = Record<string, unknown> & { region_names?: Region[]; meta?: { built?: number; dlc?: boolean } };

// [status, step reached, ..., the step after it (BotW's saves say which)]
export type QuestState = [string, string, unknown?, string?];
type Flags = (boolean | number)[];

export interface Player extends Pos {
  heading?: number;
}

export interface Progress {
  slot: number;
  mtime: number;
  playtime: number;
  done: Record<string, Flags>;
  found?: Record<string, Flags>;
  player?: Player | null;
  quests?: Record<string, QuestState>;
  outfits?: Record<string, [number, number]>;
  materials?: Record<string, number>;
}

interface QuestStep {
  name: string;
  text?: string;
  points?: Pt[];
  goal?: Pt[];
}

export interface Quest {
  id: string;
  name: string;
  category: string;
  giver?: string;
  region?: string;
  after?: string;
  requires?: { quests?: string[] };
  start?: { points?: Pt[]; exact?: boolean };
  steps: QuestStep[];
  dlc?: boolean;
}

export interface Source {
  type: string;
  who?: string;
  place?: string;
  text?: string;
  quest?: string;
  points?: Pt[];
  price?: number;
  currency?: string;
  rebuy?: boolean;
  later?: boolean;
}

interface Level {
  mats: [string, string, number][];
  rupees?: number;
}

export interface Piece {
  id: string;
  name: string;
  slot: string;
  effect?: string;
  bonus?: boolean;
  icon?: boolean;
  levels: Level[];
  sources: Source[];
  dlc?: boolean;
}

export interface OutfitSet {
  name: string;
  pieces: Piece[];
}

// your own markers (core/usermarkers.py)
export interface Mine {
  id: string;
  x: number;
  y: number | null;
  z: number;
  color: string;
  icon: string;
  title: string;
  note: string;
}
