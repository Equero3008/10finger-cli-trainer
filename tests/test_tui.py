"""Smoke test: run the real curses UI in a pseudo terminal and click through it."""
import fcntl
import os
import pty
import select
import struct
import sys
import tempfile
import termios
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# menu tour, a full lesson in block mode, pause + quit, settings, stats pages, guide, texts
KEYS = [
    "8", "\x1b[C", "\x1b[C", "\x1b[C", "\x1b[C", "\x1b",       # guide
    "6", "\t", "\t", "\x1b",                                   # statistics
    "7", "\x1b[B", "\x1b[C", "\x1b[D", "\x1b",                  # settings
    "5", "\x1b[B", "\r", "abc", "\x1b", "q",                   # text practice: German sentences, stop
    "\x1b",
    "2", "\x1b[B", "\r", "\x1b",                               # lessons -> intro -> back
    "\x1b",
    "4",                                                       # speed test (3 s)
]


def run_ui(cols, rows, keys, extra_args=(), settings='{"settings": {"test_seconds": 30, "design": "classic"}}'):
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp) / "p.json"
        data.write_text(settings, encoding="utf-8")
        pid, fd = pty.fork()
        if pid == 0:  # child
            fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
            os.chdir(ROOT)
            env = dict(os.environ, TERM="xterm-256color", ZEHN_SEED="1")
            os.execvpe(sys.executable, [sys.executable, "-m", "zehn", "--data", str(data), *extra_args], env)
        out = bytearray()

        def pump(secs):
            end = time.time() + secs
            while time.time() < end:
                r, _, _ = select.select([fd], [], [], max(0.0, end - time.time()))
                if r:
                    try:
                        chunk = os.read(fd, 65536)
                    except OSError:
                        return
                    if not chunk:
                        return
                    out.extend(chunk)

        pump(1.0)
        for k in keys:
            os.write(fd, k.encode())
            pump(0.15)
        pump(0.5)
        os.write(fd, b"\x1b")
        pump(0.2)
        os.write(fd, b"q")
        pump(1.0)
        try:
            os.kill(pid, 9)
        except ProcessLookupError:
            pass
        os.waitpid(pid, 0)
        return out.decode("utf-8", "replace"), data.read_text(encoding="utf-8") if data.exists() else ""


@unittest.skipUnless(sys.platform != "win32", "needs a pty")
class TuiSmokeTest(unittest.TestCase):
    def test_menu_tour(self):
        for cols, rows in ((100, 34), (80, 24), (56, 16)):
            with self.subTest(size=(cols, rows)):
                output, data = run_ui(cols, rows, KEYS)
                self.assertNotIn("Traceback", output)
                self.assertIn("zehn", output)

    def test_ascii_design(self):
        for cols, rows in ((100, 34), (80, 24), (56, 16)):
            with self.subTest(size=(cols, rows)):
                output, data = run_ui(cols, rows, KEYS, settings='{"settings": {"design": "ascii", "test_seconds": 30}}')
                self.assertNotIn("Traceback", output)
                self.assertNotIn("█", output)  # no block graphics in the ASCII design

    def test_other_layouts(self):
        for lid in ("us-pc", "de-pc"):
            with self.subTest(layout=lid):
                output, data = run_ui(90, 30, ["1", " ", "asdf", "\x1b", "q", "8", "\x1b[C", "\x1b[C",
                                               "\x1b[C", "\x1b"], extra_args=("--layout", lid))
                self.assertNotIn("Traceback", output)
                self.assertIn(f'"layout": "{lid}"', data)

    def test_lesson_records_result(self):
        sys.path.insert(0, str(ROOT))
        from zehn import course
        from zehn.generator import Generator
        text = Generator("de", 1).lesson_text(course.LESSONS[0], 230)
        output, data = run_ui(90, 30, ["1", " "] + list(text) + ["\x1b"], settings="{}")
        self.assertNotIn("Traceback", output)
        self.assertIn('"home-fj"', data)


if __name__ == "__main__":
    unittest.main()
