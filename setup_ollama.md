# Setup Ollama & Qwen untuk EduGraph Assistant

## Step 1: Download & Install Ollama

### Windows:
1. Download Ollama: https://ollama.com/download/windows
2. Jalankan installer `OllamaSetup.exe`
3. Setelah install, Ollama akan berjalan otomatis di background

### Verifikasi Ollama berjalan:
```powershell
# Check apakah Ollama service running
curl http://localhost:11434
# Harus return: "Ollama is running"
```

## Step 2: Download Model Qwen

### Pilih salah satu model (sesuai spek komputer):

**Rekomendasi untuk laptop/PC biasa:**
```powershell
ollama pull qwen2.5:3b
```
- Size: ~2.0 GB
- RAM: Minimal 8GB
- Speed: Cepat
- Quality: Bagus untuk chat assistant

**Untuk PC lebih kuat:**
```powershell
ollama pull qwen2.5:7b
```
- Size: ~4.7 GB
- RAM: Minimal 16GB
- Speed: Sedang
- Quality: Sangat bagus

**Untuk PC powerful:**
```powershell
ollama pull qwen2.5:14b
```
- Size: ~9.0 GB
- RAM: Minimal 32GB
- Speed: Lambat
- Quality: Excellent

## Step 3: Test Qwen Model

```powershell
# Test langsung di terminal
ollama run qwen2.5:3b "Halo, siapa kamu?"

# Output expected:
# Halo! Saya adalah Qwen, asisten AI yang dikembangkan oleh Alibaba Cloud...
```

## Step 4: Check Model yang Tersedia

```powershell
ollama list
```

Output expected:
```
NAME                ID              SIZE      MODIFIED
qwen2.5:3b          abc123def456    2.0 GB    2 minutes ago
```

## Step 5: Test API Ollama

```powershell
# Test dengan curl
curl http://localhost:11434/api/generate -d '{
  "model": "qwen2.5:3b",
  "prompt": "Jelaskan apa itu EduGraph?",
  "stream": false
}'
```

## Troubleshooting

### Error: "Ollama is not running"
**Solusi:**
1. Buka Task Manager → Check apakah `ollama` process ada
2. Jika tidak ada, buka PowerShell dan run: `ollama serve`
3. Atau restart Ollama service:
   - Windows: Cari "Ollama" di Start Menu → Klik kanan → Run as Administrator

### Error: "Model not found"
**Solusi:**
```powershell
# Pull model lagi
ollama pull qwen2.5:3b

# Atau gunakan model lain yang sudah ada
ollama list  # lihat model yang tersedia
```

### Error: "Out of memory"
**Solusi:**
- Gunakan model lebih kecil: `qwen2.5:3b` atau `qwen2.5:1.5b`
- Close aplikasi lain yang makan RAM
- Restart komputer

### Ollama berjalan tapi AI Assistant tidak connect
**Solusi:**
1. Check health endpoint:
   ```powershell
   curl http://127.0.0.1:5000/health
   ```
   
2. Lihat `ai_assistant_available` → harus `true`

3. Jika masih `false`, check di PowerShell:
   ```powershell
   curl http://localhost:11434/api/tags
   ```
   Harus return list models yang ada

## Update Model Name di Code

Jika pakai model selain `qwen2.5:latest`, edit file `ai_assistant.py`:

```python
# Line 15
self.model = "qwen2.5:3b"  # Ganti sesuai model yang di-pull
```

## Commands Berguna

```powershell
# List semua model
ollama list

# Delete model (kalau mau ganti)
ollama rm qwen2.5:7b

# Stop Ollama service
taskkill /IM ollama.exe /F

# Start Ollama service
ollama serve

# Check logs
Get-Content "$env:LOCALAPPDATA\Ollama\logs\server.log" -Tail 50

# Update Ollama
# Download installer terbaru dari https://ollama.com/download
```

## Spek Rekomendasi

| Model | RAM | VRAM (GPU) | Disk Space | Speed |
|-------|-----|------------|------------|-------|
| qwen2.5:1.5b | 4GB | - | 1GB | Sangat Cepat |
| qwen2.5:3b | 8GB | - | 2GB | Cepat |
| qwen2.5:7b | 16GB | 6GB+ | 5GB | Sedang |
| qwen2.5:14b | 32GB | 12GB+ | 9GB | Lambat |

## Cara Pakai Setelah Setup

1. Pastikan Ollama running (check icon di system tray)
2. Buka website: http://127.0.0.1:5000
3. Klik icon robot di kanan bawah
4. Chat panel akan muncul
5. Ketik pertanyaan tentang EduGraph Jatim!

## Contoh Pertanyaan untuk Test

- "Bagaimana cara menggunakan dashboard?"
- "Jelaskan metode klasifikasi wilayah"
- "Bagaimana cara export data peta?"
- "Apa itu rule-based reasoning di platform ini?"
- "Berapa jumlah sekolah yang tercatat?"

Selamat menggunakan EduGraph Assistant! 🤖
