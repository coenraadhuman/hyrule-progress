"""The target and live position shots: a spot set as the target, and Tears of the Kingdom's map following Link from a
made-up TotK Recomp control socket on this PC (its protocol: `pos` in, one JSON line out). Link stands a few steps
from where the save left him, so the script still names nothing from the game."""

import json
import socket
import threading
from pathlib import Path

from playwright.sync_api import Page

from .page import SETTLE_MS, TO_TARGET_JS, go, read, save, screen_xy

CONTROL = ('127.0.0.1', 7777)  # TotK Recomp's own port, which the app asks
STEP_M = (30.0, -20.0)  # Link this far from the save's spot (x, z), walking
YAW = 125.0  # the way he faces (0 along +z, 90 along +x)
LIVE_JS = "() => document.querySelector('#play-game')?.dataset.state === 'live'"


def target_spot(page: Page) -> None:
    """Right-click a spot away from Link and set it as the target."""
    link = go(page, 'hyrule.link()', 1)
    x, y = screen_xy(page, link)
    page.mouse.click(x + 420, y - 160, button='right')
    page.locator('.ctx .tgt-btn').click()
    page.evaluate(TO_TARGET_JS)
    page.wait_for_timeout(SETTLE_MS)


def _pos_line(at: dict) -> bytes:
    place = f'totk:1 x={at["x"]:.2f} y={at["y"]:.2f} z={at["z"]:.2f} yaw={YAW}'
    data = {**at, 'yaw': YAW, 'heading': (180 - YAW) % 360, 'place': place}
    return json.dumps({'ok': True, 'data': data}).encode() + b'\n'


def _answer(conn: socket.socket, line: bytes) -> None:
    with conn, conn.makefile('rwb') as f:
        for _ in f:
            f.write(line)
            f.flush()


def _serve(server: socket.socket, line: bytes) -> None:
    while True:
        try:
            conn, _ = server.accept()
        except OSError:  # closed: the shot is taken
            return
        threading.Thread(target=_answer, args=(conn, line), daemon=True).start()


def totk_live(page: Page, base: str, out: Path) -> None:
    """Link followed live with a target set: totk_live.webp. Needs TotK Recomp closed (its port free)."""
    saved = read(base, '/api/progress')['player']
    at = saved | {'x': saved['x'] + STEP_M[0], 'z': saved['z'] + STEP_M[1]}
    with socket.create_server(CONTROL) as server:
        threading.Thread(target=_serve, args=(server, _pos_line(at)), daemon=True).start()
        page.wait_for_function(LIVE_JS)
        target_spot(page)
        save(page, out, 'totk_live')
        page.locator('#target-clear').click()
