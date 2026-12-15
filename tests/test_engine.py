import unittest

from zehn.engine import IDLE_CAP, Session


def feed(session, text, start=0.0, step=0.2):
    t = start
    for ch in text:
        session.type(ch, now=t)
        t += step
    return t


class BlockModeTest(unittest.TestCase):
    def test_perfect_run(self):
        s = Session("asdf jklö")
        feed(s, "asdf jklö", step=0.2)
        self.assertTrue(s.done)
        self.assertEqual(s.accuracy(), 100.0)
        # 9 chars, 8 gaps of 0.2 s = 1.6 s -> 9 / 5 / (1.6 / 60) = 67.5 wpm
        self.assertAlmostEqual(s.wpm(), 67.5)

    def test_wrong_key_does_not_advance(self):
        s = Session("ab")
        s.type("a", now=0)
        self.assertEqual(s.type("x", now=0.2), "wrong")
        self.assertEqual(s.pos, 1)
        self.assertEqual(s.wrong_streak, 1)
        s.type("b", now=0.4)
        self.assertTrue(s.done)
        self.assertAlmostEqual(s.accuracy(), 100 * 2 / 3)
        sm = s.summary()
        self.assertEqual(sm["per_char"]["b"][:2], [1, 1])
        self.assertEqual(sm["confusions"], {"bx": 1})

    def test_misses_counted_once_per_position(self):
        s = Session("ab")
        s.type("a", now=0)
        for t in (0.1, 0.2, 0.3):
            s.type("x", now=t)
        self.assertEqual(s.misses["b"], 1)
        self.assertEqual(s.wrong, 3)

    def test_idle_time_is_capped(self):
        s = Session("abc")
        s.type("a", now=0)
        s.type("b", now=60)  # a long break
        self.assertAlmostEqual(s.elapsed(60), IDLE_CAP)

    def test_resume_drops_paused_time(self):
        s = Session("abc")
        s.type("a", now=0)
        s.resume(now=30)
        s.type("b", now=30.5)
        self.assertAlmostEqual(s.elapsed(30.5), 0.5)

    def test_latency_only_for_clean_strokes(self):
        s = Session("abc")
        s.type("a", now=0)
        s.type("x", now=0.1)
        s.type("b", now=0.3)
        s.type("c", now=0.5)
        self.assertNotIn("b", s.lat_n)
        self.assertEqual(s.lat_n["c"], 1)


class FreeModeTest(unittest.TestCase):
    def test_mistakes_advance_and_backspace(self):
        s = Session("abc", mode="free")
        s.type("a", now=0)
        s.type("x", now=0.2)
        self.assertEqual(s.pos, 2)
        self.assertTrue(s.backspace(now=0.3))
        s.type("b", now=0.4)
        s.type("c", now=0.6)
        self.assertTrue(s.done)
        self.assertEqual(s.correct_chars(), 3)
        self.assertIn(1, s.err_pos)

    def test_uncorrected_mistakes_lower_net_speed(self):
        s = Session("abcd", mode="free")
        feed(s, "abxd")
        self.assertEqual(s.correct_chars(), 3)


class TimedTest(unittest.TestCase):
    def test_time_limit(self):
        s = Session("a" * 100, time_limit=2.0, idle_cap=None)
        s.type("a", now=0)
        s.type("a", now=1)
        self.assertFalse(s.check_time(now=1.5))
        self.assertTrue(s.check_time(now=2.5))
        self.assertEqual(s.elapsed(), 2.0)
        self.assertEqual(s.type("a", now=3), "done")


if __name__ == "__main__":
    unittest.main()
