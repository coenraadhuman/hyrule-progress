"""Make the Linux AppImage from PyInstaller's one-folder build (dist/HyruleProgress, hyrule-progress.spec): an AppDir
with the build in usr/bin, AppRun, the .desktop file and the icon (packaging/linux), packed by appimagetool
(https://github.com/AppImage/appimagetool, not a Python package: download it for your machine).

    uv run python -m hyrule_release.appimage --appimagetool ./appimagetool-x86_64.AppImage

Writes dist/HyruleProgress-linux-<arch>.AppImage.
"""

import argparse
import os
import platform
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]  # the repository (src/python/hyrule_release/...)
PACKAGING = ROOT / 'packaging' / 'linux'
ICON = ROOT / 'src' / 'python' / 'hyrule_progress' / 'core' / 'web' / 'app-icon.png'
NAME = 'hyrule-progress'  # the .desktop file and icon names


def arch():
    machine = platform.machine().lower()
    return {'amd64': 'x86_64', 'arm64': 'aarch64'}.get(machine, machine)


def make_appdir(build, appdir):
    if appdir.exists():
        shutil.rmtree(appdir)
    shutil.copytree(build, appdir / 'usr' / 'bin', symlinks=True)
    shutil.copy2(PACKAGING / 'AppRun', appdir / 'AppRun')
    (appdir / 'AppRun').chmod(0o755)
    shutil.copy2(PACKAGING / f'{NAME}.desktop', appdir / f'{NAME}.desktop')
    shutil.copy2(ICON, appdir / f'{NAME}.png')
    (appdir / '.DirIcon').symlink_to(f'{NAME}.png')


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--appimagetool', default='appimagetool', help='the appimagetool program (default: on PATH)')
    ap.add_argument('--build', default=str(ROOT / 'dist' / 'HyruleProgress'), help="PyInstaller's one-folder build")
    a = ap.parse_args()
    build, appdir = Path(a.build), ROOT / 'build' / 'AppDir'
    if not (build / 'hyrule-progress').is_file():
        raise SystemExit(f'{build}/hyrule-progress not found: build with hyrule-progress.spec first')
    make_appdir(build, appdir)
    out = ROOT / 'dist' / f'HyruleProgress-linux-{arch()}.AppImage'
    # APPIMAGE_EXTRACT_AND_RUN: appimagetool is an AppImage itself, and CI runners have no FUSE to mount it.
    env = {**os.environ, 'ARCH': arch(), 'APPIMAGE_EXTRACT_AND_RUN': '1'}
    subprocess.run([a.appimagetool, '--no-appstream', str(appdir), str(out)], check=True, env=env)
    print(f'Built: {out}')


if __name__ == '__main__':
    main()
