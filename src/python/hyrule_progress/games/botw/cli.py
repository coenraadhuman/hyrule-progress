"""The command line the build scripts share: Savage Wind's extracted folder in, one file out, in a language."""

import argparse
import sys
from pathlib import Path

from . import gamefiles


def run(doc, build, out):
    """Parse the command line (`doc`'s first line describes it) and run `build(romfs, out, lang)`."""
    ap = argparse.ArgumentParser(description=doc.splitlines()[0])
    ap.add_argument('--extracted', required=True, help="Savage Wind's extracted folder (romfs, aoc1, ...)")
    ap.add_argument('--out', default=str(out))
    ap.add_argument('--lang', default='USen')
    args = ap.parse_args()
    if not (Path(args.extracted) / 'romfs').is_dir():
        sys.exit('Not a Savage Wind extracted folder (no romfs inside).')
    build(gamefiles.Romfs(args.extracted), args.out, args.lang)
