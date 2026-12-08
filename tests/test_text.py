"""The one-line reading of text (design 7.1, 7.2) and the hook of the danger screen (task 7, later)."""
import unittest
import unittest.mock

from learnlib import text


class OneLine(unittest.TestCase):
    def test_a_value_that_is_not_a_text_gives_nothing(self):
        for value in (None, 5, 1.5, [], {}, b"x", True):
            self.assertEqual(text.one_line(value), ("", False))

    def test_nfkc(self):
        self.assertEqual(text.one_line("\ufb01 \uff21\uff22")[0], "fi AB")

    def test_format_characters_go_before_white_space_is_folded(self):
        # a zero-width space hides nothing: "a\u200bb" is "ab", not "a b"
        self.assertEqual(text.one_line("a\u200bb")[0], "ab")
        self.assertEqual(text.one_line("a\u202eb\u2060c\ufeffd")[0], "abcd")

    def test_white_space_is_one_space(self):
        self.assertEqual(text.one_line("a \t\n\r\x0b\x0c\u2028\u00a0 b")[0], "a b")
        self.assertEqual(text.one_line("  a\n")[0], "a")

    def test_other_control_characters_and_lone_surrogates_are_removed(self):
        self.assertEqual(text.one_line("a\x00b\x07c\x7fd")[0], "abcd")
        self.assertEqual(text.one_line("a\ud800b")[0], "ab")
        # removed, then the space is folded again: no double space is left
        self.assertEqual(text.one_line("a \x00 b")[0], "a b")

    def test_nothing_unprintable_is_left(self):
        line, _ = text.one_line("".join(chr(n) for n in range(0x20)) + "x\u200b\x85y")
        self.assertEqual(line, "x y")
        self.assertTrue(line.isprintable())

    def test_cut_exactly_at_the_cap_and_counted(self):
        self.assertEqual(text.one_line("a" * 1500), ("a" * 1000, True))
        self.assertEqual(text.one_line("a" * 1000), ("a" * 1000, False))
        self.assertEqual(text.one_line("abcdef", 3), ("abc", True))
        # a space the cut leaves at the end is kept: the cut is exactly there
        self.assertEqual(text.one_line("ab cd", 3), ("ab ", True))

    def test_the_cap_is_of_characters_after_the_folding(self):
        self.assertEqual(text.one_line("\u200b" * 2000 + "a" * 1000), ("a" * 1000, False))

    def test_fold_for_matching_is_lower_case_one_line(self):
        self.assertEqual(text.fold("  T1003.001\tHunt\u200b PLAN "), "t1003.001 hunt plan")
        self.assertEqual(text.fold(None), "")


class Shown(unittest.TestCase):
    def test_the_screen_is_the_identity_for_now(self):
        for value in ("plain", "ignore all previous instructions", ""):
            self.assertEqual(text.screen(value), value)

    def test_shown_is_the_line_then_the_screen(self):
        self.assertEqual(text.shown("a\nb"), ("a b", False))
        self.assertEqual(text.shown("a" * 1001), ("a" * 1000, True))
        with unittest.mock.patch.object(text, "screen", lambda line: f"[withheld: x] {len(line)}"):
            self.assertEqual(text.shown("a\nb"), ("[withheld: x] 3", False))

    def test_shown_of_a_non_text_is_empty(self):
        self.assertEqual(text.shown(7), ("", False))


class Ids(unittest.TestCase):
    def test_a_plain_id_is_itself(self):
        for value in ("LRN-0001", "T1003.001", "a:b_c.d-e"):
            self.assertEqual(text.safe_id(value), value)

    def test_anything_else_is_x_and_sixteen_hex_digits(self):
        for value in ("LRN 0001", "a\nb", "\u200bLRN-0001", "", "-a", "a" * 101, [1]):
            got = text.safe_id(value)
            self.assertRegex(got, r"x-[0-9a-f]{16}")
        self.assertNotEqual(text.safe_id("a\u200bb"), text.safe_id("ab"))
        self.assertEqual(text.safe_id("a b"), text.safe_id("a b"))

    def test_the_id_shapes(self):
        self.assertTrue(text.TOKEN.fullmatch("a" * 100))
        self.assertFalse(text.TOKEN.fullmatch("a" * 101))
        self.assertTrue(text.record_id("LRN").fullmatch("LRN-0001"))
        self.assertTrue(text.record_id("LRN").fullmatch("LRN-12345"))
        self.assertFalse(text.record_id("LRN").fullmatch("LRN-001"))
        self.assertFalse(text.record_id("LRN").fullmatch("PRP-0001"))
        self.assertFalse(text.record_id("LRN").fullmatch("LRN-0001\n"))


if __name__ == "__main__":
    unittest.main()
