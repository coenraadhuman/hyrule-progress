"""Game text: a language's MSBT files read by name, and as the app shows it."""

import re

from .gamefiles import msbt

RUN_OF_EMPTY_LINES = re.compile(r'\n{3,}')
MSBT = '.msbt'


def tidy(text):
    """A quest log entry without carriage returns, runs of empty lines or padding around it."""
    return RUN_OF_EMPTY_LINES.sub('\n\n', (text or '').replace('\r', '')).strip()


class Messages:
    """The game's text in one language: its MSBT files ({'ActorMsg/Npc.msbt': bytes}), each read once when asked."""

    def __init__(self, path, files):
        self.path, self.files = path, files
        self._read = {}

    def file(self, name):
        """{label: text} of 'ActorMsg/Npc' and the like; {} when the language doesn't have that file."""
        if name not in self._read:
            data = self.files.get(f'{name}{MSBT}')
            self._read[name] = msbt(data) if data is not None else {}
        return self._read[name]

    def merged(self, *names):
        """Several files as one; a later file's label wins."""
        return {label: text for name in names for label, text in self.file(name).items()}

    def folder(self, folder):
        """Every file in a folder ('ActorType') as one."""
        names = [n.removesuffix(MSBT) for n in self.files if n.startswith(f'{folder}/') and n.endswith(MSBT)]
        return self.merged(*names)
