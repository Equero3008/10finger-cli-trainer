import unittest

from zehn import corpus, course, layout
from zehn.generator import DIGITS, LOWER, Generator

DEAD_FOLLOW_BAD = LOWER | {c.upper() for c in LOWER} | {" ", "^", "~", "´", "`"}


def dead_key_ok(text):
    for i, ch in enumerate(text):
        if ch in "^~´`" and (i + 1 == len(text) or text[i + 1] in DEAD_FOLLOW_BAD):
            return False
    return True


class GeneratorTest(unittest.TestCase):
    def test_lessons_use_only_allowed_characters(self):
        for lang in ("de", "en", "mix"):
            for seed in range(6):
                gen = Generator(lang, seed)
                for lesson in course.LESSONS:
                    text = gen.lesson_text(lesson, 230)
                    with self.subTest(lang=lang, seed=seed, lesson=lesson.index):
                        self.assertTrue(text)
                        self.assertLessEqual(set(text), lesson.chars)
                        self.assertNotIn("  ", text)
                        self.assertEqual(text, text.strip())
                        self.assertTrue(dead_key_ok(text), text)
                        self.assertGreater(len(text), 100)

    def test_new_keys_are_practised(self):
        gen = Generator("de", 1)
        for lesson in course.LESSONS:
            if lesson.kind != "new":
                continue
            text = gen.lesson_text(lesson, 230)
            for ch in lesson.new:
                self.assertGreaterEqual(text.count(ch), 2, f"{lesson.index}: {ch!r}")

    def test_umlauts_in_english_mode(self):
        lesson = course.BY_KEY["top-üä"]
        text = Generator("en", 3).lesson_text(lesson, 400)
        self.assertGreaterEqual(text.count("ü"), 3)
        self.assertGreaterEqual(text.count("ä"), 3)

    def test_numbers_lesson_has_numbers(self):
        text = Generator("de", 2).lesson_text(course.BY_KEY["num-review"], 300)
        self.assertGreaterEqual(sum(ch in DIGITS for ch in text), 15)

    def test_smart_text_focuses_weak_keys(self):
        chars = course.BY_KEY["bot-words"].chars
        text = Generator("de", 4).smart_text(chars, ["q", "x"], 300)
        self.assertLessEqual(set(text), chars)
        self.assertGreaterEqual(text.count("q") + text.count("x"), 10)

    def test_speed_test_text(self):
        text = Generator("mix", 5).test_text(800)
        self.assertGreaterEqual(len(text), 790)
        self.assertLessEqual(set(text), layout.TYPEABLE)

    def test_corpus_is_typeable(self):
        for lang in ("de", "en"):
            for w in corpus.words(lang):
                self.assertLessEqual(set(w), layout.TYPEABLE, w)
        for source in corpus.SOURCES:
            for line in corpus.lines(source):
                self.assertLessEqual(set(line), layout.TYPEABLE, line)
                self.assertTrue(dead_key_ok(line), line)

    def test_seed_is_reproducible(self):
        lesson = course.LESSONS[10]
        self.assertEqual(Generator("de", 9).lesson_text(lesson, 200), Generator("de", 9).lesson_text(lesson, 200))


if __name__ == "__main__":
    unittest.main()
