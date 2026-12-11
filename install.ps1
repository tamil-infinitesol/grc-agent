$ErrorActionPreference = "Stop"

$RepoUrl = "https://github.com/tamil-infinitesol/grc-agent/archive/refs/heads/main.zip"  # zip download: no Git needed

Write-Host "Installing GRC Agent (grc / grc-agent)..." -ForegroundColor Cyan

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Host "Installing uv package manager..." -ForegroundColor Yellow
    irm https://astral.sh/uv/install.ps1 | iex
    $env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
}

uv tool install --force --reinstall-package grc-agent --refresh-package grc-agent --python 3.12 $RepoUrl
if ($LASTEXITCODE -ne 0) {
    Write-Host "Install failed (see the error above). Check your internet connection, close any open grc windows, then run the install command again." -ForegroundColor Red
    return
}
try { uv tool update-shell *> $null } catch { }

$localBin = "$env:USERPROFILE\.local\bin"
if ($env:Path -notlike "*$localBin*") {
    $env:Path = "$localBin;$env:Path"
}

$grcHome = Join-Path $env:USERPROFILE ".grc-agent"
$envFile = Join-Path $grcHome ".env"
if (-not (Test-Path $envFile) -and -not $env:GEMINI_API_KEY) {
    $key = Read-Host "Paste your Gemini API key (Enter to skip)"
    if ($key) {
        New-Item -ItemType Directory -Force $grcHome | Out-Null
        Set-Content -Path $envFile -Value "GEMINI_API_KEY=$($key.Trim())" -Encoding ascii
        Write-Host "Saved key to $envFile" -ForegroundColor Green
    }
}

Write-Host ""
Write-Host "Installed successfully!" -ForegroundColor Green
Write-Host "Run from any folder (open a new terminal if 'grc' is not found yet):"
Write-Host "  grc            # opens the chat"
Write-Host "  grc version    # checks the install and key"
Write-Host "  grc init       # organization profile"
if (-not (Test-Path $envFile) -and -not $env:GEMINI_API_KEY) {
    Write-Host ""
    Write-Host "No API key yet. Add it later with:" -ForegroundColor Yellow
    Write-Host "  New-Item -ItemType Directory -Force `"$grcHome`" | Out-Null"
    Write-Host "  Set-Content `"$envFile`" `"GEMINI_API_KEY=your-key-here`" -Encoding ascii"
}
