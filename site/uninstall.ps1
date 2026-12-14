$ErrorActionPreference = "Stop"

# Uninstalls GRC Agent. Your API key and organization profile in ~/.grc-agent are kept
# unless you answer "y" (or set GRC_PURGE=1 to delete them without asking).

$grcHome = Join-Path $env:USERPROFILE ".grc-agent"
$localBin = Join-Path $env:USERPROFILE ".local\bin"

Write-Host "Uninstalling GRC Agent (grc / grc-agent)..." -ForegroundColor Cyan

$running = Get-Process -Name grc, grc-agent -ErrorAction SilentlyContinue
if ($running) {
    Write-Host "GRC Agent is still running. Close every grc window, then run the uninstall command again." -ForegroundColor Red
    return
}

$removed = $false
if (Get-Command uv -ErrorAction SilentlyContinue) {
    # uv writes progress to stderr; Windows PowerShell 5.1 would treat that as a fatal error under "Stop".
    $ErrorActionPreference = "Continue"
    $tools = (uv tool list 2>&1 | Out-String)
    if ($tools -match '(?m)^grc-agent\b') {
        uv tool uninstall grc-agent 2>&1 | ForEach-Object { Write-Host "$_" }
        $failed = $LASTEXITCODE -ne 0
        $ErrorActionPreference = "Stop"
        if ($failed) {
            Write-Host "Uninstall failed (see the error above). Close any open grc windows and try again." -ForegroundColor Red
            return
        }
        $removed = $true
    }
    $ErrorActionPreference = "Stop"
}
# Leftover launchers (for example if uv was removed first).
foreach ($exe in "grc.exe", "grc-agent.exe") {
    $path = Join-Path $localBin $exe
    if (Test-Path $path) { Remove-Item -Force $path; $removed = $true }
}
if ($removed) {
    Write-Host "Removed the grc and grc-agent commands." -ForegroundColor Green
} else {
    Write-Host "GRC Agent was not installed (nothing to remove)." -ForegroundColor Yellow
}

if (Test-Path $grcHome) {
    $purge = $env:GRC_PURGE -in @("1", "true", "yes")
    if (-not $purge) {
        Write-Host ""
        Write-Host "Your saved API key and organization profile are in $grcHome"
        try { $answer = Read-Host "Delete them too? [y/N]" } catch { $answer = "" }
        $purge = "$answer".Trim().ToLower() -in @("y", "yes")
    }
    if ($purge) {
        Remove-Item -Recurse -Force $grcHome
        Write-Host "Deleted $grcHome" -ForegroundColor Green
    } else {
        Write-Host "Kept $grcHome (reinstalling will reuse it)."
    }
}

Write-Host ""
Write-Host "GRC Agent is uninstalled." -ForegroundColor Green
Write-Host "Reports you created (output folders in your projects) were not touched."
