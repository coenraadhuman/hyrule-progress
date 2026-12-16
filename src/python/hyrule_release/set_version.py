"""Write the release version into src/python/hyrule_progress/core/paths.py, pyproject.toml and uv.lock before a build
(the release workflow runs it).

    python src/python/hyrule_release/set_version.py 0.5.0
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]  # the repository (src/python/hyrule_release/...)
# file -> the line that holds the version (the first match) and what it becomes. uv.lock keeps the project's own
# version too: left behind, `uv run --locked` (the builds) would refuse the lock as out of date.
TARGETS = {
    ROOT / 'src' / 'python' / 'hyrule_progress' / 'core' / 'paths.py': (r"^VERSION = '[^']*'$", "VERSION = '{}'"),
    ROOT / 'pyproject.toml': (r'^version = "[^"]*"$', 'version = "{}"'),
    ROOT / 'uv.lock': (r'^(name = "hyrule-progress"\nversion = )"[^"]*"$', r'\g<1>"{}"'),
}
SEMVER = re.compile(r'\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?')


def set_version(version, targets=TARGETS):
    if not SEMVER.fullmatch(version):
        raise SystemExit(f'Not a version: {version!r}')
    for path, (pattern, line) in targets.items():
        text = path.read_text(encoding='utf-8')
        new, n = re.subn(pattern, line.format(version), text, count=1, flags=re.M)
        if n != 1:
            raise SystemExit(f'No version line in {path}')
        path.write_text(new, encoding='utf-8')


if __name__ == '__main__':
    set_version(sys.argv[1])
    print(f'paths.py, pyproject.toml, uv.lock: version {sys.argv[1]}')
