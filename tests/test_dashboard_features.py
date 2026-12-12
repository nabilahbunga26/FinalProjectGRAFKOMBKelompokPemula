import unittest
from unittest.mock import patch

import pandas as pd

import app as web_app
from data_service import CSV_COLUMNS, dashboard_analysis, load_profiles, normalize_profiles, query_results


def sample_profiles():
    return pd.DataFrame([
        {
            "kode_wilayah": code,
            "nama_wilayah": name,
            "jenjang": "SMA",
            "periode_data": "Snapshot uji",
            "jumlah_sekolah_negeri": public_schools,
            "jumlah_sekolah_swasta": private_schools,
            "jumlah_guru_negeri": 0,
            "jumlah_guru_swasta": 0,
            "jumlah_murid_negeri": public_pupils,
            "jumlah_murid_swasta": private_pupils,
            "sumber": "Sumber uji",
            "url_sumber": "https://example.test/data",
        }
        for code, name, public_schools, private_schools, public_pupils, private_pupils in (
            ("1", "Kabupaten Alpha", 1, 0, 90, 0),
            ("2", "Kabupaten Beta", 2, 8, 200, 600),
            ("3", "Kota Gamma", 0, 1, 0, 20),
        )
    ], columns=CSV_COLUMNS)


class DashboardAnalysisTests(unittest.TestCase):
    def test_snapshot_periods_and_imported_teacher_queries(self):
        sample = sample_profiles()
        sample["periode_data"] = "Snapshot 6-7 Desember 2026"
        normalize_profiles(sample)
        sample.loc[0, "periode_data"] = "Snapshot berbeda"
        with self.assertRaises(ValueError):
            normalize_profiles(sample)

        profiles, mode = load_profiles()
        self.assertEqual(mode, "csv")
        self.assertEqual(len(profiles), 76)
        self.assertEqual(profiles["periode_data"].nunique(), 1)
        for level, expected_total, query_id, classification_id in (
            ("SMA", 34878, 3, 5),
            ("SMK", 50622, 4, 6),
        ):
            level_profiles = profiles[profiles["jenjang"] == level]
            teacher_total = int(
                level_profiles["jumlah_guru_negeri"].sum()
                + level_profiles["jumlah_guru_swasta"].sum()
            )
            self.assertEqual(teacher_total, expected_total)
            results, detail = query_results(profiles, level, query_id)
            self.assertFalse(detail.get("unavailable", False))
            self.assertEqual(len(results), 38)
            self.assertTrue(results["murid_per_guru"].gt(0).all())
            classifications, classification_detail = query_results(
                profiles, level, classification_id
            )
            self.assertFalse(classification_detail.get("unavailable", False))
            self.assertEqual(len(classifications), 38)
            self.assertTrue(classifications["kategori"].isin({
                "Prioritas tinjauan", "Perlu ditinjau", "Pemantauan",
            }).all())

    def test_weighted_gap_distribution_and_distinct_leaders(self):
        result = dashboard_analysis(sample_profiles(), "SMA")

        self.assertAlmostEqual(result["benchmarks"]["murid_per_sekolah"], 910 / 12)
        self.assertEqual(result["insights"]["above_average_regions"], 2)
        self.assertEqual(result["insights"]["distribution"], {
            "below": 1,
            "near": 1,
            "above": 1,
            "total": 3,
        })
        self.assertEqual(result["insights"]["highest_ratio"]["region"], "Kabupaten Alpha")
        self.assertEqual(result["insights"]["highest_pupils"]["region"], "Kabupaten Beta")

        rows = {row["nama_wilayah"]: row for row in result["rows"]}
        self.assertAlmostEqual(rows["Kabupaten Alpha"]["selisih_persen"], (90 / (910 / 12) - 1) * 100)
        self.assertAlmostEqual(rows["Kabupaten Beta"]["porsi_sekolah_swasta_pct"], 80)
        private_share = result["insights"]["facts"]["private_share"]
        self.assertEqual(private_share["region"], "Kota Gamma")
        self.assertEqual((private_share["private_schools"], private_share["schools"]), (1, 1))
        concentration_gap = result["insights"]["facts"]["concentration_gap"]
        self.assertEqual(concentration_gap["region"], "Kota Gamma")
        self.assertLess(concentration_gap["gap"], 0)

    def test_status_and_region_filters_recompute_ratios_without_changing_region_options(self):
        profiles = sample_profiles()
        all_status = dashboard_analysis(profiles, "SMA")
        private = dashboard_analysis(profiles, "SMA", "Swasta")
        one_region = dashboard_analysis(profiles, "SMA", "Semua", "Kota Gamma")

        self.assertEqual(private["summary"]["schools"], 9)
        self.assertAlmostEqual(private["benchmarks"]["murid_per_sekolah"], 620 / 9)
        self.assertEqual(len(private["rows"]), 2)
        self.assertEqual(private["regions"], all_status["regions"])
        self.assertEqual(one_region["summary"]["schools"], 1)
        self.assertEqual(one_region["summary"]["pupils"], 20)
        self.assertEqual(one_region["summary"]["regions"], 1)
        self.assertEqual([row["nama_wilayah"] for row in one_region["rows"]], ["Kota Gamma"])

    def test_teacher_gap_uses_teacher_benchmark_when_teacher_counts_exist(self):
        profiles = sample_profiles()
        profiles["jumlah_guru_negeri"] = [10, 100, 10]
        result = dashboard_analysis(profiles, "SMA")
        rows = {row["nama_wilayah"]: row for row in result["rows"]}

        self.assertAlmostEqual(result["benchmarks"]["murid_per_guru"], 910 / 120)
        self.assertAlmostEqual(
            rows["Kabupaten Alpha"]["selisih_murid_per_guru_persen"],
            (9 / (910 / 120) - 1) * 100,
        )

    def test_invalid_status_and_region_are_rejected(self):
        profiles = sample_profiles()

        with self.assertRaises(ValueError):
            dashboard_analysis(profiles, "SMA", "Campuran")
        with self.assertRaises(ValueError):
            dashboard_analysis(profiles, "SMA", region="Wilayah tidak dikenal")


class DashboardDownloadTests(unittest.TestCase):
    def test_csv_export_respects_level_status_and_region(self):
        client = web_app.app.test_client()
        with patch.object(web_app, "active_data", return_value=(sample_profiles(), "csv")):
            response = client.get(
                "/unduh/ringkasan.csv?jenjang=SMA&status=Swasta&wilayah=Kota%20Gamma"
            )

        self.assertEqual(response.status_code, 200)
        csv_text = response.get_data(as_text=True)
        self.assertIn("Wilayah,Jenjang,Status filter", csv_text)
        self.assertIn("Kota Gamma,SMA,Swasta,20,1", csv_text)
        self.assertNotIn("Kabupaten Alpha", csv_text)


if __name__ == "__main__":
    unittest.main()
