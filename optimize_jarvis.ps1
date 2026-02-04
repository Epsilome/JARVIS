# Optimization Script for JARVIS VRAM Liberation
Write-Host "Initiating JARVIS VRAM Optimization Protocol..." -ForegroundColor Cyan

# 1. Install Python Dependencies
Write-Host "Installing Optimization Libraries (bitsandbytes, accelerate, cudnn)..." -ForegroundColor Yellow
pip install --upgrade bitsandbytes accelerate nvidia-cudnn-cu12 nvidia-cublas-cu12

# 2. Locate and Configure cuDNN DLLs for Faster-Whisper
Write-Host "Configuring cuDNN for CTranslate2 (Faster-Whisper)..." -ForegroundColor Yellow

# Find where nvidia-cudnn-cu12 was installed
$pythonPath = (Get-Command python).Source
# Go up two levels from python.exe to get root, then Lib\site-packages
$installRoot = Split-Path (Split-Path $pythonPath)
$sitePackages = Join-Path $installRoot "Lib\site-packages"
$cudnnBin = Join-Path $sitePackages "nvidia\cudnn\bin"
$cublasBin = Join-Path $sitePackages "nvidia\cublas\bin"

if (Test-Path $cudnnBin) {
    Write-Host "Found cuDNN binaries at: $cudnnBin" -ForegroundColor Green
    
    # Check if already in PATH
    $currentPath = [Environment]::GetEnvironmentVariable("Path", "User")
    if ($currentPath -notlike "*$cudnnBin*") {
        Write-Host "Adding cuDNN and cuBLAS to User PATH..." -ForegroundColor Cyan
        $newPath = "$currentPath;$cudnnBin;$cublasBin"
        [Environment]::SetEnvironmentVariable("Path", $newPath, "User")
        $env:Path += ";$cudnnBin;$cublasBin"
        Write-Host "Path Updated. Please restart your terminal/IDE for changes to take effect." -ForegroundColor Green
    }
    else {
        Write-Host "cuDNN already in PATH." -ForegroundColor Gray
    }
}
else {
    Write-Host "Could not locate nvidia-cudnn-cu12 binaries. Please verify python installation." -ForegroundColor Red
    Write-Host "Expected location: $cudnnBin" -ForegroundColor Gray
}

# 3. Verify BitsAndBytes
Write-Host "Verifying BitsAndBytes Installation..." -ForegroundColor Yellow
try {
    python -c "import bitsandbytes; print(f'BitsAndBytes version: {bitsandbytes.__version__}')"
    Write-Host "BitsAndBytes Loaded Successfully." -ForegroundColor Green
}
catch {
    Write-Host "BitsAndBytes import failed. Windows support is experimental but should work." -ForegroundColor Red
}

Write-Host "Optimization Dependencies Installed. Please Restart JARVIS." -ForegroundColor Cyan
pause
