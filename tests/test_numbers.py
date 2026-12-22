import unittest

from arabic_agent_toolkit import number_to_words


class NumberToWordsTests(unittest.TestCase):
    def test_key_values(self):
        cases = {
            0: "صفر",
            1: "واحد",
            2: "اثنان",
            3: "ثلاثة",
            9: "تسعة",
            10: "عشرة",
            11: "أحد عشر",
            12: "اثنا عشر",
            15: "خمسة عشر",
            19: "تسعة عشر",
            20: "عشرون",
            21: "واحد وعشرون",
            42: "اثنان وأربعون",
            99: "تسعة وتسعون",
            100: "مائة",
            101: "مائة وواحد",
            200: "مائتان",
            315: "ثلاثمائة وخمسة عشر",
            999: "تسعمائة وتسعة وتسعون",
            1000: "ألف",
            1001: "ألف وواحد",
            2000: "ألفان",
            2026: "ألفان وستة وعشرون",
            3000: "ثلاثة آلاف",
            10000: "عشرة آلاف",
            11000: "أحد عشر ألفًا",
            100000: "مائة ألف",
            123456: "مائة وثلاثة وعشرون ألفًا وأربعمائة وستة وخمسون",
            1000000: "مليون",
            2000000: "مليونان",
            3000000: "ثلاثة ملايين",
            11000000: "أحد عشر مليونًا",
            100000000: "مائة مليون",
            101000: "مائة وألف",
            103000: "مائة وثلاثة آلاف",
            999999999: (
                "تسعمائة وتسعة وتسعون مليونًا "
                "وتسعمائة وتسعة وتسعون ألفًا "
                "وتسعمائة وتسعة وتسعون"
            ),
            -5: "سالب خمسة",
        }
        for number, expected in cases.items():
            with self.subTest(number=number):
                self.assertEqual(number_to_words(number), expected)

    def test_out_of_range(self):
        with self.assertRaises(ValueError):
            number_to_words(1_000_000_000)
        with self.assertRaises(ValueError):
            number_to_words(-1_000_000_000)

    def test_rejects_non_int(self):
        with self.assertRaises(TypeError):
            number_to_words(1.5)  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            number_to_words(True)  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
