import unittest

from zehn import layout


class LayoutTest(unittest.TestCase):
    def test_home_row_fingers(self):
        for finger, ch in layout.HOME.items():
            self.assertEqual(layout.stroke(ch).finger, finger)
            self.assertEqual(layout.reach(layout.stroke(ch)), "home key")

    def test_standard_finger_assignment(self):
        expected = {
            "q": layout.LP, "a": layout.LP, "y": layout.LP, "1": layout.LP,
            "w": layout.LR, "x": layout.LR, "e": layout.LM, "c": layout.LM,
            "r": layout.LI, "t": layout.LI, "g": layout.LI, "v": layout.LI, "b": layout.LI, "5": layout.LI,
            "z": layout.RI, "h": layout.RI, "n": layout.RI, "m": layout.RI, "6": layout.RI,
            "i": layout.RM, ",": layout.RM, "o": layout.RR, ".": layout.RR,
            "p": layout.RP, "ü": layout.RP, "ä": layout.RP, "ß": layout.RP, "-": layout.RP,
        }
        for ch, finger in expected.items():
            self.assertEqual(layout.stroke(ch).finger, finger, ch)

    def test_mac_option_characters(self):
        for ch, key in {"@": "l", "€": "e", "[": "5", "]": "6", "{": "8", "}": "9", "|": "7", "~": "n"}.items():
            st = layout.stroke(ch)
            self.assertTrue(st.opt and not st.shift, ch)
            self.assertEqual(st.key.id, key)
        backslash = layout.stroke("\\")
        self.assertTrue(backslash.opt and backslash.shift)

    def test_shift_and_option_use_the_other_hand(self):
        self.assertEqual([m.id for m in layout.stroke("A").modifiers()], ["shift_r"])
        self.assertEqual([m.id for m in layout.stroke("J").modifiers()], ["shift_l"])
        self.assertEqual([m.id for m in layout.stroke("@").modifiers()], ["opt_l"])
        self.assertEqual([m.id for m in layout.stroke("€").modifiers()], ["opt_r"])

    def test_iso_keys(self):
        self.assertEqual(layout.stroke("<").key.id, "<")
        self.assertEqual(layout.stroke(">").key.id, "<")
        self.assertEqual(layout.stroke("°").key.id, "^")
        self.assertTrue(layout.stroke("^").dead)

    def test_rows_are_fifteen_units_wide(self):
        for row in range(4):
            keys = [k for k in layout.KEY_LIST if k.row == row]
            self.assertAlmostEqual(max(k.x + k.w for k in keys), 15.0)
            self.assertAlmostEqual(sum(k.w for k in keys), 15.0)

    def test_reach_descriptions(self):
        self.assertEqual(layout.reach(layout.stroke("e")), "up from D")
        self.assertEqual(layout.reach(layout.stroke("z")), "up-left from J")
        self.assertEqual(layout.reach(layout.stroke("b")), "down-right from F")
        self.assertEqual(layout.reach(layout.stroke("ß")), "two rows up from Ö")
        self.assertEqual(layout.reach(layout.stroke("6")), "two rows up, far left from J")

    def test_meta_map(self):
        self.assertEqual(layout.META_MAP["l"], "@")
        self.assertEqual(layout.META_MAP["/"], "\\")

    def test_normalize_text(self):
        text, dropped = layout.normalize_text("„Café“ – naïve\t… ok ✓\n\nnext")
        self.assertEqual(text, '"Cafe" - naive ... ok next')
        self.assertEqual(dropped, 1)
        self.assertEqual(layout.normalize_text("Größe ä ö ü ß")[0], "Größe ä ö ü ß")


if __name__ == "__main__":
    unittest.main()
