# launch.ps1 — Starts the LegalGuard API + Streamlit together
#
# Usage:
#     .\launch.ps1                 # start both API and dashboard
#     .\launch.ps1 -DashboardOnly  # dashboard only (old behaviour)
#     .\launch.ps1 -ApiOnly        # API only
#
# Press Ctrl+C to stop both.

param(
    [switch]$DashboardOnly,
    [switch]$ApiOnly
)

$ErrorActionPreference = "Stop"

# ── Activate venv ─────────────────────────────────────────
$venvActivate = Join-Path $PSScriptRoot ".venv\Scripts\Activate.ps1"
if (Test-Path $venvActivate) {
    Write-Host "→ Activating virtual environment..." -ForegroundColor Cyan
    & $venvActivate
} else {
    Write-Host "⚠️  No .venv found. Assuming python is on PATH." -ForegroundColor Yellow
}

# ── Banner ────────────────────────────────────────────────
Write-Host ""
Write-Host "═══════════════════════════════════════════════════════════" -ForegroundColor Magenta
Write-Host "  ⚖️  LegalGuard AI Launcher" -ForegroundColor Magenta
Write-Host "═══════════════════════════════════════════════════════════" -ForegroundColor Magenta
Write-Host ""

# ── Start API in background ───────────────────────────────
$apiJob = $null
if (-not $DashboardOnly) {
    Write-Host "→ Starting API on http://localhost:8000" -ForegroundColor Green
    Write-Host "  Swagger UI: http://localhost:8000/docs" -ForegroundColor Gray

    $apiJob = Start-Job -ScriptBlock {
        param($path)
        Set-Location $path
        & "$path\.venv\Scripts\python.exe" -m uvicorn api.server:app --host 0.0.0.0 --port 8000 2>&1
    } -ArgumentList $PSScriptRoot

    Write-Host "  API job ID: $($apiJob.Id)" -ForegroundColor Gray
    Start-Sleep -Seconds 3  # give it a moment to start
}

# ── Start Streamlit in foreground ─────────────────────────
if (-not $ApiOnly) {
    Write-Host ""
    Write-Host "→ Starting Dashboard on http://localhost:8501" -ForegroundColor Green
    Write-Host ""
    Write-Host "Press Ctrl+C to stop both services." -ForegroundColor Yellow
    Write-Host ""

    try {
        streamlit run app\dashboard.py
    } finally {
        # Clean up API job on exit
        if ($apiJob) {
            Write-Host "`n→ Stopping API..." -ForegroundColor Cyan
            Stop-Job -Job $apiJob -ErrorAction SilentlyContinue
            Remove-Job -Job $apiJob -ErrorAction SilentlyContinue
        }
    }
} else {
    # API-only mode — keep running until Ctrl+C
    Write-Host ""
    Write-Host "API running. Press Ctrl+C to stop." -ForegroundColor Yellow
    Write-Host ""
    try {
        while ($true) {
            Receive-Job -Job $apiJob
            Start-Sleep -Seconds 2
        }
    } finally {
        Stop-Job -Job $apiJob -ErrorAction SilentlyContinue
        Remove-Job -Job $apiJob -ErrorAction SilentlyContinue
    }
}

Write-Host "`n✅ Done." -ForegroundColor Green
