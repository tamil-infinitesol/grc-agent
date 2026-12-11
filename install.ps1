$ErrorActionPreference = "Stop"

$RepoUrl = "git+https://github.com/tamil-infinitesol/grc-agent.git"

Write-Host "Installing GRC Agent (grc / grc-agent)..." -ForegroundColor Cyan

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Host "Installing uv package manager..." -ForegroundColor Yellow
    irm https://astral.sh/uv/install.ps1 | iex
    $env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
}

uv tool install --force $RepoUrl
uv tool update-shell 2>$null

$localBin = "$env:USERPROFILE\.local\bin"
if ($env:Path -notlike "*$localBin*") {
    $env:Path = "$localBin;$env:Path"
}

Write-Host ""
Write-Host "Installed successfully!" -ForegroundColor Green
Write-Host "Next steps:"
Write-Host "  1. Set your Gemini API key (once):"
Write-Host "     New-Item -ItemType Directory -Force `"$env:USERPROFILE\.grc-agent`" | Out-Null"
Write-Host "     Set-Content `"$env:USERPROFILE\.grc-agent\.env`" `"GEMINI_API_KEY=your-key-here`""
Write-Host "  2. Run from any folder (open a new terminal if 'grc' is not found yet):"
Write-Host "     grc version"
Write-Host "     grc init"
Write-Host "     grc"
