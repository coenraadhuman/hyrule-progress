"""The app's JSON files, written whole: a reader (or a build cut short) never sees half a file."""

import json
from pathlib import Path


def write(path, data):
    """`data` as compact UTF-8 JSON at `path` (its folder made when needed)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix('.part')
    part.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    part.replace(path)


def read(path):
    """What a JSON file holds; None when it is missing or broken."""
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except OSError, ValueError:
        return None
