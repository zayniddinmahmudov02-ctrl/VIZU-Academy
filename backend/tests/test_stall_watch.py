"""app/core/stall_watch.py: a worker that cannot run its threads for a while must leave the stacks in the log, a healthy one nothing.
Each case runs in its own process (faulthandler has one timer per process and pytest uses it too)."""

import subprocess
import sys
import unittest
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]

SCRIPT = """
import ctypes, logging, os, time
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
from app.core import stall_watch


def hold_the_interpreter_lock():  # PyDLL calls keep the lock: no other Python thread can run meanwhile
    if os.name == "nt":
        ctypes.PyDLL("kernel32").Sleep(2500)
    else:
        ctypes.PyDLL(None).usleep(2500000)


stall_watch.start(tick=0.2, limit=1.0)
stall_watch.start()  # a second call changes nothing
time.sleep(0.6)
BODY
time.sleep(0.6)
"""


def run(body: str) -> str:
    done = subprocess.run([sys.executable, "-c", SCRIPT.replace("BODY", body)], cwd=BACKEND, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    return done.stderr


class TestStallWatch(unittest.TestCase):
    def test_a_stalled_process_leaves_its_stacks(self):
        log = run("hold_the_interpreter_lock()")
        self.assertIn("Timeout (0:00:01)!", log)
        self.assertIn("in hold_the_interpreter_lock", log)
        self.assertIn("worker did not run for", log)
        self.assertEqual(log.count("stall watch on"), 1)

    def test_a_waiting_process_writes_nothing(self):
        log = run("time.sleep(2.5)  # sleeping releases the lock, like any database or network wait")
        self.assertNotIn("Timeout", log)
        self.assertNotIn("did not run", log)


if __name__ == "__main__":
    unittest.main()
