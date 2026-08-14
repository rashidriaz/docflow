# DocFlow build script — produces dist/DocFlow/ folder bundle
# Run: .\build.ps1

Set-Location $PSScriptRoot

Write-Host "Installing dependencies..." -ForegroundColor Cyan
pip install -r requirements.txt --quiet

Write-Host "Building with PyInstaller..." -ForegroundColor Cyan
pyinstaller `
    --onedir `
    --windowed `
    --name DocFlow `
    --clean `
    --noconfirm `
    main.py

Write-Host ""
Write-Host "Build complete: dist\DocFlow\DocFlow.exe" -ForegroundColor Green
Write-Host "Zip dist\DocFlow\ to distribute." -ForegroundColor Green
