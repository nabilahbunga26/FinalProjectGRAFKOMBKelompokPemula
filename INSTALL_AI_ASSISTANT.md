# 🤖 Setup AI Assistant - Panduan Lengkap

## ⚡ Quick Start (5 Langkah)

### 1️⃣ Install Ollama (2 menit)

**Download & Install:**
1. Buka: https://ollama.com/download/windows
2. Klik **Download for Windows**
3. Jalankan file `OllamaSetup.exe` yang terdownload
4. Ikuti wizard instalasi (Next → Next → Install)
5. Setelah selesai, Ollama akan auto-start di background

**Verifikasi Ollama Running:**
```powershell
# Buka PowerShell dan jalankan:
curl http://localhost:11434

# Jika berhasil, akan muncul: "Ollama is running"
```

---

### 2️⃣ Download Model Qwen (5-10 menit)

**Pilihan Model (pilih salah satu):**

**🟢 RECOMMENDED - Untuk Laptop/PC Biasa:**
```powershell
ollama pull qwen2.5:3b
```
- **Size**: 2.0 GB
- **RAM**: Minimal 8GB
- **Kecepatan**: ⚡⚡⚡⚡ Sangat Cepat
- **Cocok untuk**: Laptop biasa, chat assistant

**🟡 Untuk PC Lebih Kuat:**
```powershell
ollama pull qwen2.5:7b
```
- **Size**: 4.7 GB
- **RAM**: Minimal 16GB
- **Kecepatan**: ⚡⚡⚡ Cepat
- **Cocok untuk**: PC gaming, workstation

**🔴 Untuk PC Sangat Kuat:**
```powershell
ollama pull qwen2.5:14b
```
- **Size**: 9.0 GB
- **RAM**: Minimal 32GB
- **Kecepatan**: ⚡⚡ Sedang
- **Cocok untuk**: Workstation powerful

**Cara Pull:**
1. Buka PowerShell
2. Copy-paste command di atas (pilih salah satu)
3. Tekan Enter
4. Tunggu download selesai (progress bar akan muncul)

---

### 3️⃣ Test Model (30 detik)

```powershell
# Test langsung di terminal
ollama run qwen2.5:3b "Halo, siapa kamu?"

# Harus muncul response dari AI
```

**Output Expected:**
```
Halo! Saya adalah Qwen, asisten AI yang dikembangkan oleh Alibaba Cloud...
```

---

### 4️⃣ Start Flask App (Sudah Jalan)

Flask app Anda sudah berjalan di terminal. Jika belum:
```powershell
cd "C:\Users\LENOVO\Downloads\COPILOT - FP RSBP"
.venv\Scripts\python.exe app.py
```

---

### 5️⃣ Test AI Assistant di Browser

1. **Buka browser**: http://127.0.0.1:5000
2. **Lihat kanan bawah**: Ada icon robot biru 🤖
3. **Klik icon robot**: Chat panel akan muncul
4. **Ketik pertanyaan**: Misalnya "Bagaimana cara menggunakan dashboard?"
5. **Tekan Enter atau klik Send**

---

## 🔍 Troubleshooting

### ❌ Error: "Ollama is not running"

**Solusi 1 - Start Ollama Service:**
```powershell
ollama serve
```
Biarkan terminal ini tetap terbuka!

**Solusi 2 - Restart Ollama:**
1. Buka Task Manager (Ctrl+Shift+Esc)
2. Cari process `ollama`
3. Klik kanan → End Task
4. Jalankan: `ollama serve` di PowerShell

**Solusi 3 - Check di System Tray:**
1. Lihat icon di system tray (kanan bawah Windows)
2. Cari icon Ollama
3. Klik kanan → Quit
4. Cari "Ollama" di Start Menu → Run as Administrator

---

### ❌ Error: "Model not found"

**Check model yang terinstall:**
```powershell
ollama list
```

**Jika kosong, pull model lagi:**
```powershell
ollama pull qwen2.5:3b
```

---

### ❌ AI Assistant Icon Tidak Muncul

**Check 1 - Verifikasi File JS:**
```powershell
Test-Path "static\js\ai-assistant.js"
# Harus return: True
```

**Check 2 - Hard Refresh Browser:**
- Windows: `Ctrl + Shift + R` atau `Ctrl + F5`
- Ini akan reload semua file CSS/JS

