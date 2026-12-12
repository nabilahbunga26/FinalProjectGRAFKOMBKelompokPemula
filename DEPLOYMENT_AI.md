# 🚀 Deployment AI Assistant ke Production

## Overview

AI Assistant mendukung **2 mode**:
1. **Development (Local)**: Menggunakan Ollama + Qwen (gratis, offline)
2. **Production (Cloud)**: Menggunakan OpenAI API (berbayar, reliable)

Platform akan **auto-detect** mode berdasarkan environment variable.

---

## 🏠 Mode 1: Development (Ollama Local)

### Setup
```bash
# 1. Install Ollama
# Download dari: https://ollama.com/download

# 2. Pull model Qwen
ollama pull qwen2.5:3b

# 3. Jangan set OPENAI_API_KEY di .env
# AI akan otomatis pakai Ollama
```

### Pros & Cons
✅ **Gratis** (no API cost)  
✅ **Offline** (tidak butuh internet)  
✅ **Privacy** (data tidak keluar)  
❌ **Tidak cocok untuk hosting** (butuh server dengan GPU/RAM besar)  
❌ **Lambat** di server biasa  

---

## ☁️ Mode 2: Production (OpenAI API)

### Setup

#### Step 1: Daftar OpenAI API Key

1. **Buka**: https://platform.openai.com/signup
2. **Sign up** dengan email/Google account
3. **Verifikasi** email
4. **Buka**: https://platform.openai.com/api-keys
5. **Klik**: "Create new secret key"
6. **Copy key**: `sk-...` (simpan di tempat aman!)

#### Step 2: Top Up Kredit

1. **Buka**: https://platform.openai.com/account/billing
2. **Klik**: "Add payment method"
3. **Masukkan** kartu kredit
4. **Top up**: Minimal $5 (cukup untuk ~1500 chat messages)

#### Step 3: Set Environment Variable

**Di Render/Railway/Vercel:**
```bash
OPENAI_API_KEY=sk-your-actual-api-key-here
```

**Di local .env (untuk testing):**
```bash
# File: .env
OPENAI_API_KEY=sk-your-actual-api-key-here
```

**JANGAN commit .env ke Git!** (sudah ada di `.gitignore`)

#### Step 4: Deploy

Platform akan auto-detect OpenAI key dan pakai OpenAI API.

### Biaya Estimasi

**Model**: GPT-3.5-turbo  
**Harga**: $0.0015 per 1000 tokens  
**Estimasi**:
- 1 chat message ≈ 200-300 tokens
- 1000 messages ≈ $0.30 - $0.45
- $5 kredit ≈ 10,000 - 15,000 messages

**Untuk website dengan 100 user/hari:**
- 100 user × 5 messages = 500 messages/hari
- 500 × 30 hari = 15,000 messages/bulan
- Biaya: ~$5-7/bulan

---

## 🔀 Auto Mode Selection

Kode sudah diatur untuk auto-detect:

```python
# ai_assistant.py
if os.getenv("OPENAI_API_KEY"):
    # Production: Pakai OpenAI
    self.provider = "openai"
    self.model = "gpt-3.5-turbo"
else:
    # Development: Pakai Ollama
    self.provider = "ollama"
    self.model = "qwen2.5:3b"
```

**Tidak perlu ubah code!** Tinggal set environment variable.

---

## 📋 Deployment Platforms

### 1. Render.com (Recommended)

**Free tier**: Web service gratis (spin down setelah inaktif)  
**Paid tier**: $7/bulan (always-on)

#### Deploy ke Render:

1. **Push ke GitHub**:
   ```bash
   git add .
   git commit -m "Add AI Assistant"
   git push origin main
   ```

2. **Buka**: https://dashboard.render.com
3. **Klik**: "New" → "Web Service"
4. **Connect**: Repository GitHub Anda
5. **Settings**:
   - **Name**: `edugraph-jatim`
   - **Environment**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app`
   - **Instance Type**: `Free` atau `Starter ($7/month)`

6. **Environment Variables** (tab Environment):
   ```
   OPENAI_API_KEY=sk-your-key-here
   FLASK_SECRET_KEY=random-secret-string
   ```

7. **Deploy**: Klik "Create Web Service"

**URL**: `https://edugraph-jatim.onrender.com`

---

### 2. Railway.app

**Free tier**: $5 kredit/bulan  
**Paid tier**: Pay-as-you-go

#### Deploy ke Railway:

