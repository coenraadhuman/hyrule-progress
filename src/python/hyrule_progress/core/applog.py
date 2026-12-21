"""What the app says while it runs: this app's own words from info on, other libraries' (the web server, the file
watcher...) only from warnings on. The packaged app started without a console (the Windows exe, the Linux build
started from the desktop) writes it, and whatever prints or fails, to a log file next to the data."""

import logging
import sys

FORMAT = '%(asctime)s %(levelname)s %(name)s: %(message)s'
APP_LOGGER = 'hyrule_progress'


def start_log(frozen, log_file) -> None:
    """frozen: the packaged app; log_file: where it writes without a console."""
    if frozen and not (sys.stdout and sys.stdout.isatty()):
        log_file.parent.mkdir(parents=True, exist_ok=True)
        sys.stdout = sys.stderr = open(log_file, 'a', encoding='utf-8', buffering=1)  # noqa: SIM115 (open while the app runs)
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter(FORMAT))
    root = logging.getLogger()
    root.addHandler(handler)
    root.setLevel(logging.WARNING)
    logging.getLogger(APP_LOGGER).setLevel(logging.INFO)
