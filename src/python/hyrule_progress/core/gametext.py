"""Game text as the app shows it."""

import re

RUN_OF_EMPTY_LINES = re.compile(r'\n{3,}')


def tidy(text):
    """A quest log entry without carriage returns, runs of empty lines or padding around it."""
    return RUN_OF_EMPTY_LINES.sub('\n\n', (text or '').replace('\r', '')).strip()
