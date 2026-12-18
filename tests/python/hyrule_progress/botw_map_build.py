"""map_data.json built from the made-up Breath of the Wild files (botw_map_files), with what the build said."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from hyrule_progress.games.botw import build_mapdata
from hyrule_progress.games.botw.gamefiles import Romfs


@dataclass(frozen=True)
class MapBuild:
    data: dict[str, Any]
    lines: list[str]
    assets: Path


def build_map(extracted: Path, assets: Path) -> MapBuild:
    lines: list[str] = []
    data = build_mapdata.build(Romfs(extracted), assets / 'map_data.json', 'USen', log=lines.append)
    assert json.loads((assets / 'map_data.json').read_text(encoding='utf-8')) == data
    return MapBuild(data, lines, assets)


def at(x: float, y: float = 0.0, z: float = 0.0) -> dict[str, float]:
    return {'x': x, 'y': y, 'z': z}
