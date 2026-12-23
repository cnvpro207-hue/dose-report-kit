import tempfile
import unittest
from pathlib import Path

from dose_report_kit import load_readings, render_csv, summarise


def write_csv(text):
    handle = tempfile.NamedTemporaryFile(
        "w", suffix=".csv", delete=False, encoding="utf-8"
    )
    handle.write(text)
    handle.close()
    return Path(handle.name)


class LoadReadingsTests(unittest.TestCase):
    def test_english_headers(self):
        path = write_csv(
            "wearer_id,site,period,dose_msv\n"
            "W-001,Clinic A,2026-01,0.42\n"
            "W-002,Clinic A,2026-01,1.15\n"
        )
        readings = load_readings(path)
        self.assertEqual(len(readings), 2)
        self.assertEqual(readings[0].dose_msv, 0.42)

    def test_french_headers_decimal_comma_semicolon(self):
        path = write_csv(
            "porteur;site;période;dose\n"
            "W-001;Clinique A;2026-01;0,42\n"
        )
        readings = load_readings(path)
        self.assertEqual(readings[0].site, "Clinique A")
        self.assertEqual(readings[0].dose_msv, 0.42)

    def test_negative_dose_rejected(self):
        path = write_csv(
            "wearer_id,site,period,dose_msv\nW-001,Clinic A,2026-01,-1\n"
        )
        with self.assertRaises(ValueError):
            load_readings(path)


class SummariseTests(unittest.TestCase):
    def test_flagging_and_anonymize(self):
        path = write_csv(
            "wearer_id,site,period,dose_msv\n"
            "W-001,Clinic A,2026-01,0.42\n"
            "W-002,Clinic A,2026-01,1.15\n"
            "W-001,Clinic B,2026-01,0.10\n"
        )
        summary = summarise(load_readings(path), 1.0, anonymize=True)
        self.assertEqual(summary["overall"]["count"], 3)
        self.assertEqual(len(summary["flagged_for_review"]), 1)
        self.assertNotIn("W-002", str(summary))


    def test_by_period_and_csv_export(self):
        path = write_csv(
            "wearer_id,site,period,dose_msv\n"
            "W-001,Clinic A,2026-01,0.40\n"
            "W-001,Clinic A,2026-02,0.60\n"
        )
        summary = summarise(load_readings(path))
        self.assertEqual(summary["by_period"]["2026-02"]["mean_msv"], 0.6)
        csv_text = render_csv(summary)
        self.assertIn("group_type,group,readings", csv_text)
        self.assertIn("period,2026-01,1,0.4,0.4,0.4", csv_text)


if __name__ == "__main__":
    unittest.main()
