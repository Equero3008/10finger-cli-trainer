import tempfile
import unittest
from pathlib import Path

from zehn import course, layout
from zehn.engine import Session
from zehn.generator import LOWER, Generator
from zehn.storage import Store

UPPER = {c.upper() for c in LOWER if c != "ß"}


class LayoutsTest(unittest.TestCase):
    def tearDown(self):
        course.use(layout.DEFAULT)

    def test_every_layout_is_consistent(self):
        for lid, lay in layout.LAYOUTS.items():
            with self.subTest(layout=lid):
                course.use(lid)
                for row in range(5):
                    keys = [k for k in layout.KEY_LIST if k.row == row]
                    self.assertAlmostEqual(sum(k.w for k in keys), 15.0)
                    self.assertAlmostEqual(max(k.x + k.w for k in keys), 15.0)
                for finger, ch in layout.HOME.items():
                    self.assertEqual(layout.stroke(ch).finger, finger)
                for ch in "abcdefghijklmnopqrstuvwxyz0123456789.,-":
                    self.assertIsNotNone(layout.stroke(ch), ch)
                    self.assertIsNotNone(layout.stroke(ch.upper()), ch.upper())
                keys = [l.key for l in course.LESSONS]
                self.assertEqual(len(keys), len(set(keys)))
                self.assertLessEqual(course.ALL_CHARS, layout.TYPEABLE)

    def test_qwertz_lesson_keys_are_stable(self):
        for lid in ("de-mac", "de-pc"):
            course.use(lid)
            self.assertIn("home-aö", course.BY_KEY)
            self.assertIn("top-üä", course.BY_KEY)
            self.assertEqual(len(course.LESSONS), 44)
        course.use("de-pc")
        self.assertIn("alt-at", course.BY_KEY)
        self.assertNotIn("opt-at", course.BY_KEY)

    def test_us_layout(self):
        course.use("us-mac")
        self.assertEqual(layout.HOME[layout.RP], ";")
        self.assertEqual(layout.stroke(";").finger, layout.RP)
        at = layout.stroke("@")
        self.assertEqual((at.key.id, at.shift, [m.id for m in at.modifiers()]), ("2", True, ["shift_r"]))
        self.assertFalse(layout.DEAD)
        self.assertEqual(layout.KEYS["\\"].w, 1.5)
        self.assertNotIn("ä", layout.TYPEABLE)
        self.assertIn("us-home-a;", course.BY_KEY)
        self.assertEqual(layout.normalize_text("Größe ä")[0], "Groesse ae")
        self.assertEqual(layout.META_MAP, {})

    def test_german_pc_layout(self):
        course.use("de-pc")
        at = layout.stroke("@")
        self.assertEqual((at.key.id, [m.id for m in at.modifiers()]), ("q", ["altgr"]))
        self.assertEqual(layout.stroke("{").key.id, "7")
        self.assertEqual(layout.stroke("\\").key.id, "ß")
        self.assertEqual(layout.stroke("|").key.id, "<")
        self.assertFalse(layout.stroke("~").dead)
        self.assertTrue(layout.stroke("^").dead)
        self.assertEqual(layout.modifier_text(layout.KEYS["altgr"]), ("AltGr", "right thumb"))

    def test_generated_text_fits_each_layout(self):
        for lid in layout.LAYOUTS:
            course.use(lid)
            for lang in ("de", "en"):
                gen = Generator(lang, 11)
                for lesson in course.LESSONS:
                    text = gen.lesson_text(lesson, 200)
                    with self.subTest(layout=lid, lang=lang, lesson=lesson.key):
                        self.assertLessEqual(set(text), lesson.chars)
                        for i, ch in enumerate(text):
                            if ch in layout.DEAD:
                                self.assertLess(i + 1, len(text))
                                self.assertNotIn(text[i + 1], LOWER | UPPER | {" "} | layout.DEAD)
                self.assertLessEqual(set(gen.test_text(400)), layout.TYPEABLE)

    def test_stats_are_kept_per_family(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "p.json")
            s = Session("zz")
            s.type("z", now=0)
            s.type("z", now=0.2)
            store.record(s.summary(), "test", "test60")
            self.assertEqual(store.keys["z"]["hits"], 2)
            store.set_setting("layout", "us-pc")
            self.assertNotIn("z", store.keys)
            self.assertEqual(store.history("test", this_layout=True), [])
            store.record(s.summary(), "test", "test60")
            self.assertEqual(store.keys["z"]["hits"], 2)
            self.assertEqual(len(store.history("test")), 2)
            store.set_setting("layout", "de-pc")  # same family as de-mac
            self.assertEqual(store.keys["z"]["hits"], 2)


if __name__ == "__main__":
    unittest.main()
