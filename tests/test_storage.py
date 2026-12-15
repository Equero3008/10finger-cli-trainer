import json
import tempfile
import time
import unittest
from pathlib import Path

from zehn import analysis, course, flows
from zehn.engine import Session
from zehn.storage import Store


def summary_for(text, typed):
    s = Session(text)
    t = 0.0
    for ch in typed:
        s.type(ch, now=t)
        t += 0.25
    return s.summary()


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "progress.json"

    def tearDown(self):
        self.dir.cleanup()

    def test_record_lesson_and_reload(self):
        store = Store(self.path)
        info = store.record(summary_for("fff jjj", "fff jjj"), "lesson", "home-fj", "L1", stars=2)
        self.assertIsNone(info["prev_best"])
        again = Store(self.path)
        self.assertEqual(again.lesson_record("home-fj")["stars"], 2)
        self.assertEqual(again.data["keys"]["f"]["hits"], 3)
        self.assertEqual(course.current(again).key, "home-dk")
        self.assertEqual(again.streak(), 1)

    def test_stars_never_go_down(self):
        store = Store(self.path)
        store.record(summary_for("ab", "ab"), "lesson", "home-fj", stars=3)
        store.record(summary_for("ab", "ab"), "lesson", "home-fj", stars=1)
        self.assertEqual(store.lesson_record("home-fj")["stars"], 3)
        self.assertEqual(store.lesson_record("home-fj")["attempts"], 2)

    def test_partial_sessions_count_time_but_not_lessons(self):
        store = Store(self.path)
        store.record(summary_for("abc", "abc"), "lesson", "home-fj", partial=True)
        self.assertEqual(store.lesson_record("home-fj"), {})
        self.assertGreater(store.total_secs(), 0)

    def test_smart_practice_only_uses_covered_keys(self):
        store = Store(self.path)
        self.assertIsInstance(flows.smart_run(store), str)  # locked before lesson 1
        store.record(summary_for("fff jjj", "fff jjj"), "lesson", "home-fj", stars=1)
        store.record(summary_for("ddd kkk", "ddd kkk"), "lesson", "home-dk", stars=2)
        for _ in range(10):
            run = flows.smart_run(store)
            self.assertLessEqual(set(run.text), set("fjdk "), run.text)
            self.assertLessEqual(set(run.focus), set("fjdk"))
        # a completed but failed lesson counts as covered
        store.record(summary_for("sss lll", "sss lll"), "lesson", "home-sl", stars=0)
        self.assertLessEqual(set(flows.smart_run(store).text), set("fjdksl "))

    def test_unreadable_file_is_kept(self):
        self.path.write_text("{not json", encoding="utf-8")
        store = Store(self.path)
        self.assertIn("unreadable", store.notice)
        kept = list(Path(self.dir.name).glob("progress.unreadable-*.json"))
        self.assertEqual(len(kept), 1)
        self.assertEqual(kept[0].read_text(encoding="utf-8"), "{not json")
        store.save()
        self.assertTrue(self.path.exists())

    def test_missing_settings_get_defaults(self):
        self.path.write_text(json.dumps({"settings": {"language": "en"}}), encoding="utf-8")
        store = Store(self.path)
        self.assertEqual(store.settings["language"], "en")
        self.assertEqual(store.settings["error_mode"], "block")

    def test_weak_keys_from_history(self):
        store = Store(self.path)
        keys = store.data["keys"]
        for ch in "asdfjklö":
            keys[ch] = {"hits": 100, "miss": 1, "ms": 20000, "n": 100}
        keys["k"]["miss"] = 20
        keys["ö"]["ms"] = 60000
        weak = analysis.weak_keys(keys, "asdfjklö ", 2)
        self.assertEqual(set(weak), {"k", "ö"})
        heat = analysis.heat_levels(keys, "errors")
        self.assertEqual(heat["k"], 4)
        self.assertEqual(heat["a"], 0)

    def test_file_runs_remember_position(self):
        store = Store(self.path)
        note = Path(self.dir.name) / "notes.md"
        note.write_text(" ".join(f"Satz Nummer {i} ist hier." for i in range(80)), encoding="utf-8")
        run = flows.file_run(store, note)
        self.assertTrue(run.text.startswith("Satz Nummer 0"))
        run.after({})
        second = flows.file_run(store, note)
        self.assertNotEqual(second.text[:20], run.text[:20])
        self.assertTrue(run.text.endswith("."))

    def test_file_errors(self):
        store = Store(self.path)
        self.assertIsInstance(flows.file_run(store, Path(self.dir.name) / "nope.txt"), str)
        pdf = Path(self.dir.name) / "slides.pdf"
        pdf.write_bytes(b"%PDF-1.4")
        self.assertIn("Clipboard", flows.file_run(store, pdf))


class GradeTest(unittest.TestCase):
    def test_grades(self):
        lesson = course.BY_KEY["top-ei"]  # target 13 wpm
        self.assertEqual(course.grade(lesson, 20, 90, "normal").stars, 0)
        self.assertEqual(course.grade(lesson, 10, 99, "normal").stars, 0)
        self.assertEqual(course.grade(lesson, 13, 95, "normal").stars, 1)
        self.assertEqual(course.grade(lesson, 17, 97.5, "normal").stars, 2)
        self.assertEqual(course.grade(lesson, 20, 99, "normal").stars, 3)
        self.assertEqual(course.grade(lesson, 10, 93, "relaxed").stars, 1)

    def test_course_structure(self):
        keys = [l.key for l in course.LESSONS]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(len(course.LESSONS), 44)
        for prev, nxt in zip(course.LESSONS, course.LESSONS[1:]):
            self.assertLessEqual(prev.chars, nxt.chars)
        self.assertEqual(set(course.ALL_CHARS) - set(" "), set(course.ALL_CHARS) & set(__import__("zehn.layout").layout.TYPEABLE) - {" "})


if __name__ == "__main__":
    unittest.main()
