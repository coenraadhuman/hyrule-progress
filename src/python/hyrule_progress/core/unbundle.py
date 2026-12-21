"""A program the packaged app starts (the game, from ▶ Play) runs as if started by hand: without the app's own
unpacked folder in its library search path, and without the AppImage runtime's variables about this app."""

import os

from .paths import WINDOWS

APPIMAGE_VARS = ('APPIMAGE', 'APPDIR', 'ARGV0', 'OWD')  # set by the AppImage runtime for the app it runs


def unbundled_env(env, bundle):
    """`env` for a program the packaged app starts, without the app's own unpacked folder (`bundle`, PyInstaller's
    _MEIPASS) in its library search path: a game that loads DLLs or .so files from there keeps them open, so the app
    can't remove the folder when it closes ("Failed to remove temporary directory"), or runs with the wrong library.
    On Linux, PyInstaller keeps the path from before it started as LD_LIBRARY_PATH_ORIG. Run from an AppImage, the
    variables its runtime sets about this app (APPIMAGE, APPDIR...) are left out too, so the game doesn't take them
    for its own (Savage Wind's AppImage updates itself)."""
    env = {k: v for k, v in env.items() if k not in APPIMAGE_VARS}
    if not bundle:
        return env

    def same(d):
        return os.path.normcase(os.path.abspath(d)) == os.path.normcase(os.path.abspath(bundle))

    env['PATH'] = os.pathsep.join(d for d in env.get('PATH', '').split(os.pathsep) if d and not same(d))
    if 'LD_LIBRARY_PATH_ORIG' in env:
        env['LD_LIBRARY_PATH'] = env.pop('LD_LIBRARY_PATH_ORIG')
    elif 'LD_LIBRARY_PATH' in env:
        rest = [d for d in env['LD_LIBRARY_PATH'].split(os.pathsep) if d and not same(d)]
        if rest:
            env['LD_LIBRARY_PATH'] = os.pathsep.join(rest)
        else:
            del env['LD_LIBRARY_PATH']
    return env


def restore_system_libraries(env):
    """The packaged Linux app itself: PyInstaller points LD_LIBRARY_PATH at its bundle, and the programs the app
    starts (the browser, the folder picker) need the system's own libraries back (kept as LD_LIBRARY_PATH_ORIG)."""
    orig = env.pop('LD_LIBRARY_PATH_ORIG', None)
    if orig is None:
        env.pop('LD_LIBRARY_PATH', None)
    else:
        env['LD_LIBRARY_PATH'] = orig


class NoBundleDllDirectory:
    """While starting a program on Windows: the packaged app's DLL directory (PyInstaller sets it to the bundle with
    SetDllDirectory, and child processes inherit it) is cleared, then set back."""

    def __init__(self, bundle):
        self.bundle = bundle if WINDOWS else None

    def __enter__(self):
        if self.bundle:
            import ctypes

            ctypes.windll.kernel32.SetDllDirectoryW(None)
        return self

    def __exit__(self, *exc):
        if self.bundle:
            import ctypes

            ctypes.windll.kernel32.SetDllDirectoryW(self.bundle)
