# DocFlow build script — produces dist/DocFlow/ folder bundle
# Run: .\build.ps1

Set-Location $PSScriptRoot

# ── Tesseract portable ────────────────────────────────────────────────────────
$tesseractDir = Join-Path $PSScriptRoot "vendor\tesseract"
$tesseractExe = Join-Path $tesseractDir "tesseract.exe"

if (-not (Test-Path $tesseractExe)) {
    Write-Host "Downloading Tesseract portable (~45 MB)..." -ForegroundColor Cyan
    New-Item -ItemType Directory -Force -Path $tesseractDir | Out-Null
    $installer = Join-Path $PSScriptRoot "vendor\tesseract-setup.exe"
    # UB-Mannheim Tesseract 5.x Windows 64-bit installer
    $url = "https://github.com/UB-Mannheim/tesseract/releases/download/v5.3.3.20231005/tesseract-ocr-w64-setup-5.3.3.20231005.exe"
    Invoke-WebRequest -Uri $url -OutFile $installer -UseBasicParsing
    # Silent install to vendor\tesseract — /D must be absolute path
    Start-Process -FilePath $installer -ArgumentList "/S", "/D=$tesseractDir" -Wait
    Remove-Item $installer
    Write-Host "Tesseract installed to $tesseractDir" -ForegroundColor Green
} else {
    Write-Host "Tesseract already present at $tesseractExe" -ForegroundColor Gray
}

# ── Python deps ───────────────────────────────────────────────────────────────
Write-Host "Installing Python dependencies..." -ForegroundColor Cyan
pip install -r requirements.txt --quiet

# ── PyInstaller ───────────────────────────────────────────────────────────────
Write-Host "Building with PyInstaller..." -ForegroundColor Cyan
pyinstaller `
    --onedir `
    --windowed `
    --name DocFlow `
    --clean `
    --noconfirm `
    "--add-data=vendor\tesseract;tesseract" `
    main.py

Write-Host ""
Write-Host "Build complete: dist\DocFlow\DocFlow.exe" -ForegroundColor Green
Write-Host "Zip dist\DocFlow\ to distribute." -ForegroundColor Green
