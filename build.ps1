# DocFlow build script — produces dist/DocFlow/ folder bundle
# Run: .\build.ps1

Set-Location $PSScriptRoot

# ── Tesseract portable ────────────────────────────────────────────────────────
$tesseractDir = Join-Path $PSScriptRoot "vendor\tesseract"
$tesseractExe = Join-Path $tesseractDir "tesseract.exe"

if (-not (Test-Path $tesseractExe)) {
    $systemInstall = "C:\Program Files\Tesseract-OCR"
    if (Test-Path "$systemInstall\tesseract.exe") {
        Write-Host "Copying Tesseract from system install..." -ForegroundColor Cyan
        New-Item -ItemType Directory -Force -Path $tesseractDir | Out-Null
        Copy-Item -Path "$systemInstall\*" -Destination $tesseractDir -Recurse -Force
        # Remove training tools to reduce bundle size
        @("text2image","lstmtraining","lstmeval","set_unicharset_properties","mftraining",
          "shapeclustering","classifier_tester","cntraining","unicharset_extractor",
          "combine_lang_model","ambiguous_words","combine_tessdata","dawg2wordlist",
          "merge_unicharsets","wordlist2dawg") | ForEach-Object {
            Remove-Item "$tesseractDir\$_.exe" -Force -ErrorAction SilentlyContinue
        }
    } else {
        Write-Host "Installing Tesseract via winget..." -ForegroundColor Cyan
        winget install UB-Mannheim.TesseractOCR --silent --accept-package-agreements --accept-source-agreements
        if (Test-Path "$systemInstall\tesseract.exe") {
            New-Item -ItemType Directory -Force -Path $tesseractDir | Out-Null
            Copy-Item -Path "$systemInstall\*" -Destination $tesseractDir -Recurse -Force
        } else {
            Write-Error "Tesseract install failed. Install manually to $systemInstall and re-run."
            exit 1
        }
    }
    $sizeMB = [math]::Round((Get-ChildItem $tesseractDir -Recurse -File | Measure-Object Length -Sum).Sum / 1MB, 0)
    Write-Host "Tesseract ready ($sizeMB MB)" -ForegroundColor Green
} else {
    Write-Host "Tesseract already present." -ForegroundColor Gray
}

# ── Arabic language pack ────────────────────────────────────────────────────────
$araData = Join-Path $tesseractDir "tessdata\ara.traineddata"
if (-not (Test-Path $araData)) {
    Write-Host "Downloading Arabic tessdata..." -ForegroundColor Cyan
    Invoke-WebRequest -Uri "https://github.com/tesseract-ocr/tessdata_fast/raw/main/ara.traineddata" -OutFile $araData
}

# ── Python deps ───────────────────────────────────────────────────────────────
Write-Host "Installing Python dependencies..." -ForegroundColor Cyan
pip install -r requirements.txt --quiet

# ── PyInstaller ───────────────────────────────────────────────────────────────
Write-Host "Building with PyInstaller..." -ForegroundColor Cyan
python -m PyInstaller DocFlow.spec --noconfirm --clean
if ($LASTEXITCODE -ne 0) { Write-Error "PyInstaller failed (exit $LASTEXITCODE)"; exit 1 }

Write-Host ""
Write-Host "Build complete: dist\DocFlow\DocFlow.exe" -ForegroundColor Green
Write-Host "Zip dist\DocFlow\ to distribute." -ForegroundColor Green
