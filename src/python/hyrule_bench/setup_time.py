"""Time an app's full setup from the game files: pick the install, wait for the setup job to finish, and note when
each phase started. Only the phase names are kept, never the job's messages (they carry counts read from the game
files)."""

import time

from .targets import Bench, Target, get_json, post, start, stop, wait_up

POLL_S = 0.5
# The first words of the setup job's message -> the phase it is in (the same in all three apps).
PHASES = (
    ('Drawing', 'tiles'),
    ('Finding shrines', 'map data'),
    ('map data', 'map data'),
    ('Reading the location', 'map data'),
    ('Reading placement', 'map data'),
    ('Reading the quest', 'quests'),
    ('Finding every outfit', 'outfits'),
    ('Taking the pictures', 'pictures'),
    ('Done', 'done'),
)


def phase_of(message: str) -> str | None:
    return next((phase for words, phase in PHASES if message.startswith(words)), None)


def _watch(t: Target, t0: float) -> tuple[list, str | None]:
    """[seconds, phase] each time the phase changes, until the job ends; and its error, if any."""
    phases: list = []
    while True:
        job = get_json(t, '/api/setup')['job']
        phase = phase_of(job.get('message', ''))
        if phase and (not phases or phases[-1][1] != phase):
            phases.append([round(time.perf_counter() - t0, 1), phase])
        if not job.get('running'):
            return phases, job.get('error')
        time.sleep(POLL_S)


def measure(t: Target, bench: Bench) -> dict:
    p = start(t, bench.results, save_dir=False)  # setup reads the saves from the install
    try:
        wait_up(t)
        t0 = time.perf_counter()
        post(t, '/api/setup/apply', {'path': str(t.install)})
        phases, error = _watch(t, t0)
        return {'seconds': round(time.perf_counter() - t0, 1), 'error': error, 'phases': phases}
    finally:
        stop(p)
