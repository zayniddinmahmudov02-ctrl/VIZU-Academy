"""Records what a worker process was doing when it stopped responding.

Uvicorn replaces a worker that does not answer its ping within `--timeout-worker-healthcheck` seconds and logs only
"Child process [..] died". The ping is answered by a thread, so it stays unanswered when the process cannot run its Python threads.
A thread here re-arms `faulthandler` every second; when that thread cannot run for some seconds, faulthandler's own C thread (it
does not need the interpreter lock) writes the stack of every thread to the journal. Stacks hold files, functions and line numbers,
never values."""

import faulthandler
import logging
import sys
import threading
import time

logger = logging.getLogger("vizu.stall")

TICK = 1.0  # seconds between two re-arms
LIMIT = 4.0  # stacks are written when nothing re-armed for this long: uvicorn's default limit was 5 s

_started = False
_guard = threading.Lock()


def _watch(tick: float, limit: float) -> None:
    last = time.monotonic()
    while True:
        faulthandler.dump_traceback_later(limit, file=sys.stderr)  # replaces the previous timer
        time.sleep(tick)
        now = time.monotonic()
        if now - last > tick + 1:
            logger.warning("worker did not run for %.1f s", now - last - tick)
        last = now


def start(tick: float = TICK, limit: float = LIMIT) -> None:
    """Once per process."""
    global _started
    with _guard:
        if _started:
            return
        _started = True
    faulthandler.enable()  # a crash inside a C extension writes its stacks too
    threading.Thread(target=_watch, args=(tick, limit), name="stall-watch", daemon=True).start()
    logger.info("stall watch on: stacks are written when this worker does not run for %.0f s", limit)
