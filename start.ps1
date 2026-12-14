<# InkWell Launcher #>
param([switch]$NoBrowser, [switch]$BackendOnly, [switch]$FrontendOnly)
$ErrorActionPreference = "Stop"
Write-Host "Starting InkWell..." -ForegroundColor Cyan
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location $projectRoot

function Test-Port($p) {
    try { $l = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, $p); $l.Start(); $l.Stop(); $false } catch { $true }
}

function Wait-Service($url, $name, $timeout=60) {
    Write-Host "Waiting for $name..." -NoNewline
    $sw = [Diagnostics.Stopwatch]::StartNew()
    while ($sw.Elapsed.TotalSeconds -lt $timeout) {
        try { $r = iwr $url -TimeoutSec 3 -EA SilentlyContinue; if ($r.StatusCode -eq 200) { Write-Host " OK" -Fore Green; return $true } } catch {}
        Write-Host "." -NoNewline -Fore Gray; sleep 2
    }
    Write-Host " FAIL" -Fore Red; return $false
}

# Ollama
if (-not (Test-Port 11434)) {
    Write-Host "Starting Ollama..." -Fore Yellow
    $ollama = Start-Process ollama -Args "serve" -WindowStyle Hidden -PassThru
    Wait-Service "http://127.0.0.1:11434" "Ollama" 20
} else { Write-Host "Ollama running on 11434" -Fore Green }

# Model - only pull if not exists
$models = ollama list 2>$null
if ($models -notmatch "gemma3:4b") {
    Write-Host "Pulling gemma3:4b..." -Fore Yellow
    ollama pull gemma3:4b
} else { Write-Host "Model gemma3:4b already present" -Fore Green }

# Backend - use venv python
if (-not $FrontendOnly) {
    if (-not (Test-Port 5000)) {
        Write-Host "Starting backend in NEW WINDOW..." -Fore Yellow
        $bdir = Join-Path $projectRoot "backend"
        $venvPy = "$bdir\.venv\Scripts\python.exe"
        $py = if (Test-Path $venvPy) { $venvPy } else { "python" }
        Write-Host "  Using: $py" -Fore Gray
        $backend = Start-Process $py -Args "-m uvicorn app.main:app --host 127.0.0.1 --port 5000 --reload" -WorkingDirectory $bdir -PassThru
        Write-Host "  Backend PID: $($backend.Id)" -Fore Gray
        Wait-Service "http://127.0.0.1:5000/api/health" "Backend" 45
    } else { Write-Host "Backend already on 5000" -Fore Green }
}

# Fonts
if (-not (Test-Path "$projectRoot\frontend\static\fonts\Newsreader-VariableFont_opsz,wght.ttf")) {
    Write-Host "Downloading fonts..." -Fore Yellow
    & "$projectRoot\download-fonts.ps1"
}

# Frontend
if (-not $BackendOnly) {
    if (-not (Test-Port 5173)) {
        Write-Host "Starting frontend in NEW WINDOW..." -Fore Yellow
        $fdir = Join-Path $projectRoot "frontend"
        if (-not (Test-Path "$fdir\node_modules")) { Write-Host "  Installing deps..." -Fore Gray; npm install --prefix $fdir }
        $frontend = Start-Process npm -Args "run dev" -WorkingDirectory $fdir -PassThru
        Write-Host "  Frontend PID: $($frontend.Id)" -Fore Gray
        Wait-Service "http://127.0.0.1:5173" "Frontend" 60
    } else { Write-Host "Frontend already on 5173" -Fore Green }
}

Write-Host "`nReady!" -Fore Cyan
Write-Host "Journal: http://127.0.0.1:5173/journal" -Fore Gray
Write-Host "API: http://127.0.0.1:5000/docs" -Fore Gray

if (-not $NoBrowser -and -not $BackendOnly) { Start-Process "http://127.0.0.1:5173/journal" }

if (-not $BackendOnly -and -not $FrontendOnly) {
    Write-Host "Ctrl+C to stop..." -Fore Gray
    try { while ($true) { sleep 1 } } catch {
        Write-Host "Stopping..." -Fore Yellow
        if ($backend) { kill $backend.Id -Force -EA SilentlyContinue }
        if ($frontend) { kill $frontend.Id -Force -EA SilentlyContinue }
        if ($ollama -and $ollama.Id -ne (ps ollama -EA SilentlyContinue).Id) { kill $ollama.Id -Force -EA SilentlyContinue }
        Write-Host "Bye!" -Fore Cyan
    }
}