import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import requests

import app as web_app
from ai_assistant import AIAssistant


class AIAssistantTests(unittest.TestCase):
    def test_auto_falls_back_to_builtin_and_answers_live_data(self):
        env = {k: v for k, v in os.environ.items() if k not in ("GEMINI_API_KEY", "GROQ_API_KEY")}
        with patch.dict(os.environ, env, clear=True), patch(
            "ai_assistant.requests.get", side_effect=requests.exceptions.ConnectionError("offline")
        ):
            assistant = AIAssistant()

        self.assertEqual(assistant.provider, "builtin")
        self.assertEqual(assistant.model, "edugraph-local-knowledge")
        self.assertTrue(assistant.check_connection())

        region_reply = assistant.chat("Bagaimana profil Kota Surabaya?")
        self.assertIsNone(region_reply["error"])
        self.assertIn("Kota Surabaya", region_reply["response"])
        self.assertIn("SMA", region_reply["response"])
        self.assertIn("SMK", region_reply["response"])

        classification_reply = assistant.chat("Jelaskan metode klasifikasi wilayah prioritas tinjauan SMA")
        self.assertIsNone(classification_reply["error"])
        self.assertIn("Prioritas tinjauan", classification_reply["response"])
        self.assertIn("SMA", classification_reply["response"])

        formula_reply = assistant.chat("Apa rumus murid per sekolah dan pembanding provinsi?")
        self.assertIsNone(formula_reply["error"])
        self.assertIn("jumlah murid total / jumlah sekolah total", formula_reply["response"])

        greeting_reply = assistant.chat("Halo")
        self.assertIsNone(greeting_reply["error"])
        self.assertIn("Halo, dengan saya EduGraph Assistant", greeting_reply["response"])

        thanks_reply = assistant.chat("Terima kasih")
        self.assertIsNone(thanks_reply["error"])
        self.assertIn("Sama-sama", thanks_reply["response"])

    def test_gemini_provider_payload_and_404_model_fallback(self):
        env = {
            k: v
            for k, v in os.environ.items()
            if k not in ("GEMINI_API_KEY", "GEMINI_MODEL", "GROQ_API_KEY")
        }
        env["GEMINI_API_KEY"] = "AIzaSyTestKey1234567890"

        resp_404 = MagicMock()
        resp_404.status_code = 404
        resp_404.text = '{"error": {"message": "Model not found"}}'
        resp_404.json.return_value = {"error": {"message": "Model not found"}}

        resp_200 = MagicMock()
        resp_200.status_code = 200
        resp_200.json.return_value = {
            "candidates": [{"content": {"parts": [{"text": "Halo dari Gemini!"}]}}]
        }

        with patch.dict(os.environ, env, clear=True):
            assistant = AIAssistant()
            self.assertEqual(assistant.provider, "gemini")
            self.assertEqual(assistant.model, "gemini-2.5-flash")
            self.assertTrue(assistant.check_connection())

            with patch("ai_assistant.requests.post", side_effect=[resp_404, resp_200]) as mock_post:
                reply = assistant.chat(
                    "Apa itu EduGraph?",
                    conversation_history=[
                        {"role": "user", "content": "Halo"},
                        {"role": "assistant", "content": "Hai, ada yang bisa dibantu?"},
                    ],
                )

        self.assertEqual(reply, {"response": "Halo dari Gemini!", "error": None})
        self.assertEqual(assistant.model, "gemini-2.5-flash-lite")
        self.assertEqual(mock_post.call_count, 2)

        first_url = mock_post.call_args_list[0].args[0]
        second_url = mock_post.call_args_list[1].args[0]
        self.assertIn("gemini-2.5-flash:generateContent", first_url)
        self.assertIn("gemini-2.5-flash-lite:generateContent", second_url)

        sent_payload = mock_post.call_args_list[0].kwargs["json"]
        self.assertIn("systemInstruction", sent_payload)
        self.assertEqual(
            [turn["role"] for turn in sent_payload["contents"]],
            ["user", "model", "user"],
        )
        self.assertEqual(sent_payload["contents"][-1]["parts"][0]["text"], "Apa itu EduGraph?")

    def test_groq_provider_selection_and_request(self):
        env = {
            k: v
            for k, v in os.environ.items()
            if k not in ("GEMINI_API_KEY", "GROQ_API_KEY", "GROQ_MODEL")
        }
        env["GROQ_API_KEY"] = "gsk_test_key_1234567890"

        resp_200 = MagicMock()
        resp_200.status_code = 200
        resp_200.json.return_value = {
            "choices": [{"message": {"content": "Halo dari Groq!"}}]
        }

        with patch.dict(os.environ, env, clear=True):
            assistant = AIAssistant()
            self.assertEqual(assistant.provider, "groq")
            self.assertEqual(assistant.model, "llama-3.3-70b-versatile")
            self.assertTrue(assistant.check_connection())

            with patch("ai_assistant.requests.post", return_value=resp_200) as mock_post:
                reply = assistant.chat("Jelaskan peta sekolah")

        self.assertEqual(reply, {"response": "Halo dari Groq!", "error": None})
        self.assertEqual(
            mock_post.call_args.args[0],
            "https://api.groq.com/openai/v1/chat/completions",
        )
        self.assertEqual(
            mock_post.call_args.kwargs["headers"]["Authorization"],
            "Bearer gsk_test_key_1234567890",
        )

    def test_flask_health_chat_and_dotenv_loader(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            env_file = Path(tmp_dir) / ".env"
            env_file.write_text(
                "# comment\nTEST_EDUGRAPH_KEY='secret-value'\nEXISTING_KEY=from-file\n",
                encoding="utf-8",
            )
            with patch.dict(os.environ, {"EXISTING_KEY": "already-set"}, clear=False):
                web_app._load_dotenv(env_file)
                self.assertEqual(os.environ.get("TEST_EDUGRAPH_KEY"), "secret-value")
                self.assertEqual(os.environ.get("EXISTING_KEY"), "already-set")

        client = web_app.app.test_client()
        health_resp = client.get("/health")
        self.assertEqual(health_resp.status_code, 200)
        health_data = health_resp.get_json()
        self.assertTrue(health_data["ok"])
        self.assertTrue(health_data["ai_assistant_available"])

        with patch.object(
            web_app.ai_assistant,
            "chat",
            return_value={"response": "Respon uji", "error": None},
        ):
            chat_resp = client.post("/api/chat", json={"message": "Halo"})
            self.assertEqual(chat_resp.status_code, 200)
            self.assertEqual(chat_resp.get_json(), {"response": "Respon uji"})

        empty_resp = client.post("/api/chat", data="not-json", content_type="application/json")
        self.assertEqual(empty_resp.status_code, 400)

        blank_resp = client.post("/api/chat", json={"message": "   "})
        self.assertEqual(blank_resp.status_code, 400)
