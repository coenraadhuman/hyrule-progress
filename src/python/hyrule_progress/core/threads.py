"""Work in the background: now, or after a while."""

import threading


class Threads:
    """Runs work in the background: now, or after a while (the timer it gives back can be cancelled)."""

    def now(self, work):
        threading.Thread(target=work, daemon=True).start()

    def after(self, seconds, work):
        timer = threading.Timer(seconds, work)
        timer.daemon = True
        timer.start()
        return timer
