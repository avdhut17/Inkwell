# download-fonts.ps1 - Download Google Fonts (variable TTF) for InkWell
# No conversion step needed: browsers consume variable TTF directly.
# Requires: internet access

$fontsDir = "frontend/static/fonts"
New-Item -ItemType Directory -Force -Path $fontsDir | Out-Null

Write-Host "📥 Downloading Newsreader (Variable)..." -ForegroundColor Cyan
Invoke-WebRequest -Uri "https://github.com/google/fonts/raw/main/ofl/newsreader/Newsreader%5Bopsz,wght%5D.ttf" -OutFile "$fontsDir/Newsreader-VariableFont_opsz,wght.ttf"

Write-Host "📥 Downloading Karla (Variable)..." -ForegroundColor Cyan
Invoke-WebRequest -Uri "https://github.com/google/fonts/raw/main/ofl/karla/Karla%5Bwght%5D.ttf" -OutFile "$fontsDir/Karla-VariableFont_wght.ttf"

Write-Host "✅ Fonts ready in $fontsDir/" -ForegroundColor Green
Get-ChildItem $fontsDir | Select-Object Name, Length