**Check 3 - Open Browser Console:**
1. Tekan `F12` di browser
2. Lihat tab **Console**
3. Cek ada error JavaScript atau tidak
4. Screenshot dan kirim ke saya jika ada error

---

### ❌ AI Assistant Connect Tapi Tidak Respon

**Check Health Endpoint:**
```powershell
curl http://127.0.0.1:5000/health
```

**Cari di output:**
```json
{
  "ai_assistant_available": true  // <-- Harus true
}
```

**Jika false:**
1. Restart Ollama: `ollama serve`
2. Restart Flask app
3. Wait 10 detik
4. Refresh browser

---

### ❌ Error: "Out of Memory"

**Solusi:**
1. Close aplikasi lain (Chrome tabs, games, dll)
2. Gunakan model lebih kecil:
   ```powershell
   ollama pull qwen2.5:1.5b
   ```
3. Edit `ai_assistant.py` line 20:
   ```python
   self.model = "qwen2.5:1.5b"
   ```
4. Restart Flask app

---

### ❌ Response Sangat Lambat

**Penyebab:**
- Model terlalu besar untuk spek komputer
- RAM/CPU usage tinggi
- Model pertama kali load (normal 10-20 detik)

**Solusi:**
1. Gunakan model lebih kecil (`qwen2.5:3b`)
2. Close aplikasi background
3. Wait setelah kirim message pertama (warmup)
4. Message berikutnya akan lebih cepat

---

## 🎯 Test Commands Lengkap

### Test 1: Ollama Running
```powershell
curl http://localhost:11434
# Expected: "Ollama is running"
```

### Test 2: List Models
```powershell
ollama list
# Expected: Lihat model qwen2.5
```

### Test 3: Test Model Langsung
```powershell
ollama run qwen2.5:3b "Apa itu EduGraph?"
# Expected: Response dari AI
```

### Test 4: Test API
```powershell
curl http://localhost:11434/api/generate -Method POST -Body (@{
    model = "qwen2.5:3b"
    prompt = "Halo"
    stream = $false
} | ConvertTo-Json) -ContentType "application/json"
# Expected: JSON response dengan field "response"
```

### Test 5: Flask Health
```powershell
curl http://127.0.0.1:5000/health
# Expected: ai_assistant_available = true
```

### Test 6: Chat API
```powershell
curl http://127.0.0.1:5000/api/chat -Method POST -Body (@{
    message = "Halo"
    history = @()
} | ConvertTo-Json) -ContentType "application/json"
# Expected: JSON response dengan field "response"
```

---

## 📸 Screenshots untuk Debug

Jika masih error, kirim screenshot dari:

1. **Ollama List:**
   ```powershell
   ollama list
   ```

2. **Flask Health:**
   ```powershell
   curl http://127.0.0.1:5000/health
   ```

3. **Browser Console:**
   - Tekan F12
   - Tab Console
   - Screenshot semua error merah

4. **AI Assistant Panel:**
   - Buka chat panel
   - Screenshot status di header

---

## ✅ Checklist Final

Sebelum bilang "tidak berfungsi", pastikan:

- [ ] Ollama terinstall (check: `ollama list`)
- [ ] Model Qwen sudah di-pull (check: `ollama list`)
- [ ] Ollama service running (check: `curl http://localhost:11434`)
- [ ] Flask app running (check: http://127.0.0.1:5000)
- [ ] Browser sudah di-refresh (Ctrl+Shift+R)
- [ ] Icon robot muncul di kanan bawah website
- [ ] Health endpoint return `ai_assistant_available: true`

---

## 🆘 Masih Belum Berfungsi?

**Kirim info berikut:**

```powershell
# 1. Ollama status
ollama list

# 2. Test model
ollama run qwen2.5:3b "Test"

# 3. Flask health
curl http://127.0.0.1:5000/health

# 4. Check port conflict
netstat -ano | findstr :11434

# 5. Ollama logs (last 20 lines)
Get-Content "$env:LOCALAPPDATA\Ollama\logs\server.log" -Tail 20
```

Copy semua output di atas dan kirim ke saya!

---

## 🎉 Jika Berhasil

Selamat! AI Assistant sudah siap. Coba tanya:

- "Bagaimana cara menggunakan dashboard?"
- "Jelaskan metode klasifikasi wilayah"
- "Bagaimana cara export data peta?"
- "Apa saja fitur di platform ini?"
- "Berapa jumlah sekolah di Surabaya?"

**Have fun! 🚀**
