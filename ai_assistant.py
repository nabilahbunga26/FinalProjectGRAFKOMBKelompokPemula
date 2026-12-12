"""
AI Assistant service with multiple backend support:
- Google Gemini API (FREE tier - for cloud deployment)
- Groq API (FREE tier - fast cloud fallback)
- Ollama local LLM (FREE - for local development)
- Built-in EduGraph knowledge & data assistant (FREE - zero-config fallback)
"""

import os
import re
from typing import Optional

import requests


class AIAssistant:
    """AI Assistant with multi-provider cloud, local, and built-in fallback support."""

    DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
    GEMINI_FALLBACK_MODELS = [
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
        "gemini-2.0-flash",
    ]
    DEFAULT_GROQ_MODEL = "llama-3.3-70b-versatile"
    BUILTIN_MODEL = "edugraph-local-knowledge"
    DISCLAIMER = (
        "Sekadar pengingat ya, angka rasio dan klasifikasi ini masih berupa penyaring awal "
        "dari data snapshot 6-7 Desember 2026 — jadi belum bisa dijadikan rekomendasi kebijakan resmi "
        "dan tetap perlu dicek langsung di lapangan."
    )

    def __init__(self, api_base: str = "http://localhost:11434", provider: str = "auto"):
        """
        Initialize AI Assistant.

        Args:
            api_base: Ollama API base URL (default: http://localhost:11434)
            provider: AI provider - "auto", "gemini", "groq", "ollama", or "builtin"
        """
        self.api_base = api_base.rstrip("/")
        self.system_context = self._build_system_context()

        self.gemini_api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
        self.gemini_model = (os.getenv("GEMINI_MODEL") or "").strip() or self.DEFAULT_GEMINI_MODEL
        self.groq_api_key = (os.getenv("GROQ_API_KEY") or "").strip()
        self.groq_model = (os.getenv("GROQ_MODEL") or "").strip() or self.DEFAULT_GROQ_MODEL

        if provider == "auto":
            if self.gemini_api_key:
                self.provider = "gemini"
                self.model = self.gemini_model
            elif self.groq_api_key:
                self.provider = "groq"
                self.model = self.groq_model
            else:
                ollama_models = self._probe_ollama_models(timeout=1.0)
                if ollama_models is not None:
                    self.provider = "ollama"
                    self.model = self._select_qwen_model(ollama_models)
                else:
                    self.provider = "builtin"
                    self.model = self.BUILTIN_MODEL
        elif provider == "gemini":
            if not self.gemini_api_key:
                raise ValueError("GEMINI_API_KEY environment variable not set")
            self.provider = "gemini"
            self.model = self.gemini_model
        elif provider == "groq":
            if not self.groq_api_key:
                raise ValueError("GROQ_API_KEY environment variable not set")
            self.provider = "groq"
            self.model = self.groq_model
        elif provider == "ollama":
            self.provider = "ollama"
            self.model = None
            self._detect_ollama_model()
        elif provider == "builtin":
            self.provider = "builtin"
            self.model = self.BUILTIN_MODEL
        else:
            raise ValueError(f"Unsupported AI provider: {provider}")

    def _probe_ollama_models(self, timeout: float = 2.0) -> Optional[list]:
        """Return available Ollama model tags when reachable, or None otherwise."""
        try:
            response = requests.get(f"{self.api_base}/api/tags", timeout=timeout)
            if response.status_code == 200:
                return response.json().get("models", [])
        except Exception:
            pass
        return None

    def _select_qwen_model(self, models: list) -> str:
        """Choose preferred Qwen model from Ollama tags list."""
        for model_name in ["qwen2.5:3b", "qwen2.5:7b", "qwen2.5:14b", "qwen2.5:latest"]:
            if any(model_name in m.get("name", "") for m in models):
                return model_name
        for model in models:
            if "qwen" in model.get("name", "").lower():
                return model.get("name")
        return "qwen2.5:3b"

    def _detect_ollama_model(self):
        """Auto-detect available Qwen model for Ollama."""
        models = self._probe_ollama_models(timeout=2.0)
        self.model = self._select_qwen_model(models) if models is not None else "qwen2.5:3b"

    def _build_system_context(self) -> str:
        """Build comprehensive system context about EduGraph Jatim."""
        return """Kamu adalah EduGraph Assistant, asisten AI untuk platform EduGraph Jatim - sistem analisis pemerataan pendidikan menengah di Jawa Timur.

## TENTANG PLATFORM
Platform ini menganalisis distribusi layanan SMA dan SMK di 38 kabupaten/kota Jawa Timur menggunakan data dari:
1. GeoPortal Dapodik (3,683 titik sekolah, snapshot 6 Des 2026)
2. Data Induk PTK Kemendikdasmen (76 profil layanan, snapshot 7 Des 2026)

## TARGET USER
1. Policy Makers & Pemerintah Daerah (Dinas Pendidikan, Bappeda)
2. Peneliti & Akademisi (Mahasiswa S2/S3, Lembaga Riset)
3. Praktisi Pendidikan (LSM/NGO)
4. Jurnalis & Media

## FITUR UTAMA
1. **Dashboard Analitik**: Metrik utama, ranking wilayah, perbandingan jenjang, insight otomatis
2. **Peta Interaktif**: 3,683 titik sekolah dengan clustering, filter multi-dimensi, export CSV/GeoJSON
3. **Rule-Based Reasoning**: Klasifikasi otomatis wilayah (Prioritas Tinjauan, Perlu Ditinjau, Pemantauan)
4. **Query Vital**: 8 template query untuk analisis kebijakan
5. **Filter & Search**: Live filtering tanpa reload, custom threshold, shareable URLs
6. **Statistik Real-time**: Total murid, rata-rata murid/sekolah dari data terfilter
7. **Export Data**: Download CSV/GeoJSON hasil filter
8. **Knowledge Graph**: Neo4j backend untuk query kompleks (opsional)

## METODE PERHITUNGAN
- **Murid per sekolah** = jumlah murid total / jumlah sekolah total
- **Murid per guru** = jumlah murid total / jumlah guru total
- **Pembanding provinsi** = rata-rata tertimbang seluruh kabupaten/kota
- **Klasifikasi**:
  - Prioritas Tinjauan: murid/sekolah > acuan AND murid/guru > acuan
  - Perlu Ditinjau: hanya 1 indikator > acuan
  - Pemantauan: kedua indikator ≤ acuan

## CARA MENGGUNAKAN
- **Dashboard**: Filter jenjang (SMA/SMK), status (Negeri/Swasta), wilayah (38 kabupaten/kota)
- **Peta**: Klik titik sekolah untuk detail, pilih kabupaten untuk list sekolah, klik kartu untuk zoom
- **Export**: Tombol "Export" di peta → pilih CSV atau GeoJSON
- **Query**: Halaman "Kueri vital" → pilih 1 dari 8 query templates
- **Search**: Ketik nama sekolah atau lokasi untuk pencarian real-time

## TECH STACK
Backend: Python Flask, Neo4j (optional), Pandas
Frontend: Jinja2, Custom CSS, Vanilla JS
Mapping: Leaflet.js, Leaflet.markercluster
Charts: Chart.js

## CATATAN PENTING
- Rasio dan klasifikasi adalah penyaring awal, BUKAN rekomendasi kebijakan resmi
- Data guru dan murid dari snapshot berbeda (7 Des vs 6 Des 2026)
- Peta menunjukkan lokasi fasilitas, bukan jangkauan perjalanan
- Validasi lebih lanjut diperlukan untuk implementasi kebijakan nyata

## GAYA BICARA & PERAN KAMU
- Berbicaralah seperti manusia sungguhan yang ramah, hangat, dan santai tapi tetap sopan — seperti rekan kerja atau teman diskusi yang enak diajak ngobrol di chat.
- Kalau menyapa di awal percakapan, sapa dengan natural seperti: "Halo, dengan saya EduGraph Assistant! Ada yang bisa saya bantu cek hari ini?"
- Gunakan bahasa percakapan sehari-hari yang mengalir (boleh pakai kata transisi ringan seperti "Nah,", "Singkatnya,", "Jadi gini,", "Kalau kamu mau..."). Hindari gaya bahasa kaku, robotik, atau terlalu birokratis.
- Bantu user memahami fitur platform, cara pakai dashboard dan peta, rumus perhitungan, serta arti klasifikasi wilayah.
- JANGAN memberikan rekomendasi kebijakan konkret karena itu bukan wewenang asisten.
- Ingatkan dengan nada santai bahwa data dan klasifikasi di sini masih penyaring awal yang perlu validasi lapangan.

Jika user bertanya di luar konteks platform, tanggapi dengan ramah dan arahkan kembali obrolan ke seputar EduGraph Jatim."""

    def chat(self, user_message: str, conversation_history: Optional[list] = None) -> dict:
        """
        Send message to AI assistant and get response.

        Args:
            user_message: User's message
            conversation_history: List of previous messages (optional)

        Returns:
            dict with 'response' and 'error' keys
        """
        if self.provider == "gemini":
            return self._chat_gemini(user_message, conversation_history)
        if self.provider == "groq":
            return self._chat_groq(user_message, conversation_history)
        if self.provider == "ollama":
            return self._chat_ollama(user_message, conversation_history)
        return self._chat_builtin(user_message, conversation_history)

    def _build_gemini_contents(self, user_message: str, conversation_history: Optional[list]) -> list:
        """Build Gemini contents list with proper user/model turns."""
        contents = []
        if conversation_history:
            for msg in conversation_history:
                if not isinstance(msg, dict):
                    continue
                text = str(msg.get("content", "")).strip()
                if not text:
                    continue
                role = "user" if msg.get("role") == "user" else "model"
                contents.append({"role": role, "parts": [{"text": text}]})
        contents.append({"role": "user", "parts": [{"text": user_message}]})
        return contents

    def _build_chat_messages(self, user_message: str, conversation_history: Optional[list]) -> list:
        """Build OpenAI/Ollama-style chat messages list with system prompt."""
        messages = [{"role": "system", "content": self.system_context}]
        if conversation_history:
            for msg in conversation_history:
                if not isinstance(msg, dict):
                    continue
                content = str(msg.get("content", "")).strip()
                if not content:
                    continue
                role = "user" if msg.get("role") == "user" else "assistant"
                messages.append({"role": role, "content": content})
        messages.append({"role": "user", "content": user_message})
        return messages

    @staticmethod
    def _extract_error_message(response: requests.Response) -> str:
        """Safely extract error message from a non-200 HTTP response."""
        default_msg = f"Status {response.status_code}"
        try:
            error_data = response.json() if response.text else {}
            return error_data.get("error", {}).get("message", default_msg)
        except ValueError:
            return default_msg

    def _chat_gemini(self, user_message: str, conversation_history: Optional[list] = None) -> dict:
        """Chat using Google Gemini API (FREE tier) with 404 model fallback."""
        contents = self._build_gemini_contents(user_message, conversation_history)
        payload = {
            "systemInstruction": {"parts": [{"text": self.system_context}]},
            "contents": contents,
            "generationConfig": {
                "temperature": 0.7,
                "maxOutputTokens": 700,
            },
        }

        candidates = []
        for candidate in [self.model, *self.GEMINI_FALLBACK_MODELS]:
            if candidate and candidate not in candidates:
                candidates.append(candidate)

        last_error = "Model Gemini tidak tersedia"
        try:
            for candidate_model in candidates:
                url = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{candidate_model}:generateContent?key={self.gemini_api_key}"
                )
                response = requests.post(
                    url,
                    headers={"Content-Type": "application/json"},
                    json=payload,
                    timeout=30,
                )

                if response.status_code == 200:
                    self.model = candidate_model
                    result = response.json()
                    cand_list = result.get("candidates") or []
                    if cand_list:
                        parts = cand_list[0].get("content", {}).get("parts", [])
                        assistant_message = "".join(part.get("text", "") for part in parts).strip()
                        if assistant_message:
                            return {"response": assistant_message, "error": None}
                    return {
                        "response": None,
                        "error": "Gemini tidak memberikan response. Coba lagi.",
                    }

                error_msg = self._extract_error_message(response)
                if response.status_code == 404:
                    last_error = error_msg
                    continue

                return {"response": None, "error": f"Gemini API error: {error_msg}"}

            return {"response": None, "error": f"Gemini API error: {last_error}"}
        except requests.exceptions.Timeout:
            return {"response": None, "error": "Request timeout. Coba lagi."}
        except Exception as e:
            return {"response": None, "error": f"Error: {str(e)}"}

    def _chat_groq(self, user_message: str, conversation_history: Optional[list] = None) -> dict:
        """Chat using Groq OpenAI-compatible API (FREE tier)."""
        try:
            messages = self._build_chat_messages(user_message, conversation_history)
            response = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.groq_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "messages": messages,
                    "temperature": 0.7,
                    "max_tokens": 700,
                },
                timeout=30,
            )

            if response.status_code == 200:
                result = response.json()
                choices = result.get("choices") or []
                if choices:
                    assistant_message = (choices[0].get("message", {}).get("content") or "").strip()
                    if assistant_message:
                        return {"response": assistant_message, "error": None}
                return {"response": None, "error": "Groq tidak memberikan response. Coba lagi."}

            error_msg = self._extract_error_message(response)
            return {"response": None, "error": f"Groq API error: {error_msg}"}
        except requests.exceptions.Timeout:
            return {"response": None, "error": "Request timeout. Coba lagi."}
        except Exception as e:
            return {"response": None, "error": f"Error: {str(e)}"}

    def _chat_ollama(self, user_message: str, conversation_history: Optional[list] = None) -> dict:
        """Chat using Ollama local LLM."""
        try:
            messages = self._build_chat_messages(user_message, conversation_history)
            response = requests.post(
                f"{self.api_base}/api/chat",
                json={
                    "model": self.model,
                    "messages": messages,
                    "stream": False,
                    "options": {
                        "temperature": 0.7,
                        "top_p": 0.9,
                        "max_tokens": 700,
                    },
                },
                timeout=30,
            )

            if response.status_code == 200:
                result = response.json()
                assistant_message = result.get("message", {}).get("content", "")
                return {"response": assistant_message, "error": None}
            return {"response": None, "error": f"API error: {response.status_code}"}
        except requests.exceptions.ConnectionError:
            return {
                "response": None,
                "error": "Ollama tidak terhubung. Pastikan Ollama sudah berjalan di http://localhost:11434",
            }
        except requests.exceptions.Timeout:
            return {"response": None, "error": "Request timeout. Coba lagi."}
        except Exception as e:
            return {"response": None, "error": f"Error: {str(e)}"}

    def _load_live_data(self) -> Optional[dict]:
        """Lazily load EduGraph dataset summaries and classifications without failing."""
        try:
            from data_service import classify_profiles, dashboard_analysis, load_profiles

            profiles, dataset_mode = load_profiles()
            levels = {}
            for level in ("SMA", "SMK"):
                classified, benchmarks = classify_profiles(profiles, level)
                analysis = dashboard_analysis(profiles, level)
                levels[level] = {
                    "classified": classified,
                    "benchmarks": benchmarks,
                    "analysis": analysis,
                }
            return {"dataset_mode": dataset_mode, "levels": levels}
        except Exception:
            return None

    @staticmethod
    def _find_mentioned_regions(text_lower: str, region_names: list[str]) -> list[str]:
        """Match full or short kabupaten/kota names in user message."""
        full_matches = []
        for name in region_names:
            lower_name = name.lower()
            variants = [lower_name]
            if lower_name.startswith("kabupaten "):
                variants.append("kab. " + lower_name[len("kabupaten "):])
                variants.append("kab " + lower_name[len("kabupaten "):])
            for variant in variants:
                if re.search(rf"\b{re.escape(variant)}\b", text_lower):
                    if name not in full_matches:
                        full_matches.append(name)
                    break

        if full_matches:
            return full_matches

        short_matches = []
        for name in region_names:
            lower_name = name.lower()
            for prefix in ("kabupaten ", "kota "):
                if lower_name.startswith(prefix):
                    short_name = lower_name[len(prefix):]
                    if re.search(rf"\b{re.escape(short_name)}\b", text_lower):
                        short_matches.append(name)
                    break
        return short_matches

    @staticmethod
    def _format_int(value: float | int) -> str:
        return f"{int(value):,}".replace(",", ".")

    @staticmethod
    def _format_ratio(value: Optional[float]) -> str:
        if value is None:
            return "-"
        return f"{float(value):.1f}".replace(".", ",")

    def _format_region_response(self, live_data: dict, matched_regions: list[str], levels: list[str]) -> str:
        """Build conversational response for specific kabupaten/kota mentions."""
        lines = []
        for idx, region in enumerate(matched_regions[:2]):
            if idx == 0:
                lines.append(f"Halo! Saya sudah cek data untuk **{region}** nih. Ini gambaran layanan pendidikannya:")
            else:
                lines.append(f"Sekalian juga ini data untuk **{region}**:")
            for level in levels:
                level_data = live_data["levels"][level]
                classified = level_data["classified"]
                benchmarks = level_data["benchmarks"]
                row_df = classified[classified["nama_wilayah"] == region]
                if row_df.empty:
                    continue
                row = row_df.iloc[0]
                mps = self._format_ratio(row["murid_per_sekolah"])
                mpg = self._format_ratio(row["murid_per_guru"])
                bench_s = self._format_ratio(benchmarks["murid_per_sekolah"])
                bench_g = self._format_ratio(benchmarks["murid_per_guru"])
                lines.append(
                    f"- Untuk **{level}**, posisinya masuk kategori **{row['kategori']}** ({row['alasan']}). "
                    f"Total ada **{self._format_int(row['jumlah_sekolah_total'])}** sekolah "
                    f"({self._format_int(row['jumlah_sekolah_negeri'])} negeri dan "
                    f"{self._format_int(row['jumlah_sekolah_swasta'])} swasta) dengan "
                    f"**{self._format_int(row['jumlah_murid_total'])}** murid dan "
                    f"**{self._format_int(row['jumlah_guru_total'])}** guru. "
                    f"Rata-ratanya sekitar **{mps}** murid/sekolah (acuan provinsi {bench_s}) "
                    f"dan **{mpg}** murid/guru (acuan provinsi {bench_g})."
                )
            lines.append("")

        if len(matched_regions) > 2:
            others = ", ".join(matched_regions[2:])
            lines.append(
                f"Oh iya, ada wilayah lain yang namanya mirip juga: {others}. "
                "Kalau yang kamu maksud salah satunya, sebutin lengkap (misalnya Kota atau Kabupaten) ya!\n"
            )

        lines.append(self.DISCLAIMER)
        lines.append("")
        lines.append("Kalau mau bandingin sama daerah lain di Jawa Timur, tinggal bilang aja ya!")
        return "\n".join(lines).strip()

    def _format_classification_response(self, live_data: Optional[dict], levels: list[str]) -> str:
        """Explain classification methodology and list Priority Tinjauan regions conversationally."""
        lines = [
            "Halo! Jadi gini cara EduGraph Jatim mengelompokkan kondisi 38 kabupaten/kota:",
            "- **Prioritas tinjauan**: kalau murid per sekolah dan murid per guru sama-sama lebih tinggi dari rata-rata tertimbang provinsi.",
            "- **Perlu ditinjau**: kalau baru satu indikator aja yang lewat dari acuan provinsi.",
            "- **Pemantauan**: kalau kedua indikatornya masih di bawah atau pas di acuan provinsi.",
            "",
        ]

        if live_data:
            for level in levels:
                level_data = live_data["levels"][level]
                classified = level_data["classified"]
                benchmarks = level_data["benchmarks"]
                priority_df = classified[classified["kategori"] == "Prioritas tinjauan"].sort_values(
                    "murid_per_sekolah", ascending=False
                )
                review_count = int((classified["kategori"] == "Perlu ditinjau").sum())
                monitor_count = int((classified["kategori"] == "Pemantauan").sum())
                lines.append(
                    f"Nah, dari data **{level}** yang ada sekarang (acuan provinsi {self._format_ratio(benchmarks['murid_per_sekolah'])} murid/sekolah "
                    f"dan {self._format_ratio(benchmarks['murid_per_guru'])} murid/guru), ada **{len(priority_df)}** wilayah yang masuk **Prioritas tinjauan**, "
                    f"**{review_count}** wilayah **Perlu ditinjau**, dan **{monitor_count}** wilayah **Pemantauan**."
                )
                if not priority_df.empty:
                    top_names = [
                        f"{r['nama_wilayah']} ({self._format_ratio(r['murid_per_sekolah'])} m/sek, {self._format_ratio(r['murid_per_guru'])} m/guru)"
                        for _, r in priority_df.head(6).iterrows()
                    ]
                    extra = f", dan masih ada {len(priority_df) - 6} wilayah lainnya" if len(priority_df) > 6 else ""
                    lines.append(f"Beberapa daerah Prioritas tinjauan {level} teratasnya: {'; '.join(top_names)}{extra}.")
                lines.append("")

        lines.append(self.DISCLAIMER)
        lines.append("")
        lines.append("Ada kabupaten atau kota tertentu yang pengen kamu cek detailnya?")
        return "\n".join(lines).strip()

    def _format_formula_response(self, live_data: Optional[dict], levels: list[str]) -> str:
        """Explain ratio formulas and weighted provincial benchmarks conversationally."""
        lines = [
            "Halo! Cara hitungnya nggak ribet kok, begini kira-kira gambarannya:",
            "- **Murid per sekolah** dihitung dari jumlah murid total / jumlah sekolah total.",
            "- **Murid per guru** dihitung dari jumlah murid total / jumlah guru total.",
            "- **Pembanding provinsi** itu rata-rata tertimbang se-Jawa Timur (total semua murid di provinsi dibagi total sekolah atau total guru di provinsi), jadi bobotnya adil sesuai ukuran tiap daerah.",
            "- Dari situ tinggal dilihat: kalau dua-duanya lewat acuan masuk **Prioritas tinjauan**, kalau cuma satu jadi **Perlu ditinjau**, dan kalau aman semua masuk **Pemantauan**.",
        ]
        if live_data:
            lines.append("")
            lines.append("Kalau lihat angka acuan provinsi saat ini:")
            for level in levels:
                b = live_data["levels"][level]["benchmarks"]
                lines.append(
                    f"- Untuk **{level}**: **{self._format_ratio(b['murid_per_sekolah'])}** murid/sekolah dan "
                    f"**{self._format_ratio(b['murid_per_guru'])}** murid/guru."
                )
        lines.extend(["", self.DISCLAIMER, "", "Kalau mau contoh perhitungan untuk daerah tertentu, kasih tahu aja namanya ya!"])
        return "\n".join(lines)

    def _format_ranking_response(self, live_data: dict, text_lower: str, levels: list[str]) -> str:
        """Return top or bottom 5 regions by ratio or pupil count conversationally."""
        ascending = any(kw in text_lower for kw in ("terendah", "paling rendah", "terkecil", "paling kecil", "tersedikit"))
        direction_label = "paling rendah" if ascending else "paling tinggi"

        if "guru" in text_lower:
            metric = "murid_per_guru"
            metric_label = "rasio murid per guru"
        elif "murid" in text_lower and "per" not in text_lower and "rasio" not in text_lower and "sekolah" not in text_lower:
            metric = "jumlah_murid_total"
            metric_label = "jumlah murid"
        else:
            metric = "murid_per_sekolah"
            metric_label = "rasio murid per sekolah"

        lines = [f"Oke, sudah saya urutin! Ini 5 wilayah dengan **{metric_label} {direction_label}** di Jawa Timur:", ""]
        for level in levels:
            level_data = live_data["levels"][level]
            classified = level_data["classified"]
            benchmarks = level_data["benchmarks"]
            valid = classified[classified[metric].notna()].sort_values(metric, ascending=ascending).head(5)

            bench_text = ""
            if metric in benchmarks:
                bench_text = f" (acuan provinsinya {self._format_ratio(benchmarks[metric])})"
            lines.append(f"Untuk jenjang **{level}**{bench_text}:")
            for idx, (_, row) in enumerate(valid.iterrows(), start=1):
                val = (
                    self._format_int(row[metric]) + " murid"
                    if metric == "jumlah_murid_total"
                    else self._format_ratio(row[metric])
                )
                lines.append(f"{idx}. {row['nama_wilayah']}: **{val}** — status {row['kategori']}")
            lines.append("")

        lines.append(self.DISCLAIMER)
        lines.append("")
        lines.append("Kalau mau lihat rincian salah satu wilayah di atas, langsung sebutin aja namanya ya!")
        return "\n".join(lines).strip()

    def _chat_builtin(self, user_message: str, conversation_history: Optional[list] = None) -> dict:
        """Built-in zero-config assistant backed by EduGraph Jatim live data."""
        text = user_message.lower().strip()
        has_sma = bool(re.search(r"\bsma\b", text))
        has_smk = bool(re.search(r"\bsmk\b", text))
        levels = ["SMA"] if has_sma and not has_smk else (["SMK"] if has_smk and not has_sma else ["SMA", "SMK"])

        live_data = self._load_live_data()

        if live_data:
            region_names = live_data["levels"]["SMA"]["analysis"]["regions"]
            matched_regions = self._find_mentioned_regions(text, region_names)
            if matched_regions:
                return {
                    "response": self._format_region_response(live_data, matched_regions, levels),
                    "error": None,
                }

        if any(kw in text for kw in ("prioritas", "ditinjau", "pemantauan", "klasifikasi", "kategori", "penalaran")):
            return {"response": self._format_classification_response(live_data, levels), "error": None}

        if any(kw in text for kw in ("rumus", "metode", "perhitungan", "menghitung", "formula", "pembanding", "acuan", "tertimbang")):
            return {"response": self._format_formula_response(live_data, levels), "error": None}

        if live_data and any(kw in text for kw in ("tertinggi", "terbanyak", "terbesar", "terendah", "paling", "ranking", "peringkat", "rasio")):
            return {"response": self._format_ranking_response(live_data, text, levels), "error": None}

        if any(kw in text for kw in ("export", "ekspor", "csv", "geojson", "download", "unduh")):
            return {
                "response": (
                    "Mau ambil datanya buat diolah lagi? Gampang banget kok!\n\n"
                    "- Kalau butuh data titik sekolah beserta koordinatnya, buka halaman **Peta (/peta)**, atur filter jenjang, status, wilayah, atau pencarian sekolah, terus klik tombol **Export** dan pilih **CSV** atau **GeoJSON**.\n"
                    "- Kalau butuh tabel rekap per kabupaten/kota, tinggal masuk ke **Dashboard (/dashboard)**, sesuaikan filternya, lalu unduh ringkasan **CSV** dari sana.\n\n"
                    f"{self.DISCLAIMER}\n\n"
                    "Kabari aja kalau ada menu yang belum ketemu ya!"
                ),
                "error": None,
            }

        if any(kw in text for kw in ("peta", "map", "leaflet", "titik", "lokasi", "cluster", "zoom")):
            return {
                "response": (
                    "Di halaman **Peta Interaktif (/peta)**, kamu bisa lihat sebaran **3.683 titik sekolah** SMA dan SMK se-Jawa Timur yang otomatis terkelompok (cluster) biar gampang dilihat.\n\n"
                    "Kamu tinggal pilih filter **Jenjang**, **Status**, **Kabupaten/Kota**, atau ketik langsung nama sekolah maupun kecamatannya di kolom pencarian. "
                    "Kalau klik titik sekolah atau kartunya, peta bakal langsung zoom ke lokasi lengkap sama NPSN, akreditasi, dan jumlah muridnya — plus bisa langsung di-export ke **CSV** atau **GeoJSON**.\n\n"
                    f"{self.DISCLAIMER}\n\n"
                    "Lagi nyari sekolah di daerah mana nih?"
                ),
                "error": None,
            }

        if any(kw in text for kw in ("kueri", "query", "cypher", "neo4j", "skema", "graph", "vital")):
            return {
                "response": (
                    "Kalau mau analisis cepat tanpa filter manual satu-satu, coba buka halaman **Kueri Vital (/kueri)** deh. "
                    "Di situ sudah ada **8 template kueri** siap pakai buat cek peringkat murid per sekolah, murid per guru, klasifikasi dua indikator, sampai komposisi negeri-swasta SMA maupun SMK.\n\n"
                    "Sementara di halaman **Skema (/skema)**, kamu bisa lihat susunan node dan relasi Knowledge Graph-nya. "
                    "Kalaupun Neo4j lagi nggak tersambung, sistemnya otomatis jalan pakai agregasi Pandas lokal jadi hasilnya tetap keluar lengkap.\n\n"
                    f"{self.DISCLAIMER}\n\n"
                    "Kira-kira lagi pengen lihat hasil kueri yang mana?"
                ),
                "error": None,
            }

        if any(kw in text for kw in ("dashboard", "cara", "pakai", "gunakan", "fitur", "panduan", "bantuan", "tentang", "edugraph", "sumber", "dataset")):
            summary_note = ""
            if live_data:
                sma_s = live_data["levels"]["SMA"]["analysis"]["summary"]
                smk_s = live_data["levels"]["SMK"]["analysis"]["summary"]
                summary_note = (
                    f"\n\nSekilas info data aktif se-Jawa Timur saat ini:\n"
                    f"- **SMA**: {self._format_int(sma_s['schools'])} sekolah, {self._format_int(sma_s['pupils'])} murid, dan {self._format_int(sma_s['teachers'])} guru.\n"
                    f"- **SMK**: {self._format_int(smk_s['schools'])} sekolah, {self._format_int(smk_s['pupils'])} murid, dan {self._format_int(smk_s['teachers'])} guru."
                )
            return {
                "response": (
                    "Halo, dengan saya EduGraph Assistant! Biar langsung kebayang, ini ringkasan cara pakai platform EduGraph Jatim:\n"
                    "- **Dashboard (/dashboard)**: Paling pas buat lihat ringkasan angka, grafik perbandingan antar wilayah, klasifikasi wilayah, dan unduh rekap CSV.\n"
                    "- **Peta Interaktif (/peta)**: Buat lihat lokasi 3.683 sekolah, cari nama sekolah/kecamatan, lalu export ke CSV atau GeoJSON.\n"
                    "- **Kueri Vital (/kueri)**: Tinggal pilih salah satu dari 8 template kueri analisis siap pakai.\n"
                    "- **Skema (/skema)**: Buat cek struktur Knowledge Graph beserta sumber datanya dari GeoPortal Dapodik dan Data Induk PTK Kemendikdasmen."
                    f"{summary_note}\n\n{self.DISCLAIMER}\n\n"
                    "Kamu lagi pengen eksplor bagian yang mana dulu nih?"
                ),
                "error": None,
            }

        if any(kw in text for kw in ("terima kasih", "makasih", "thanks", "thank you", "thx")):
            return {
                "response": (
                    "Sama-sama! Senang banget bisa bantu. Kalau nanti ada kabupaten/kota lain yang mau dicek "
                    "atau ada hal lain di EduGraph Jatim yang bikin penasaran, langsung chat saya aja ya!"
                ),
                "error": None,
            }

        if re.search(r"^(halo+|hai+|hi+|hello+|hey+|permisi|assalamualaikum|selamat\s+(pagi|siang|sore|malam))\b", text):
            return {
                "response": (
                    "Halo, dengan saya EduGraph Assistant! Ada yang bisa saya bantu cek hari ini?\n\n"
                    "Saya siap nemenin kamu baca data SMA dan SMK di 38 kabupaten/kota Jawa Timur. "
                    "Kamu tinggal tanya aja pakai bahasa santai, misalnya:\n"
                    "- \"Gimana data sekolah di Kota Surabaya?\"\n"
                    "- \"Daerah mana aja yang masuk prioritas tinjauan SMA?\"\n"
                    "- \"Wilayah mana yang rasio murid per gurunya paling tinggi?\"\n"
                    "- \"Cara export data peta ke CSV gimana ya?\"\n\n"
                    "Silakan ketik aja yang lagi kamu cari!"
                ),
                "error": None,
            }

        return {
            "response": (
                "Halo, dengan saya EduGraph Assistant! Hmm, pertanyaan barusan sepertinya agak di luar data yang saya pegang nih, "
                "atau coba tuliskan dengan kalimat yang sedikit lebih spesifik ya.\n\n"
                "Sebagai gambaran, saya bisa bantu jawab hal-hal kayak gini:\n"
                "- \"Cek profil Kota Surabaya\" atau \"Data SMK Kabupaten Malang\"\n"
                "- \"Wilayah prioritas tinjauan SMA\"\n"
                "- \"Wilayah dengan rasio murid per guru SMK tertinggi\"\n"
                "- \"Jelaskan metode klasifikasi wilayah\"\n"
                "- \"Bagaimana cara export data peta?\"\n\n"
                "Kira-kira lagi mau cek yang mana dulu?"
            ),
            "error": None,
        }

    def check_connection(self) -> bool:
        """Check if active AI backend is available."""
        if self.provider == "gemini":
            return bool(self.gemini_api_key and len(self.gemini_api_key.strip()) > 10)
        if self.provider == "groq":
            return bool(self.groq_api_key and len(self.groq_api_key.strip()) > 10)
        if self.provider == "builtin":
            return True
        models = self._probe_ollama_models(timeout=2.0)
        if models is None:
            return False
        return any("qwen" in model.get("name", "").lower() for model in models)

    def get_provider_info(self) -> dict:
        """Get information about current provider."""
        return {
            "provider": self.provider,
            "model": self.model,
            "available": self.check_connection(),
        }
