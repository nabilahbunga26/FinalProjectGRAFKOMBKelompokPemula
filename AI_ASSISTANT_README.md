# 🤖 EduGraph AI Assistant - Complete Guide

## 📌 Overview

EduGraph AI Assistant adalah fitur chatbot AI yang membantu user memahami dan menggunakan platform EduGraph Jatim. Assistant ini:

✅ **Paham semua fitur** platform  
✅ **Kontekstual** - tahu tentang data, metode, dan target user  
✅ **Bilingual ready** - support Bahasa Indonesia  
✅ **Dual backend** - Ollama (dev) atau OpenAI (production)  
✅ **Deployment ready** - siap untuk hosting cloud  

---

## 🎯 Kapan Pakai Mode Mana?

### 🏠 Mode Development (Ollama)
**Kapan pakai:**
- Development di laptop/PC lokal
- Tidak mau bayar API
- Butuh privacy (data tidak keluar)
- Testing fitur AI Assistant

**Setup:** 5 menit (install Ollama + download model)  
**Cost:** FREE  
**Speed:** 2-5 detik per response  

### ☁️ Mode Production (OpenAI)
**Kapan pakai:**
- Deploy ke Render/Railway/Vercel
- Website live untuk public
- Butuh reliability & speed
- Banyak concurrent users

**Setup:** 2 menit (daftar OpenAI + set API key)  
**Cost:** ~$5-10/bulan untuk 100-200 users/hari  
**Speed:** 1-2 detik per response  

---

## 🚀 Quick Start

### Option 1: Development (Ollama) - 5 Menit

```powershell
# 1. Download & Install Ollama
# https://ollama.com/download/windows

# 2. Pull model Qwen
ollama pull qwen2.5:3b

# 3. Verify
ollama list
# Output: qwen2.5:3b    2.0 GB    ...

# 4. Start Flask app
python app.py

# 5. Open browser
# http://127.0.0.1:5000
# Klik icon robot di kanan bawah!
```

### Option 2: Production (OpenAI) - 2 Menit

```bash
# 1. Daftar OpenAI
# https://platform.openai.com/signup

# 2. Buat API key
# https://platform.openai.com/api-keys

# 3. Set environment variable
export OPENAI_API_KEY="sk-your-key-here"
# Windows: set OPENAI_API_KEY=sk-your-key-here

# 4. Start Flask app
python app.py

# 5. AI akan auto pakai OpenAI!
```

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────┐
│  Frontend (Browser)                     │
│  ┌────────────────────────────────┐    │
│  │ Floating Button (Robot Icon)   │    │
│  │ Chat Panel with Messages       │    │
│  │ Quick Action Buttons           │    │
│  └────────────────────────────────┘    │
└──────────────┬──────────────────────────┘
               │ POST /api/chat
               │ {message, history}
               ▼
┌─────────────────────────────────────────┐
│  Backend (Flask)                        │
│  ┌────────────────────────────────┐    │
│  │ app.py → ai_assistant.py       │    │
│  │                                 │    │
│  │ Auto-detect provider:           │    │
│  │ - Has OPENAI_API_KEY? → OpenAI │    │
│  │ - No API key? → Ollama         │    │
│  └────────────────────────────────┘    │
└──────────┬──────────────┬───────────────┘
           │              │
  OPENAI_API_KEY?        No key
           │              │
           ▼              ▼
  ┌──────────────┐  ┌──────────────┐
  │ OpenAI API   │  │ Ollama       │
  │ (Cloud)      │  │ (Local)      │
  │              │  │              │
  │ gpt-3.5      │  │ qwen2.5:3b   │
  │ $0.0015/1K   │  │ FREE         │
  └──────────────┘  └──────────────┘
