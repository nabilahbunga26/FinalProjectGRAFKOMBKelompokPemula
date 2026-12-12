import unittest
from unittest.mock import MagicMock, patch

import requests

import app as web_app


class SchoolPhotoTests(unittest.TestCase):
    def setUp(self):
        web_app._fetch_school_photo.cache_clear()
        self.client = web_app.app.test_client()

    def test_normalize_wiki_school_query_expands_abbreviations(self):
        self.assertEqual(web_app._normalize_wiki_school_query("SMAN 1 PURI"), "SMA Negeri 1 PURI")
        self.assertEqual(web_app._normalize_wiki_school_query("SMKN 1 TUREN"), "SMK Negeri 1 TUREN")
        self.assertEqual(web_app._normalize_wiki_school_query("SMAS MIFTAHUL ULUM"), "SMA Swasta MIFTAHUL ULUM")
        self.assertEqual(web_app._normalize_wiki_school_query("SMKS PGRI 4 SIDOARJO"), "SMK Swasta PGRI 4 SIDOARJO")

    def test_school_photo_endpoint_returns_matching_wikipedia_thumbnail(self):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "query": {
                "pages": {
                    "101": {
                        "index": 1,
                        "title": "SMA Negeri 9 Surabaya",
                        "thumbnail": {"source": "https://upload.wikimedia.org/sman9sby.jpg"},
                    }
                }
            }
        }

        with patch("app.requests.get", return_value=mock_response) as mock_get:
            resp = self.client.get("/api/sekolah/foto?name=SMAN+9+SURABAYA&kabupaten=Kota+Surabaya")

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(
            resp.get_json(),
            {
                "photo_url": "https://upload.wikimedia.org/sman9sby.jpg",
                "source": "Wikipedia",
                "page_title": "SMA Negeri 9 Surabaya",
            },
        )
        self.assertEqual(
            mock_get.call_args.kwargs["params"]["gsrsearch"],
            "SMA Negeri 9 SURABAYA",
        )

    def test_school_photo_endpoint_rejects_mismatch_and_handles_errors(self):
        mismatch_response = MagicMock()
        mismatch_response.status_code = 200
        mismatch_response.json.return_value = {
            "query": {
                "pages": {
                    "201": {
                        "index": 1,
                        "title": "SMK PGRI 1 Sidoarjo",
                        "thumbnail": {"source": "https://upload.wikimedia.org/wrong.jpg"},
                    },
                    "202": {
                        "index": 2,
                        "title": "Kabupaten Sidoarjo",
                        "thumbnail": {"source": "https://upload.wikimedia.org/kab.jpg"},
                    },
                }
            }
        }

        with patch("app.requests.get", return_value=mismatch_response):
            resp = self.client.get("/api/sekolah/foto?name=SMKS+PGRI+4+SIDOARJO&kabupaten=Kab.+Sidoarjo")

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json(), {"photo_url": None, "source": None, "page_title": None})

        web_app._fetch_school_photo.cache_clear()
        with patch("app.requests.get", side_effect=requests.exceptions.Timeout("timed out")):
            err_resp = self.client.get("/api/sekolah/foto?name=SMAN+1+NGUNUT")

        self.assertEqual(err_resp.status_code, 200)
        self.assertEqual(err_resp.get_json(), {"photo_url": None, "source": None, "page_title": None})

        empty_resp = self.client.get("/api/sekolah/foto")
        self.assertEqual(empty_resp.status_code, 200)
        self.assertEqual(empty_resp.get_json(), {"photo_url": None, "source": None, "page_title": None})
