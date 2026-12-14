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

function Get-SavedKey {
    if (Test-Path $envFile) {
        $line = Get-Content $envFile | Where-Object { $_ -match '^\s*GEMINI_API_KEY\s*=' } | Select-Object -Last 1
        if ($line) { return ($line -replace '^\s*GEMINI_API_KEY\s*=\s*', '').Trim().Trim('"').Trim("'") }
    }
    return ""
}

function Save-Key([string]$key) {
    New-Item -ItemType Directory -Force $grcHome | Out-Null
    $lines = @()
    if (Test-Path $envFile) {
        $lines = @(Get-Content $envFile | Where-Object { $_ -notmatch '^\s*GEMINI_API_KEY\s*=' })
    }
    $lines += "GEMINI_API_KEY=$key"
    Set-Content -Path $envFile -Value $lines -Encoding ascii
}

$existing = Get-SavedKey
Write-Host ""
Write-Host "Gemini API key setup (get a key at https://aistudio.google.com/apikey)" -ForegroundColor Cyan
if ($existing) {
    Write-Host "A key is already saved ($($existing.Substring(0, [Math]::Min(4, $existing.Length)))...). Paste a new key to replace it, or press Enter to keep it."
}
try {
    $secure = Read-Host "Paste your Gemini API key (input is hidden, Enter to skip)" -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try { $key = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
} catch {
    $key = ""
}
$key = "$key".Trim().Trim('"').Trim("'")
if ($key) {
    Save-Key $key
    $env:GEMINI_API_KEY = $key   # so the check below and this window use the new key
    Write-Host "Saved key to $envFile" -ForegroundColor Green
} elseif ($existing) {
    Write-Host "Kept the saved key." -ForegroundColor Green
}

Write-Host ""
Write-Host "Installed successfully!" -ForegroundColor Green
$grcExe = Join-Path $localBin "grc.exe"
if (Test-Path $grcExe) { & $grcExe version }
Write-Host "Run from any folder (open a new terminal if 'grc' is not found yet):"
Write-Host "  grc            # opens the chat"
Write-Host "  grc version    # checks the install and key"
Write-Host "  grc setup      # change the API key"
Write-Host "  grc init       # organization profile"
if (-not (Get-SavedKey) -and -not $env:GEMINI_API_KEY) {
    Write-Host ""
    Write-Host "No API key yet. 'grc' will ask for it the first time you run it, or run: grc setup" -ForegroundColor Yellow
}
