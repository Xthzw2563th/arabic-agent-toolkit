import unittest
from datetime import date, timedelta

from arabic_agent_toolkit import gregorian_to_hijri, hijri_to_gregorian
from arabic_agent_toolkit.calendar import (
    hijri_month_length,
    is_hijri_leap_year,
)


class CalendarTests(unittest.TestCase):
    def test_known_dates_tabular(self):
        # 1 Muharram 1445 AH (tabular/civil) == 19 July 2023.
        self.assertEqual(gregorian_to_hijri(date(2023, 7, 19)).isoformat(), "1445-01-01")
        self.assertEqual(hijri_to_gregorian(1445, 1, 1), date(2023, 7, 19))
        # 1 Ramadan 1445 AH (tabular/civil) == 11 March 2024.
        self.assertEqual(gregorian_to_hijri(date(2024, 3, 11)).isoformat(), "1445-09-01")
        self.assertEqual(hijri_to_gregorian(1445, 9, 1), date(2024, 3, 11))
        # Epoch.
        self.assertEqual(hijri_to_gregorian(1, 1, 1), date(622, 7, 19))

    def test_month_names(self):
        result = gregorian_to_hijri(date(2024, 3, 11))
        self.assertEqual(result.month_name_ar, "رمضان")
        self.assertEqual(result.month_name_en, "Ramadan")
        self.assertIn("tabular", str(result))

    def test_round_trip_gregorian(self):
        start = date(2020, 1, 1)
        for offset in range(0, 3650, 37):
            original = start + timedelta(days=offset)
            hijri = gregorian_to_hijri(original)
            with self.subTest(original=original):
                self.assertEqual(
                    hijri_to_gregorian(hijri.year, hijri.month, hijri.day), original
                )

    def test_round_trip_hijri(self):
        for year in range(1440, 1455):
            for month in range(1, 13):
                for day in (1, 15, hijri_month_length(year, month)):
                    gregorian = hijri_to_gregorian(year, month, day)
                    with self.subTest(year=year, month=month, day=day):
                        result = gregorian_to_hijri(gregorian)
                        self.assertEqual(
                            (result.year, result.month, result.day), (year, month, day)
                        )

    def test_leap_years_and_month_lengths(self):
        # Tabular cycle: years 2,5,7,10,13,16,18,21,24,26,29 of each 30 are leap.
        self.assertTrue(is_hijri_leap_year(1445))  # 1445 % 30 == 5
        self.assertFalse(is_hijri_leap_year(1444))
        self.assertEqual(hijri_month_length(1445, 12), 30)
        self.assertEqual(hijri_month_length(1444, 12), 29)
        self.assertEqual(hijri_month_length(1445, 1), 30)
        self.assertEqual(hijri_month_length(1445, 2), 29)

    def test_invalid_dates(self):
        with self.assertRaises(ValueError):
            hijri_to_gregorian(1444, 12, 30)  # not a leap year
        with self.assertRaises(ValueError):
            hijri_to_gregorian(1445, 13, 1)
        with self.assertRaises(ValueError):
            hijri_to_gregorian(1445, 1, 0)
        with self.assertRaises(ValueError):
            hijri_to_gregorian(0, 1, 1)


if __name__ == "__main__":
    unittest.main()
