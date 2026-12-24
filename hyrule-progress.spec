# PyInstaller build of the app for the system it runs on (PyInstaller can't build for another one):
#
#     uv run --locked --group build pyinstaller --noconfirm --clean hyrule-progress.spec
#
# Windows: dist/HyruleProgress.exe, one file, the map in its own window.
# Linux:   dist/HyruleProgress-linux-<arch>, one file, and dist/HyruleProgress/, the folder the AppImage is made from
#          (python -m hyrule_release.appimage). Both show the map in the browser, so pywebview is left out.
# macOS:   dist/Hyrule Progress.app, the map in its own window.
# Build on the oldest system you want to support: on Linux the app needs that system's glibc or newer.
import platform
import re
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_submodules

ROOT = Path(SPECPATH)  # SPECPATH, Analysis, PYZ, EXE, COLLECT and BUNDLE are given by PyInstaller
PACKAGE = ROOT / 'src' / 'python' / 'hyrule_progress'
VERSION = re.search(r"^VERSION = '([^']*)'$", (PACKAGE / 'core' / 'paths.py').read_text(), re.M)[1]
WINDOWS = sys.platform == 'win32'
MACOS = sys.platform == 'darwin'
LINUX = not (WINDOWS or MACOS)
ARCH = {'amd64': 'x86_64', 'arm64': 'aarch64'}.get(platform.machine().lower(), platform.machine().lower())

# The page, built from src/web by `bun run build:web` into core/web (each game's part in games/<id> there).
datas = [(str(PACKAGE / 'core' / 'web'), 'web')]
binaries = []
hiddenimports = ['texture2ddecoder', 'zstandard', 'PIL.WebPImagePlugin', 'PIL.PngImagePlugin', 'segno', 'certifi']
# A game's build modules are imported by name when a build asks for them (core/port.py), which PyInstaller can't see.
hiddenimports += collect_submodules('hyrule_progress.games')
excludes = []
if LINUX:
    excludes.append('webview')
else:
    webview_datas, webview_binaries, webview_imports = collect_all('webview')
    datas += webview_datas
    binaries += webview_binaries
    hiddenimports += ['webview', *webview_imports]

a = Analysis(
    [str(PACKAGE / '__main__.py')],
    pathex=[str(ROOT / 'src')],
    datas=datas,
    binaries=binaries,
    hiddenimports=hiddenimports,
    excludes=excludes,
)
pyz = PYZ(a.pure)

if WINDOWS:
    EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.datas,
        name='HyruleProgress',
        icon=str(ROOT / 'app.ico'),
        console=False,
    )
else:
    # One folder: the AppImage (Linux) and the .app (macOS) are made from it.
    exe = EXE(
        pyz,
        a.scripts,
        exclude_binaries=True,
        name='hyrule-progress',
        console=LINUX,  # Linux: started from a terminal it prints there; from the desktop it writes app.log
    )
    folder = COLLECT(exe, a.binaries, a.datas, name='HyruleProgress')

if LINUX:
    # The single file, next to the AppImage.
    EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.datas,
        name=f'HyruleProgress-linux-{ARCH}',
        console=True,
    )

if MACOS:
    BUNDLE(
        folder,
        name='Hyrule Progress.app',
        icon=str(ROOT / 'src' / 'web' / 'core' / 'app-icon.png'),  # made into an .icns by PyInstaller (with Pillow)
        bundle_identifier='local.hyrule-progress',
        info_plist={
            'CFBundleShortVersionString': VERSION,
            'CFBundleVersion': VERSION,
            'NSHighResolutionCapable': True,
        },
    )
