# 🆓 CARA DAPETIN GEMINI API KEY (100% GRATIS!)

## 🎉 KABAR BAIK!

**Google Gemini API itu GRATIS!** Gak perlu kartu kredit, gak perlu bayar!

### Benefit Gemini Free Tier:
✅ **GRATIS selamanya** (bukan trial!)  
✅ **Gak perlu kartu kredit**  
✅ **Unlimited requests** (ada rate limit per menit tapi generous)  
✅ **Model terbaru**: Gemini 2.0 Flash  
✅ **Respon cepat**: 1-2 detik  
✅ **Perfect untuk production**  

**Limit**: 15 requests per menit (cukup banget untuk website kamu!)

---

## 📝 LANGKAH DAPETIN API KEY (5 MENIT)

### Step 1: Buka Google AI Studio

**URL**: https://aistudio.google.com/

- Login pake akun Google kamu (Gmail)
- Klik "Get API Key" di navbar

### Step 2: Buat API Key

1. Klik tombol **"Create API Key"**
2. Pilih **"Create API key in new project"** (atau pilih project existing)
3. Tunggu beberapa detik
4. API key muncul! Format: `AIza...` (panjang ~40 karakter)

### Step 3: Copy API Key

- Klik icon **Copy** atau select & copy manual
- **SIMPAN** di tempat aman (Notepad, Notes app)
- Jangan share ke siapa-siapa!

---

## 🔧 CARA PAKAI DI PROJECT

### Option A: Set Environment Variable (Recommended)

**Windows PowerShell**:
```powershell
$env:GEMINI_API_KEY="AIzaSy..."
python app.py
```

**Windows CMD**:
```cmd
set GEMINI_API_KEY=AIzaSy...
python app.py
```

**Linux/Mac**:
```bash
export GEMINI_API_KEY="AIzaSy..."
python app.py
```

### Option B: Buat File .env

Buat file baru: `.env` (di root folder project)

```bash
# File: .env
GEMINI_API_KEY=AIzaSy-your-actual-key-here
FLASK_SECRET_KEY=random-secret-string
```

**JANGAN commit .env ke Git!** (sudah ada di .gitignore)

---

## ✅ TESTING

### 1. Check Health Endpoint

Buka browser:
```
http://127.0.0.1:5000/health
```

**Output Expected**:
```json
{
  "ok": true,
  "ai_assistant_available": true,
  "ai_provider": "gemini",
  "ai_model": "gemini-2.0-flash-exp"
}
```

✅ **`ai_assistant_available: true`** = AI siap pakai!

### 2. Test Chat Widget

1. Buka: http://127.0.0.1:5000
2. Klik icon robot di kanan bawah
3. Ketik: "Halo"
4. AI respon dalam 1-2 detik dengan Bahasa Indonesia!
5. Status indicator: **● Online · Gemini**

---

## 🎯 PERBANDINGAN PROVIDER

| Provider | Cost | Speed | Limit | Setup Time |
|----------|------|-------|-------|------------|
| **Google Gemini** ✅ | **FREE** | 1-2s | 15 req/min | **5 menit** |
| OpenAI GPT-3.5 | $5-10/bulan | 1-2s | No limit (paid) | 10 menit |
| Ollama Local | FREE | 3-5s | No limit | 10 menit |

**Winner**: **Google Gemini** = Gratis + Cepat + Mudah! 🏆

---

## 🚀 DEPLOY KE PRODUCTION (RENDER/RAILWAY)

### Render.com

1. Push ke GitHub
2. Buka: https://dashboard.render.com
3. New Web Service → Connect repo
4. **Environment Variables**:
   ```
   GEMINI_API_KEY=AIzaSy-your-key
   FLASK_SECRET_KEY=random-string
   ```
5. Deploy!

**Cost**: $0 (Render free tier) + $0 (Gemini free) = **100% GRATIS!** 🎉

### Railway.app

1. Push ke GitHub
2. Buka: https://railway.app
3. New Project → Deploy from GitHub
4. **Environment Variables**:
   ```
   GEMINI_API_KEY=AIzaSy-your-key
   FLASK_SECRET_KEY=random-string
   ```
5. Deploy!