```

---

## 📁 File Structure

```
├── ai_assistant.py              # Backend service (dual provider)
├── static/
│   ├── js/
│   │   └── ai-assistant.js      # Frontend widget
│   └── css/
│       └── refined.css          # Widget styling
├── templates/
│   └── base.html                # Widget HTML
│
├── .env.example                 # Environment template
├── DEPLOYMENT_AI.md             # Production deployment guide
├── INSTALL_AI_ASSISTANT.md      # Ollama setup guide
├── QUICK_START_AI.txt           # Quick reference
└── AI_ASSISTANT_README.md       # This file
```

---

## 🎨 Features

### 1. **Floating Widget**
- Icon robot di kanan bawah (tidak mengganggu)
- Smooth slide-up animation
- Badge notification (optional)
- Mobile responsive

### 2. **Chat Interface**
- User & assistant message bubbles
- Avatar icons
- Loading animation (typing dots)
- Auto-scroll ke message baru
- Error handling dengan pesan friendly

### 3. **Quick Actions**
- 3 shortcut buttons untuk pertanyaan umum:
  - "Cara pakai dashboard"
  - "Klasifikasi wilayah"
  - "Export data"
- Customize sesuai kebutuhan

### 4. **Context Awareness**
AI paham tentang:
- 38 kabupaten/kota Jawa Timur
- 3,683 titik sekolah SMA/SMK
- Metode perhitungan rasio
- Klasifikasi wilayah (Prioritas/Perlu/Pemantauan)
- Fitur dashboard, peta, query
- Target user (policy makers, peneliti, NGO, media)

### 5. **Status Indicator**
- **Online**: Hijau (AI ready)
- **Offline**: Orange (perlu setup)
- Shows provider: "OpenAI" atau "Qwen LLM"

---

## 🔧 Customization

### Ubah System Context

Edit `ai_assistant.py` → method `_build_system_context()`:

```python
def _build_system_context(self) -> str:
    return """Kamu adalah EduGraph Assistant...
    
    ## CUSTOM RULES
    - Tambahkan aturan khusus di sini
    - Contoh: Selalu mention sumber data
    - Contoh: Jawab maksimal 3 paragraf
    """
```

### Tambah Quick Actions

Edit `templates/base.html`:

```html
<button class="ai-quick-btn" data-message="Pertanyaan custom">
  <i class="bi bi-icon-name"></i> Label Button
</button>
```

### Ubah Model OpenAI

Edit `ai_assistant.py` → line ~30:

```python
# Ganti ke GPT-4 (lebih pintar, lebih mahal)
self.model = "gpt-4"

# Atau GPT-4-turbo (balance)
self.model = "gpt-4-turbo-preview"
```

### Ubah Max Tokens (Response Length)

Edit `ai_assistant.py` → method `_chat_openai()`:

```python
"max_tokens": 500,  # Default
# Ganti jadi 1000 untuk response lebih panjang
```

---

## 🧪 Testing

### Test Local Development

```bash
# 1. Health check
curl http://127.0.0.1:5000/health

# Expected output:
{
  "ai_assistant_available": true,
  "ai_provider": "ollama",
  "ai_model": "qwen2.5:3b"
}

# 2. Test chat endpoint
curl -X POST http://127.0.0.1:5000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Halo", "history": []}'

# Expected: JSON dengan field "response"
```

### Test Production

```bash
# Replace with your domain
curl https://your-app.onrender.com/health

# Expected:
{
  "ai_assistant_available": true,
  "ai_provider": "openai",
  "ai_model": "gpt-3.5-turbo"
}
```

---

## 📊 Performance

### Response Time

| Provider | Model | Avg Response | First Load |
|----------|-------|--------------|------------|
| Ollama | qwen2.5:3b | 2-5s | 10-20s |
| Ollama | qwen2.5:7b | 5-10s | 15-30s |
| OpenAI | gpt-3.5 | 1-2s | 1-2s |
| OpenAI | gpt-4 | 3-5s | 3-5s |

### Cost Comparison

| Provider | Model | Cost per 1K msgs | 10K msgs/month |
|----------|-------|------------------|----------------|
| Ollama | qwen2.5:3b | FREE | FREE |
| OpenAI | gpt-3.5 | $0.30 | $3 |
| OpenAI | gpt-4 | $6.00 | $60 |

---

## 🔒 Security

### 1. API Key Protection

```bash
# NEVER commit API key to Git!
# Check .gitignore includes:
.env
.env.local
.env.production
```

### 2. Rate Limiting

Tambah rate limiting di `app.py`:

```python
from flask_limiter import Limiter

limiter = Limiter(app, key_func=lambda: request.remote_addr)

@app.route("/api/chat", methods=["POST"])
@limiter.limit("20 per minute")  # Max 20 messages per menit
def chat_with_assistant():
    # ...
```

### 3. Input Validation

```python
# Already implemented in app.py
user_message = data.get("message", "").strip()
if not user_message:
    return jsonify({"error": "Message is required"}), 400
