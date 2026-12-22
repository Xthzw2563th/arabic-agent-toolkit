import unittest

from arabic_agent_toolkit import (
    convert_digits,
    detect_direction,
    normalize_arabic,
    rtl_ratio,
    slugify_arabic,
    text_stats,
    wrap_bidi,
)


class NormalizeTests(unittest.TestCase):
    def test_strips_diacritics(self):
        self.assertEqual(normalize_arabic("السَّلَامُ عَلَيْكُم"), "السلام عليكم")

    def test_keep_diacritics(self):
        self.assertEqual(
            normalize_arabic("السَّلَامُ", strip_diacritics=False), "السَّلَامُ"
        )

    def test_strips_tatweel(self):
        self.assertEqual(normalize_arabic("مرحبـــا"), "مرحبا")
        self.assertEqual(normalize_arabic("مرحبـــا", strip_tatweel=False), "مرحبـــا")

    def test_normalizes_alef_forms(self):
        self.assertEqual(normalize_arabic("أإآٱ"), "اااا")
        self.assertEqual(normalize_arabic("أحمد", normalize_alef=False), "أحمد")

    def test_alef_maksura_to_ya(self):
        self.assertEqual(normalize_arabic("على موسى"), "علي موسي")
        self.assertEqual(
            normalize_arabic("على", alef_maksura_to_ya=False), "على"
        )

    def test_ta_marbuta_opt_in(self):
        self.assertEqual(normalize_arabic("مدرسة"), "مدرسة")
        self.assertEqual(normalize_arabic("مدرسة", ta_marbuta_to_ha=True), "مدرسه")

    def test_collapse_whitespace(self):
        self.assertEqual(
            normalize_arabic("  مرحبا   بالعالم ", collapse_whitespace=True),
            "مرحبا بالعالم",
        )

    def test_rejects_non_string(self):
        with self.assertRaises(TypeError):
            normalize_arabic(123)  # type: ignore[arg-type]


class DigitTests(unittest.TestCase):
    def test_western_to_arabic_indic(self):
        self.assertEqual(convert_digits("0123456789"), "٠١٢٣٤٥٦٧٨٩")

    def test_western_to_eastern(self):
        self.assertEqual(
            convert_digits("0123456789", to="eastern-arabic-indic"), "۰۱۲۳۴۵۶۷۸۹"
        )

    def test_arabic_indic_to_western(self):
        self.assertEqual(convert_digits("عام ٢٠٢٦", to="western"), "عام 2026")

    def test_eastern_to_arabic_indic(self):
        self.assertEqual(convert_digits("۲۰۲۶", to="arabic-indic"), "٢٠٢٦")

    def test_mixed_input_and_untouched_text(self):
        self.assertEqual(convert_digits("a1٢۳b", to="western"), "a123b")

    def test_unknown_system(self):
        with self.assertRaises(ValueError):
            convert_digits("1", to="roman")


class SlugTests(unittest.TestCase):
    def test_arabic_slug(self):
        self.assertEqual(slugify_arabic("ذكاء اصطناعي"), "dhka-astnaay")

    def test_digits_and_punctuation(self):
        self.assertEqual(slugify_arabic("مشروع ٢٠٢٦!"), "mshrwa-2026")

    def test_mixed_latin(self):
        self.assertEqual(slugify_arabic("Hello عالم"), "hello-aalm")

    def test_collapses_separators_and_strips(self):
        self.assertEqual(slugify_arabic("  مرحبا -- بالعالم  "), "mrhba-balaalm")

    def test_empty(self):
        self.assertEqual(slugify_arabic("!!!"), "")

    def test_custom_separator(self):
        self.assertEqual(slugify_arabic("مرحبا بالعالم", separator="_"), "mrhba_balaalm")


class DirectionTests(unittest.TestCase):
    def test_rtl(self):
        self.assertEqual(detect_direction("مرحبا بالعالم"), "rtl")
        self.assertEqual(rtl_ratio("مرحبا"), 1.0)

    def test_ltr(self):
        self.assertEqual(detect_direction("hello world"), "ltr")
        self.assertEqual(rtl_ratio("hello"), 0.0)

    def test_neutral(self):
        self.assertEqual(detect_direction("123 !?"), "neutral")
        self.assertEqual(rtl_ratio("123"), 0.0)

    def test_mixed_majority_wins(self):
        self.assertEqual(detect_direction("مرحبا hello"), "rtl")
        self.assertEqual(detect_direction("hello world مرحبا"), "ltr")

    def test_wrap_bidi(self):
        self.assertEqual(wrap_bidi("مرحبا"), "\u2067مرحبا\u2069")
        self.assertEqual(wrap_bidi("hello"), "\u2066hello\u2069")
        self.assertEqual(wrap_bidi("123"), "123")
        self.assertEqual(wrap_bidi("123", direction="rtl"), "\u2067123\u2069")


class StatsTests(unittest.TestCase):
    def test_basic_stats(self):
        stats = text_stats("مرحبا بالعالم. كيف حالك؟")
        self.assertEqual(stats["words"], 4)
        self.assertEqual(stats["arabic_words"], 4)
        self.assertEqual(stats["sentences"], 2)
        self.assertEqual(stats["direction"], "rtl")
        self.assertEqual(stats["rtl_ratio"], 1.0)

    def test_mixed_stats(self):
        stats = text_stats("hello مرحبا world")
        self.assertEqual(stats["words"], 3)
        self.assertEqual(stats["arabic_words"], 1)
        self.assertEqual(stats["chars"], len("hello مرحبا world"))

    def test_empty(self):
        stats = text_stats("")
        self.assertEqual(stats["words"], 0)
        self.assertEqual(stats["reading_time_seconds"], 0)
        self.assertEqual(stats["direction"], "neutral")

    def test_reading_time(self):
        stats = text_stats(" ".join(["كلمة"] * 150))
        self.assertEqual(stats["reading_time_seconds"], 60)
        self.assertEqual(stats["reading_time_minutes"], 1.0)


if __name__ == "__main__":
    unittest.main()