**Cost**: $5 kredit gratis per bulan (cukup untuk testing!)

---

## 🔒 SECURITY TIPS

### 1. Jangan Commit API Key!

**Check `.gitignore` sudah include:**
```
.env
.env.local
.env.production
```

### 2. Restrict API Key (Optional)

Di Google AI Studio:
1. Klik API key kamu
2. Pilih "Restrict key"
3. Set restrictions:
   - **HTTP referrers**: Domain website kamu
   - **API restrictions**: Hanya Gemini API

### 3. Monitor Usage

**Google AI Studio Dashboard**:
- Lihat jumlah requests hari ini
- Track quota remaining
- Set alerts (optional)

---

## 🐛 TROUBLESHOOTING

### ❌ Error: "API key not valid"

**Solusi**:
```powershell
# Check API key
echo $env:GEMINI_API_KEY
# Harus mulai dengan "AIza"

# Generate key baru:
# https://aistudio.google.com/app/apikey
```

### ❌ Error: "Resource exhausted"

**Penyebab**: Rate limit exceeded (15 req/min)

**Solusi**: Tunggu 1 menit, coba lagi

### ❌ AI Tidak Respon

**Check**:
```powershell
# 1. API key sudah di-set?
echo $env:GEMINI_API_KEY

# 2. Restart server
# Ctrl+C, lalu:
python app.py

# 3. Health check
# http://127.0.0.1:5000/health
```

---

## 📊 QUOTA & LIMITS

### Free Tier:

| Metric | Limit |
|--------|-------|
| **Requests per Minute** | 15 RPM |
| **Requests per Day** | Unlimited* |
| **Tokens per Request** | 32K input, 8K output |
| **Cost** | **$0.00** |

*Unlimited dengan rate limit per menit

### Cukup Gak untuk Website?

**Example**: Website dengan 100 user/hari
- 100 user × 5 messages = 500 messages/hari
- 500 messages / 1440 menit = **0.35 messages/menit**
- Limit: 15 messages/menit

**Result**: **Cukup banget!** Bahkan untuk 1000 user/hari masih aman! 🎉

---

## 💡 TIPS & TRICKS

### 1. Simpan API Key di Environment Variable

Jangan hardcode di code! Pakai `.env` file.

### 2. Add Retry Logic (Optional)

Jika kena rate limit, auto-retry after 1 detik:

```python
import time

def chat_with_retry(message):
    try:
        return ai_assistant.chat(message)
    except RateLimitError:
        time.sleep(1)
        return ai_assistant.chat(message)
```

### 3. Cache Common Responses (Advanced)

Simpan response untuk pertanyaan umum di memory/Redis.

---

## 🎓 RESOURCES

**Official Docs**:
- Google AI Studio: https://aistudio.google.com/
- Gemini API Docs: https://ai.google.dev/docs
- Pricing (Free!): https://ai.google.dev/pricing

**Community**:
- Reddit: r/GoogleGeminiAI
- Discord: Google AI Discord

---

## ✅ CHECKLIST SETUP

Sebelum pakai:

- [ ] Daftar Google AI Studio
- [ ] Generate API key
- [ ] Copy key (mulai dengan "AIza...")
- [ ] Set environment variable `GEMINI_API_KEY`
- [ ] Restart Flask server
- [ ] Check `/health` endpoint
- [ ] Test chat widget di browser
- [ ] Status indicator shows "● Online · Gemini"
- [ ] AI respon dalam Bahasa Indonesia

---

## 🎉 KESIMPULAN

**Google Gemini API = GRATIS SELAMANYA!**

✅ Gak perlu kartu kredit  
✅ Gak perlu bayar subscription  
✅ Setup cuma 5 menit  
✅ Perfect untuk production  
✅ Respon cepat & akurat  

**Total cost untuk hosting**:
- Hosting (Render free): $0
- AI (Gemini free): $0
- **Total**: **$0.00/bulan** 🎉

**GRATIS SELAMANYA! SELAMAT CODING! 🚀**

---

## 📧 Need Help?

Baca dokumentasi atau tanya AI Assistant-nya langsung! 😄

**Selamat menggunakan Gemini API yang GRATIS! 🎊**
