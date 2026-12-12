import unittest

import app as web_app
from data_service import equity_statistics, load_profiles, region_capacity_needs
from map_service import subdistrict_access_gaps


class PolicyResearchAdvocacyTests(unittest.TestCase):
    def test_equity_statistics_and_capacity_needs(self):
        profiles, _ = load_profiles()

        for level in ("SMA", "SMK"):
            stats = equity_statistics(profiles, level)
            self.assertEqual(stats["level"], level)
            self.assertEqual(stats["total_regions"], 38)
            school_ratio = stats["school_ratio"]
            self.assertIsNotNone(school_ratio)
            self.assertGreater(school_ratio["max"], school_ratio["min"])
            self.assertGreater(school_ratio["cv_pct"], 0)
            self.assertGreater(school_ratio["max_min_ratio"], 1.0)
            self.assertIsNotNone(stats["private_ratio_corr"])
            self.assertIsNotNone(stats["teacher_ratio"])

        benchmarks = {"murid_per_sekolah": 500.0, "murid_per_guru": 20.0}
        high_need = region_capacity_needs(
            {"jumlah_sekolah_total": 10, "jumlah_murid_total": 6200, "jumlah_guru_total": 250},
            benchmarks,
        )
        self.assertEqual(high_need, {"needed_schools": 3, "needed_teachers": 60})

        already_ok = region_capacity_needs(
            {"jumlah_sekolah_total": 10, "jumlah_murid_total": 4500, "jumlah_guru_total": 300},
            benchmarks,
        )
        self.assertEqual(already_ok, {"needed_schools": 0, "needed_teachers": 0})

    def test_subdistrict_access_gaps(self):
        for level in ("SMA", "SMK"):
            result = subdistrict_access_gaps(level)
            self.assertEqual(result["level"], level)
            self.assertGreater(result["total_subdistricts"], 100)
            self.assertGreater(result["no_public_count"], 0)
            self.assertEqual(len(result["gaps"]), result["no_public_count"])
            first_gap = result["gaps"][0]
            self.assertIn("kabupaten", first_gap)
            self.assertIn("kecamatan", first_gap)
            self.assertGreater(first_gap["private_schools"], 0)

        with self.assertRaises(ValueError):
            subdistrict_access_gaps("SMP")

    def test_home_studio_and_policy_brief_routes(self):
        client = web_app.app.test_client()

        home_resp = client.get("/")
        self.assertEqual(home_resp.status_code, 200)
        home_html = home_resp.get_data(as_text=True)
        self.assertIn("Pemerataan Akses", home_html)
        self.assertIn("Simulator What-If", home_html)
        self.assertIn("edugraph-logo.svg", home_html)
        self.assertIn("topbar-live-clock", home_html)
        self.assertIn("clean-portal.css", home_html)
        self.assertIn("mobile-nav-toggle", home_html)
        self.assertIn("hero-media-bg", home_html)
        self.assertIn("hero-edugraph.jpg", home_html)
        self.assertNotIn("youtube.com/embed", home_html)

        for route in ("/dashboard", "/kueri", "/skema"):
            resp = client.get(route)
            self.assertEqual(resp.status_code, 200)

        studio_resp = client.get("/studio")
        self.assertEqual(studio_resp.status_code, 200)
        studio_html = studio_resp.get_data(as_text=True)
        self.assertIn('Simulator "What-If" Kapasitas Wilayah', studio_html)
        self.assertIn("Kecamatan Tanpa Sekolah Negeri", studio_html)
        self.assertIn("Statistik Ketimpangan", studio_html)

        brief_default = client.get("/laporan")
        self.assertEqual(brief_default.status_code, 200)
        self.assertIn("RINGKASAN BUKTI WILAYAH", brief_default.get_data(as_text=True))

        brief_sby = client.get("/laporan?wilayah=Kota+Surabaya")
        self.assertEqual(brief_sby.status_code, 200)
        brief_sby_html = brief_sby.get_data(as_text=True)
        self.assertIn("Kota Surabaya", brief_sby_html)
        self.assertIn("5 Sekolah dengan Murid Terbanyak", brief_sby_html)

        brief_invalid = client.get("/laporan?wilayah=Tidak+Ada")
        self.assertEqual(brief_invalid.status_code, 400)