```

---

## 🐛 Common Issues

### Issue 1: Icon tidak muncul

**Solusi:**
```bash
# Hard refresh browser
Ctrl + Shift + R (Windows)
Cmd + Shift + R (Mac)
```

### Issue 2: "Ollama tidak terhubung"

**Check:**
```powershell
curl http://localhost:11434
ollama list
```

**Fix:**
```powershell
ollama serve
```

### Issue 3: "OpenAI API error"

**Check API key:**
```bash
echo $OPENAI_API_KEY
# Harus mulai dengan "sk-"
```

**Check credit:**
https://platform.openai.com/account/usage

### Issue 4: Response sangat lambat

**Ollama:**
- Close aplikasi lain
- Pakai model lebih kecil (qwen2.5:3b)

**OpenAI:**
- Upgrade ke paid plan
- Reduce max_tokens

---

## 📈 Monitoring

### Check Usage

**OpenAI:**
```
https://platform.openai.com/account/usage
```

**Flask Logs:**
```bash
# Development
# Check terminal output

# Production (Render)
render logs --tail
```

### Set Alerts

**OpenAI Dashboard:**
- Settings → Limits → Email alerts
- Set threshold: $10/day

---

## 🎓 Example Conversations

### User: "Bagaimana cara menggunakan dashboard?"

**AI Response:**
```
Dashboard EduGraph Jatim memiliki beberapa cara penggunaan:

1. **Filter Data**: Gunakan dropdown di bagian atas untuk filter:
   - Jenjang: SMA atau SMK
   - Status: Negeri, Swasta, atau Semua
   - Wilayah: Pilih dari 38 kabupaten/kota

2. **Lihat Metrik**: Panel metrik utama menampilkan:
   - Cakupan wilayah
   - Jumlah sekolah
   - Total murid
   - Kandidat tinjauan (jika data guru tersedia)

3. **Eksplorasi Chart**: Chart ranking menampilkan wilayah dengan 
   rasio murid/sekolah tertinggi. Garis orange adalah pembanding provinsi.

4. **Peta Interaktif**: Scroll ke bawah untuk peta sebaran sekolah. 
   Klik titik untuk detail sekolah.

Ada yang ingin dijelaskan lebih detail?
```

### User: "Jelaskan klasifikasi wilayah"

**AI Response:**
```
Klasifikasi wilayah menggunakan rule-based reasoning dengan 2 indikator:

**Prioritas Tinjauan**:
- Murid/sekolah > acuan provinsi DAN
- Murid/guru > acuan provinsi
→ Kedua indikator tinggi = perlu perhatian prioritas

**Perlu Ditinjau**:
- Hanya 1 dari 2 indikator > acuan
→ Monitoring lebih ketat

**Pemantauan**:
- Kedua indikator ≤ acuan
→ Situasi relatif seimbang

PENTING: Ini hanya penyaring awal, bukan rekomendasi kebijakan 
resmi. Validasi lebih lanjut tetap diperlukan.
```

---

## 🔄 Updates & Maintenance

### Update Model

**Ollama:**
```bash
# Pull latest version
ollama pull qwen2.5:3b

# Remove old version
ollama rm qwen2.5:3b
```

**OpenAI:**
```python
# Edit ai_assistant.py
self.model = "gpt-3.5-turbo-0125"  # Latest version
```

### Monitor Costs

```bash
# Weekly check
# 1. OpenAI usage dashboard
# 2. Render/Railway billing
# 3. Set budget alerts
```

---

## 📚 Resources

**Documentation:**
- [Ollama Docs](https://ollama.com/docs)
- [OpenAI API Docs](https://platform.openai.com/docs)
- [Flask Docs](https://flask.palletsprojects.com)

**Deployment:**
- [Render Guide](https://render.com/docs)
- [Railway Guide](https://docs.railway.app)

**Cost Calculator:**
- [OpenAI Pricing](https://openai.com/pricing)
- [Token Counter](https://platform.openai.com/tokenizer)

---

## ✅ Checklist Deployment

Sebelum deploy ke production:

- [ ] Test AI locally (Ollama atau OpenAI)
- [ ] Daftar OpenAI account & top up credit
- [ ] Set `OPENAI_API_KEY` di hosting environment
- [ ] Test `/health` endpoint return `ai_assistant_available: true`
- [ ] Test chat di production URL
- [ ] Set monitoring & alerts
- [ ] Add `.env` to `.gitignore`
- [ ] Update README dengan URL production

---

## 🎉 Congratulations!

AI Assistant siap digunakan! 

**Local Dev**: Icon robot → Chat dengan Qwen  
**Production**: Icon robot → Chat dengan OpenAI  

**Happy coding! 🚀**