1. **Push ke GitHub**
2. **Buka**: https://railway.app
3. **Login** dengan GitHub
4. **New Project** → Deploy from GitHub
5. **Select repo**: edugraph-jatim
6. **Environment Variables**:
   ```
   OPENAI_API_KEY=sk-your-key-here
   FLASK_SECRET_KEY=random-secret-string
   ```
7. **Deploy**: Auto-deploy on push

---

### 3. Vercel (Serverless)

**Free tier**: Unlimited deployments  
**Limitation**: Cold start (3-5 detik pertama kali)

#### Deploy ke Vercel:

1. **Install Vercel CLI**:
   ```bash
   npm install -g vercel
   ```

2. **Deploy**:
   ```bash
   vercel
   ```

3. **Set Environment Variables**:
   ```bash
   vercel env add OPENAI_API_KEY
   # Paste your API key
   
   vercel env add FLASK_SECRET_KEY
   # Type random string
   ```

4. **Deploy production**:
   ```bash
   vercel --prod
   ```

---

## 🧪 Testing Production AI

### Test dengan curl:

```bash
# Check health
curl https://your-app.onrender.com/health

# Output expected:
{
  "ai_assistant_available": true,
  "ai_provider": "openai",
  "ai_model": "gpt-3.5-turbo"
}

# Test chat
curl -X POST https://your-app.onrender.com/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Halo", "history": []}'
```

---

## 🔒 Security Best Practices

### 1. Jangan Commit API Key!

**Check `.gitignore` sudah include:**
```
.env
.env.local
.env.production
```

### 2. Rotate API Key Secara Berkala

Ganti API key setiap 3-6 bulan di:
https://platform.openai.com/api-keys

### 3. Set Rate Limiting

Tambah rate limit di OpenAI dashboard:
- **Max requests**: 100/minute
- **Max tokens**: 10,000/minute

### 4. Monitor Usage

Check usage di:
https://platform.openai.com/account/usage

Set **email alert** jika usage > $10/hari.

---

## 🐛 Troubleshooting

### Error: "OpenAI API error: Insufficient credits"

**Solusi**: Top up di https://platform.openai.com/account/billing

---

### Error: "OpenAI API error: Invalid API key"

**Solusi**:
1. Check API key masih valid: https://platform.openai.com/api-keys
2. Pastikan tidak ada spasi di awal/akhir key
3. Generate key baru jika perlu

---

### AI tidak respon di production

**Check health endpoint:**
```bash
curl https://your-app.onrender.com/health
```

**Jika `ai_assistant_available: false`:**
1. Check environment variable `OPENAI_API_KEY` sudah di-set
2. Restart app/dyno
3. Check logs: `render logs` atau di dashboard

---

### Response sangat lambat

**Penyebab**:
- Cold start (Render free tier)
- OpenAI API under load

**Solusi**:
1. Upgrade ke paid tier (Render Starter $7/month)
2. Pakai GPT-3.5-turbo (lebih cepat dari GPT-4)
3. Reduce `max_tokens` di code (default 500)

---

## 💰 Cost Calculator

| Users/Day | Messages/User | Total Messages/Month | Cost/Month |
|-----------|---------------|----------------------|------------|
| 10 | 5 | 1,500 | $0.50 |
| 50 | 5 | 7,500 | $2.50 |
| 100 | 5 | 15,000 | $5.00 |
| 500 | 5 | 75,000 | $25.00 |
| 1000 | 5 | 150,000 | $50.00 |

**Model**: GPT-3.5-turbo  
**Assumption**: ~300 tokens per message

---

## 🎯 Recommendation

**Untuk website skala kecil-menengah (< 1000 users/hari):**
- ✅ Pakai **OpenAI API** (GPT-3.5-turbo)
- ✅ Deploy di **Render.com** ($7/month)
- ✅ Top up **$10** OpenAI credit (cukup 1-2 bulan)

**Total cost**: ~$10-15/month (sangat affordable!)

**Alternatif gratis** (trade-off: performance):
- Deploy di Render Free tier (spin down after inactivity)
- Top up $5 OpenAI (cukup 1 bulan untuk testing)

---

## 📚 Resources

- OpenAI Pricing: https://openai.com/pricing
- Render Docs: https://render.com/docs
- Railway Docs: https://docs.railway.app
- Vercel Docs: https://vercel.com/docs

---

**🚀 Selamat deploy! AI Assistant siap untuk production!**
