# How it works

At setup the app reads the user's own game files (`build_mapdata.py`, `build_quests.py`, `build_outfits.py`,
`build_icons.py`, `maptiles.py`) into its data folder, then reads the save (`savefile.py`) whenever the game saves:
the operating system tells it of each write in the save folder (`core/changes.py`, through watchfiles), and it
pushes what changed to the page over a WebSocket (`core/api/push.py`).
Nothing taken from the game is in this repository.

This page is about *Breath of the Wild* (`src/python/hyrule_progress/games/botw/`). The readers it shares with *Tears of
the Kingdom* are in `core/` (`gamefiles.py`, `yaz0.py`, `texture.py`, `tiles.py`, `icons.py`); TotK's own modules are in
`games/totk/`, and [Tears of the Kingdom](totk.md) says what of them is still to be checked.

## What comes from where

| What | From the game files | Done when (save flag, CRC32 of the name in `game_data.sav`) |
|---|---|---|
| Map | `UI/MapTex/MainField/MapTex{,1,2}_<col>-<row>.sbmaptex` (Yaz0 BFRES, BC1; 3000, 840 and 300 px) | |
| Shrines | `Map/MainField/Static.smubin` `LocationMarker` `Icon: Dungeon` | `Clear_DungeonNNN`; found: `Location_DungeonNNN` |
| Sheikah Towers | `LocationMarker` `Icon: Tower` (`TowerNN`) | `MapTower_NN` |
| Divine Beasts | `LocationMarker` `Icon: Remains*` | `Clear_Remains<Name>` |
| Locations, Stables, Tech Labs | `LocationMarker` / `LocationPointer` with a `Location_*` save flag (`Icon: Hatago` stables, `Labo` labs) | that flag |
| Place names | marker names, and `Map/MainField/Location.smubin` for regions, lakes, mountains and forests | |
| Korok seeds | `Static.smubin` `KorokLocation`; the puzzle type from the actors linked to the hidden Korok ([below](#korok-puzzles)) | its `Flag` (`MainField_Npc_HiddenKorok*_<id>`) |
| Great Fairies | placed `Npc_DressFairy_0N` | `RevivalGreatFairy<N+1>` |
| Hinox, Talus, Molduga | placed `Enemy_Giant*`, `Enemy_Golem*`, `Enemy_Sandworm*`; a Hinox's necklace from `EquipItem1-5` | `MainField_IsDefeat_<actor>_<id>` |
| Chests | placed `TBox_*`, contents from `DropActor`; how it's hidden from its links (`StackLink`, `Freeze`, `IsInGround`...) | `MainField_<actor>_<id>` |
| Shrine hints | the entrance parts' links to the `LinkTag` that creates them, and the quest that sets its flag | |
| Captured Memories | placed `RememberTag` (`Demo126_0`...`Demo138_0`), photos `UI/Album/pict_NNN.jpg`, names in `LayoutMsg/PauseMenu_00` | `IsPlayed_Demo<NNN>_0` |
| Zora Stone Monuments | placed `FldObj_RockZoraRelief_A_M_NN_ma` | `ZoraRelief_Check_NN` |
| Malanya, Goddess Statues, cooking pots | placed actors | not tracked |
| Dragons | placed `Enemy_Dragon_<kind>`, routes from the rails named `Dragon_<kind>_*`, parts from the drop tables its `AIProgram` names in `DropTable/Enemy_Dragon.bdrop` | not tracked |
| Quests | `Quest/QuestProduct.sbquestpack` (in `TitleBG.pack`), texts `QuestMsg/QL_<quest>.msbt`; hidden goals where placed actors set a step's flag | each step's `NextFlag` |
| Outfits | `Actor/ActorInfo.product.sbyml`, shop lists (`.bshop`), mannequins, chests, pictures `UI/StockItem/<actor>.sbitemico` | `IsGet_<actor>` |

Placed actors are read from the 80 map sections (`Map/MainField/<A-J>-<1-8>_{Static,Dynamic}.smubin`, the DLC's
copies first). Lynels come back after every Blood Moon, so they're shown but not tracked.

## Game files (`gamefiles.py`, `core/gamefiles.py`, `core/yaz0.py`, `core/texture.py`)

- Savage Wind keeps the romfs extracted as plain files: `<data>/extracted/romfs`, DLC in `extracted/aoc1` (aoc2
  only has `System`). `Romfs` prefers the DLC copy of a path.
- `.s*` files are Yaz0, read by [oead](https://github.com/zeldamods/oead) (compiled), or by the app's own Python
  decoder where oead isn't built (Linux on ARM), about 30 times slower. `.pack` / `.ssarc` / `.sblarc`
  are SARC, little endian. BYML v2+ little endian. MSBT as in TotK. AAMP for shop lists and drop tables.
- `Pack/Bootup.pack`: `GameData/gamedata.ssarc` (45,027 flag names), `Map/MainField/Static.smubin`,
  `Layout/Common.sblarc`. `Pack/TitleBG.pack`: the 80 `_Static` map sections, `Quest/QuestProduct.sbquestpack`.
  `Pack/Bootup_<lang>.pack` -> `Message/Msg_<lang>.product.ssarc`: `StaticMsg/LocationMarker`, `StaticMsg/Dungeon`
  (shrine subtitles `DungeonNNN_sub`; the 16 Champions' Ballad shrines are named only here), `ActorType/*`
  (`<actor>_Name`), `QuestMsg/QL_<quest>` (`_Name`, step texts).
- DLC: `aoc1/Map/MainField/Static.smubin` (adds the 16 DLC shrines), loose `_Static` / `_Dynamic` sections and
  `aoc1/Pack/AocMainField.pack`.

## Map tiles (`maptiles.py`, `core/tiles.py`)

- `UI/MapTex/MainField/MapTex{,1,2,3}_<C>-<R>[_<n>].sbmaptex`: columns `Z, A-K` (west to east), rows `0-9`
  (north to south), 1000 world units each, same grid as TotK. 3000 / 840 / 300 / 135 px.
- The app draws 300 px (`02`), 840 px (`01`) and the game's full 3000 px (`00`). The 3000 px tiles are cut into
  4 x 4 pieces of 750 px (`surface/00/<col*4+i>-<row*4+j>.webp`, `meta.json` `pieces`): a whole one is 36 MB in the
  browser once decoded. The page adds each level on top from its zoom (01 from 1.25, 00 from 2.75) and zooms to 5
  when `meta.lods` has `00` (3 otherwise); a level cut into n x n is a layer with native zoom log2(n).
- Drawn in worker processes (spawn; `multiprocessing.freeze_support()` in `server.py` for the packaged app; if the
  pool can't start, the rest is drawn one by one). One 3000 px tile: Yaz0 0.02 s (0.94 MB -> 4.6 MB; 0.5 s in
  Python), deswizzle + BC1 0.35 s, WebP method 0 0.4 s (0.65 s at method 2, for files a third smaller). All 360
  tiles on a 4-core low-power CPU: 84 s with 4 workers (before the compiled Yaz0 and method 0). The 3000 px level is
  about 65 MB (49 MB at method 2); all built data about 75 MB.
- No suffix = fully revealed map; `_0` = unexplored blueprint; other numbers = partly revealed (tower region bits).
  `_<bits>-<n>` (Akkala, Eldin) look like a town's building stages and are left out.
- The blueprint is drawn too (`blueprint/surface/<lod>`), and what each Sheikah Tower uncovers
  (`towerregions.py`): bit i is `Tower<i+1>`. A tile two or more towers share has a version for every set of them,
  so at the 300 px level a pixel is a tower's where its own version (`_<1 << i>`) looks more like the uncovered tile
  than the blueprint. A tile one tower uncovers has no versions (about 30): it takes the tower most of its
  neighbours' facing edges belong to. Saved as a white-on-black PNG of the whole map per tower
  (`reveal/surface/Tower01.png`, 3600 x 3000, about 20 KB each), named in `meta.json` `reveal`. `UI/MapOpen/` holds
  the reveal animation around a tower, not the regions. The page lays the opened towers' masks together, shrunk to
  1800 px, in a worker (`map/maskworker.ts`, served as `mask-worker.js`), so the map keeps moving meanwhile; a browser
  without workers or `OffscreenCanvas` lays them on the page. Once they are laid the page stops asking for the tiles
  they leave out (`map/tilecover.ts`): the map's where no opened tower reaches, the blueprint's where the towers
  uncover all of a tile (on a save in progress, zooming in fetched 200 tiles before and 123 now). It doesn't wait
  for them when the page opens: decoding and shrinking the masks takes about 0.3 s, longer than the tiles it would
  save. Before the save is read the map stays cut away.
- Yaz0 -> BFRES with an embedded BNTX; BC1 sRGB, block linear. The BNTX isn't relocated: mip pointers are 0 and
  relative to the `BRTD` data (`BRTD + 0x10`).

## Save (`savefile.py`)

- `game_data.sav`: u32 version (0x4730 on 1.9.0), 0xFFFFFFFF, u32 1, then (u32 CRC32(name), u32 value) pairs
  sorted by hash. Vectors / strings / arrays: several pairs with the same hash.
- Link: `PlayerSavePos` (3 floats), only when `PlayerSavePosMapType` is `MainField`. Play time:
  `PlayReport_PlayTime` (seconds).
- Saves: `<data>/save/save_0/<slot>/game_data.sav` (slots 0-5, newest file wins).
- Outfits: `IsGet_<actor>` per upgrade level (kept after selling); the inventory `PorchItem` (64-byte strings) with
  counts in `PorchItem_Value1`.

## Quests (`build_quests.py`)

- 170 quests in the pack, 152 with an adventure log name. `Type`: `Main` (20), `Mini` = side quests (90, with the
  DLC's EX quests), `Sub` = shrine quests (42).
- Each step's `NextFlag` is set when the game reaches the step (the first one is `<quest>_Activated`). The log shows
  the text of the last step reached (`QL_<quest>_<MessageName>`); the map target is the next step's
  `IndicatorActors`. Done = the last saved step flag set. Not started = `<quest>_Ready`; otherwise not available.
- Hidden goals: where placed actors set a step's flag (`SaveFlag`), merged within 250 m; `Open_DungeonNNN` is the
  shrine itself. Only shown when that's one place, and not where a step already pins.

## Outfits (`build_outfits.py`, `armory.py`, `outfitfiles.py`, `outfitsources.py`)

- Armor = `Actor/ActorInfo.product.sbyml` actors with profile `ArmorHead/Upper/Lower`; each Great Fairy level is its
  own actor (`armorNextRankName`), with the materials for that level in `normal0ItemName0N/Num0N`. 107 pieces once
  upgrades, hood-down `_B` variants, the unnamed `Armor_5xx` test pieces and the second Snow Boots
  (`Armor_140_Lower`) are left out. The game has no set names: each set is named by what its pieces' names share
  (`core/outfitsets.py`).
- Pictures: `UI/StockItem/<actor>.sbitemico` (Yaz0 BFRES, one 144 px R8G8B8A8 sRGB texture), saved at 96 px.
- Where to get it: the `.bshop` shop lists (`ItemLookGetFlg` = sold only once found), armor shop mannequins
  (`Mannequin_*` `EquipArmorName1`, `ForSale` link to the shopkeeper), `TBox_*` chests on the map and in
  `Pack/DungeonNNN.pack` shrines. `Npc_DressFairy_0N` shop = ★N+1. Amiibo: the `Item_Amiibo_DropTable_NNN`
  actors' drop tables. Quest rewards and gifts: the event flows (`Event/*.sbeventpack`, `EventFlow/*.bfevfl`, read
  with [evfl](https://github.com/leoetlino/evfl)) that call a sub-flow with the piece in `CheckTargetActorName`; a
  flow is named after its quest (an Adventure Log quest id) or its NPC (`<actor>_Name` in ActorType, placed on the
  map). Flows that are neither (cutscenes, the old man's `Npc_King_Common`) are left out. A shop or chest is named
  after a town, stable or lab within 350 units of it, measured flat (Rito Village's shops sit high up its tower),
  or else the nearest named place (`core/outfitsources.py`). Decompressing the ~1,000 packs takes ~35 s of Python,
  so they're read in worker processes (`core/workers.py`).

## Live position (`core/livegame.py`, its replies read by `core/livereply.py`)

- A game whose PC port says where Link is gives it through `Game.live_position` (the core asks only that: `status`,
  `teleport`, `port`). Both games do: Savage Wind and TotK Recomp (0.6.0 and newer) speak the same protocol on the
  same default port, 7777. What differs is a `Dialect` in each game's `install.py`: the start of its place line
  (`swr:` or `totk:`), its error before a save is loaded (`No world loaded` or `No save loaded`), the setting that
  names another port, and whether it has `goto`. A reply counts only with its own game's place line, so the map of
  one game never follows the other. Each game's view (`core/view.py`) holds what it gives.
- The port answers text commands on 127.0.0.1, one JSON line each; a connection that starts with an HTTP request is
  closed. Savage Wind opens it with `SAVAGEWIND_CONTROL=<port>`; TotK Recomp with `TOTK_CONTROL=<port>` or its
  menu's *Connection for map apps*, which it keeps in `totk.ini`. The poller sends only `pos`: 4 Hz while a page
  watches it (over its WebSocket, or `/api/live`), stopping 6 s after the last ask; 1.5 s timeout; backoff 1 to 10 s.
- `pos` gives Link's x/y/z (same frame as the save position) and, in its `place` line, a yaw (0 along +z, 90 along
  +x): Savage Wind's camera, TotK Recomp's Link. heading = 180 - yaw, clockwise from map north. TotK has no layer
  field: the page picks the Sky, Surface or Depths from y (`layerOf`).
- Teleport sends `goto <x> <y+2> <z>` on its own connection, only from this PC (`/api/teleport`), and only for a
  port that has it: TotK Recomp's socket only reads, so `teleport` answers `no teleport` and the page has no
  Teleport buttons (`teleport: false` in its `game.ts`).
- ▶ Play starts the game with the variable in its environment only; the file is the game binary in the game folder
  or one picked in the file window (exe, .cmd/.bat, and Savage Wind's AppImage; TotK Recomp's AppImage is its setup,
  so it isn't taken). The page never sends a path.

## Korok puzzles

The hidden Korok (`Npc_HiddenKorokGround/Fly`) has no links of its own: a `LinkTagOr` `Create`s it, fed by the
puzzle's actors through `LinkTagAnd/Or/NAnd`, `SwitchTimeLag` and `ActorObserverTag` (watches for an actor,
`ActorName`). `Links.sources()` (`mapsections.py`) walks those links back from the Korok (skipping its respawn
link `CopyWaitRevival`) and collects the actors and watched names; first match wins:

| Found | Type | Count |
|---|---|---|
| Korok's own `IsHiddenKorokLiftAppear` | Lift the rock | 260 |
| `IsInvisibleKorok` + `LinksToRail` (no other links) | Moving light (its rail is the loop) | 39 |
| `FldObj_KorokGoal_A` (its `Reference` link = `FldObj_KorokStartingBlock_A`: the path) | Race to the goal | 51 |
| `Obj_Plant_Korok_A` with `IsLastKorokFlower`; each flower `Create`s the next (path) | Flower trail | 46 |
| `FldObj_KorokTarget_A` (balloon); a `FldObj_KorokPinwheel_A` within 10 m: Pinwheel balloons | Shoot the balloon / Pinwheel balloons | 27 / 44 |
| `Obj_KorokPot_A` (the acorn's pot); pinwheel within 10 m: Pinwheel acorns | Shoot the acorn / Pinwheel acorns | 43 / 10 |
| `FldObj_KorokStoneLift_A` (`GimmickSuccess`), the one loose stone among fixed `FldObj_KorokStone_A` | Complete the stone pattern | 66 |
| watched `Obj_LiftRock*_A` (the gap in a ring of `Obj_LiftRock*_Korok_A`) | Complete the rock circle | 92 |
| `IceWall` (`DeadUp`) | Melt the ice block | 18 |
| watched `Obj_KorokIronRock_A` | Metal cube puzzle | 16 |
| watched `FldObj_PushRock_A_M` / `FldObj_PushRock_Korok` / `FldObj_PushRockIron_A_M` / `Obj_BoxIron_A_M` | Block puzzle | 30 |
| watched `Item_Fruit_*` with an `Obj_KorokPlate_A` within 15 m | Offering plate | 23 |
| watched `Item_Fruit_*` with an apple tree, cactus, durian tree or palm within 20 m (one is missing its fruit) | Matching fruit trees | 23 |
| an `Area` with `Shape: Cylinder` (3 m wide, 7.6 m under the Korok, on the water) | Dive into the lily pads | 35 |
| 3 to 5 `Area` spheres with `Obj_Plant_KorokColor_A` patches of 1 to 5 flowers (`KorokFlowerColorNum`) | Flower patches in order | 11 |
| `IsAppearCheck` with only an `Area` sphere, or nothing, linked | Glowing light | 51 |
| `FidObj_TorchStand*` / `Obj_Plant_IvyBurn_A` / watched `BrokenSnowBall` | Light the torches / Burn the vines / Roll a snowball here | 1 / 1 / 2 |

Left untyped ("Korok seed", 11): 4 with an `ActorObserverByGroupTag` + `Area`, 2 with an `Area` among wooden fences
and `SwitchTimeLag`s, and one each watching 3 shields (`Weapon_Shield_021`, magnesis), 2 `Item_Boiled`,
2 `Item_Ore_G`, a sword (`DeadUp`) and an apple (`DeadUp`) with no plate or tree nearby.

## Checked against saves

- A public 100% save ([Torphedo/BOTW-CompletedSaveFile](https://github.com/Torphedo/BOTW-CompletedSaveFile) 1.0,
  game 1.6 format, kept out of the repo): Koroks 900/900, shrines 136/136, towers 15/15, Divine Beasts 4/4,
  locations 164/164, Great Fairies 4/4, Hinoxes 40/40, Taluses 40/40, Moldugas 4/4, quests 151 done with only
  "Destroy Ganon" open. The Champions' Ballad's Igneo Talus Titan (`Enemy_Golem_Fire_R`) and Molduking
  (`Enemy_SandwormR`) have an `IsDefeat` flag that stays 0 even at 100%, so they're left out. Chests: 372 of 1,281
  opened (100% doesn't need chests; chest flags never reset). Outfits: 83 of 107 found, 46 of 71 fully upgraded.
- Early-game saves: Koroks, shrines, towers and the current quest step match the game.
