# Script untuk install Ollama dan Qwen model untuk EduGraph Assistant
# Run as Administrator jika diperlukan

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  EduGraph AI Assistant Setup Script" -ForegroundColor Cyan
Write-Host "  Installing Ollama + Qwen 2.5 Model" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

# Step 1: Check if Ollama is already installed
Write-Host "[1/5] Checking if Ollama is installed..." -ForegroundColor Yellow

$ollamaPath = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
$ollamaInstalled = Test-Path $ollamaPath

if ($ollamaInstalled) {
    Write-Host "✓ Ollama sudah terinstall di: $ollamaPath" -ForegroundColor Green
} else {
    Write-Host "✗ Ollama belum terinstall" -ForegroundColor Red
    Write-Host ""
    Write-Host "Silakan install Ollama terlebih dahulu:" -ForegroundColor Yellow
    Write-Host "1. Download dari: https://ollama.com/download/windows" -ForegroundColor Cyan
    Write-Host "2. Jalankan installer OllamaSetup.exe" -ForegroundColor Cyan
    Write-Host "3. Setelah install, jalankan script ini lagi" -ForegroundColor Cyan
    Write-Host ""
    
    # Try to open download page
    $openBrowser = Read-Host "Buka halaman download sekarang? (y/n)"
    if ($openBrowser -eq "y") {
        Start-Process "https://ollama.com/download/windows"
    }
    
    exit
}

# Step 2: Check if Ollama is running
Write-Host ""
Write-Host "[2/5] Checking if Ollama service is running..." -ForegroundColor Yellow

try {
    $response = Invoke-WebRequest -Uri "http://localhost:11434" -TimeoutSec 3 -ErrorAction SilentlyContinue
    if ($response.StatusCode -eq 200) {
        Write-Host "✓ Ollama service is running" -ForegroundColor Green
    } else {
        throw "Not running"
    }
} catch {
    Write-Host "✗ Ollama service not running" -ForegroundColor Red
    Write-Host "Starting Ollama service..." -ForegroundColor Yellow
    
    # Try to start Ollama
    Start-Process -FilePath $ollamaPath -ArgumentList "serve" -WindowStyle Hidden
    Start-Sleep -Seconds 3
    
    # Check again
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:11434" -TimeoutSec 3
        Write-Host "✓ Ollama service started successfully" -ForegroundColor Green
    } catch {
        Write-Host "✗ Failed to start Ollama. Please start manually:" -ForegroundColor Red
        Write-Host "   Run: ollama serve" -ForegroundColor Cyan
        exit
    }
}

# Step 3: Check available models
Write-Host ""
Write-Host "[3/5] Checking installed models..." -ForegroundColor Yellow

$ollamaList = & $ollamaPath list 2>&1
Write-Host $ollamaList

$hasQwen = $ollamaList | Select-String -Pattern "qwen"

if ($hasQwen) {
    Write-Host "✓ Qwen model already installed" -ForegroundColor Green
    
    $skipPull = Read-Host "Skip model download? (y/n)"
    if ($skipPull -eq "y") {
        Write-Host "Skipping model download..." -ForegroundColor Yellow
        $modelInstalled = $true
    } else {
        $modelInstalled = $false
    }
} else {
    Write-Host "✗ Qwen model not found" -ForegroundColor Red
    $modelInstalled = $false
}

# Step 4: Download Qwen model
if (-not $modelInstalled) {
    Write-Host ""
    Write-Host "[4/5] Pilih model Qwen untuk diinstall:" -ForegroundColor Yellow
    Write-Host "1. qwen2.5:3b  (2GB, cepat, cocok untuk laptop biasa)" -ForegroundColor Cyan
    Write-Host "2. qwen2.5:7b  (5GB, sedang, butuh 16GB RAM)" -ForegroundColor Cyan
    Write-Host "3. qwen2.5:14b (9GB, lambat, butuh 32GB RAM)" -ForegroundColor Cyan
    Write-Host ""
    
    $choice = Read-Host "Pilihan (1/2/3) [default: 1]"
    
    switch ($choice) {
        "2" { $modelName = "qwen2.5:7b" }
        "3" { $modelName = "qwen2.5:14b" }
        default { $modelName = "qwen2.5:3b" }
    }
    
    Write-Host ""
    Write-Host "Downloading model: $modelName ..." -ForegroundColor Yellow
    Write-Host "Ini akan memakan waktu beberapa menit tergantung koneksi internet..." -ForegroundColor Cyan
    Write-Host ""
    
    & $ollamaPath pull $modelName
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ Model $modelName berhasil didownload" -ForegroundColor Green
    } else {
        Write-Host "✗ Gagal download model" -ForegroundColor Red
        exit
    }
} else {
    Write-Host ""
    Write-Host "[4/5] Skipping model download (already installed)" -ForegroundColor Yellow
}

# Step 5: Test the model
Write-Host ""
Write-Host "[5/5] Testing Qwen model..." -ForegroundColor Yellow
Write-Host "Sending test query: 'Halo, siapa kamu?'" -ForegroundColor Cyan
Write-Host ""

try {
    $testResponse = & $ollamaPath run qwen2.5:3b "Halo, siapa kamu? Jawab singkat dalam 1 kalimat."
    Write-Host "Response: $testResponse" -ForegroundColor Green
    Write-Host ""
    Write-Host "✓ Model berfungsi dengan baik!" -ForegroundColor Green
} catch {
    Write-Host "✗ Failed to test model" -ForegroundColor Red
}

# Final summary
Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  Setup Complete!" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Pastikan Ollama tetap berjalan (check system tray)" -ForegroundColor Cyan
Write-Host "2. Start Flask app: python app.py" -ForegroundColor Cyan
Write-Host "3. Buka browser: http://127.0.0.1:5000" -ForegroundColor Cyan
Write-Host "4. Klik icon robot di kanan bawah untuk chat!" -ForegroundColor Cyan
Write-Host ""
Write-Host "Troubleshooting:" -ForegroundColor Yellow
Write-Host "- Jika AI tidak connect, restart Ollama: ollama serve" -ForegroundColor Cyan
Write-Host "- Check health: curl http://127.0.0.1:5000/health" -ForegroundColor Cyan
Write-Host "- View logs: Get-Content `$env:LOCALAPPDATA\Ollama\logs\server.log -Tail 50" -ForegroundColor Cyan
Write-Host ""

Read-Host "Press Enter to exit"
