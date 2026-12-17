"""The made-up Breath of the Wild extracted folder, and the map data built from it."""

from pathlib import Path

import pytest
from botw_map_build import MapBuild, build_map
from botw_map_files import map_files


@pytest.fixture
def extracted(tmp_path: Path) -> Path:
    return map_files(tmp_path / 'extracted')


@pytest.fixture
def map_build(extracted: Path, tmp_path: Path) -> MapBuild:
    return build_map(extracted, tmp_path / 'assets')
