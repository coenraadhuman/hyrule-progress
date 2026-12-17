r"""Where things live. Running from source: the data in the repository folder (the one with pyproject.toml), the
web files in the package. As the packaged app: web files inside the
bundle, data (assets, config, log) in %LOCALAPPDATA%\HyruleProgress on Windows, in
~/Library/Application Support/HyruleProgress on macOS and in $XDG_DATA_HOME/HyruleProgress
(~/.local/share/HyruleProgress) on Linux. Portable mode: a portable.txt next to the packaged app (on Linux next to
the AppImage) keeps the data in that folder instead (if it can be written to). A data folder left by the app's old name
(BotWProgressMap) is moved to the new one on first start."""

import os
import sys
from pathlib import Path

APP_NAME = 'HyruleProgress'
APP_ID = 'hyrule-progress'  # what /api/ping answers, so a second launch knows the app on the port is this one
OLD_APP_NAME = 'BotWProgressMap'  # the name up to 1.0.0: its data folder moves to APP_NAME on first start
VERSION = '1.4.1'
FROZEN = getattr(sys, 'frozen', False)
HERE = Path(__file__).resolve().parent  # src/python/hyrule_progress/core
ROOT = HERE.parents[3]  # the repository, running from source
BUNDLE = Path(getattr(sys, '_MEIPASS', HERE))
WEB = BUNDLE / 'web'

WINDOWS = os.name == 'nt'
MACOS = sys.platform == 'darwin'
GAME_EXE = 'savagewind.exe' if WINDOWS else 'savagewind'  # Savage Wind's game binary in its folder


def adopt_old_folder(new: Path, old: Path) -> tuple[Path, str]:
    """The data folder to use, after moving the one with the app's old name to the new name, so settings, markers and
    the built map data carry over. If it can't be moved (in use, no permission), the old one stays in use. Also says
    what happened, for the log (it isn't open yet here)."""
    if new.exists() or not old.is_dir():
        return new, ''
    try:
        old.rename(new)
    except OSError as e:
        return old, f'could not move {old} to {new} ({e}): using {old}'
    return new, f'moved the data from {old} to {new}'


# Portable mode: portable.txt next to the packaged app keeps everything in the app's own folder.
PORTABLE = False
PORTABLE_NOTE = ''  # why portable.txt was ignored; logged at startup (the log isn't open yet here)
if FROZEN:
    # An AppImage runs from a read-only mount: the folder that counts is the AppImage's own ($APPIMAGE).
    _exe_dir = Path(os.environ.get('APPIMAGE') or sys.executable).resolve().parent
    if (_exe_dir / 'portable.txt').is_file():
        try:
            _probe = _exe_dir / '.write-test'
            _probe.write_bytes(b'')
            _probe.unlink()
            PORTABLE = True
        except OSError as e:
            PORTABLE_NOTE = f'portable.txt found, but {_exe_dir} is not writable ({e}): using the normal data folder'

DATA_NOTE = ''  # the data folder moved from OLD_APP_NAME, or couldn't be; logged at startup
if PORTABLE:
    DATA = _exe_dir
elif FROZEN:
    if WINDOWS:
        _base = Path(os.environ.get('LOCALAPPDATA') or Path.home() / 'AppData' / 'Local')
    elif MACOS:
        _base = Path.home() / 'Library' / 'Application Support'
    else:
        _base = Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local' / 'share')
    DATA, DATA_NOTE = adopt_old_folder(_base / APP_NAME, _base / OLD_APP_NAME)
else:
    DATA = ROOT
ASSETS = DATA / 'assets'
CONFIG = DATA / 'config.json'
LOG = DATA / 'app.log'
MARKERS = DATA / 'markers.json'  # the player's own map markers (usermarkers)
