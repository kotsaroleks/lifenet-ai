# Pre-Arrival Triage & Handoff Agent -- PoC verification script
# Run from the repo root: pwsh ./scripts/demo.ps1 [-Scenario STEMI|Stroke|Neither]

param(
    [ValidateSet("STEMI", "Stroke", "Neither")]
    [string]$Scenario = "STEMI",
    [string]$BackendUrl = "http://localhost:8010",
    [string]$FrontendUrl = "http://localhost:3000"
)

$ErrorActionPreference = "Stop"

Write-Host "==> Bringing the stack up (docker compose up --build -d)" -ForegroundColor Cyan
docker compose up --build -d

Write-Host "==> Waiting for backend health check" -ForegroundColor Cyan
$healthy = $false
for ($i = 0; $i -lt 30; $i++) {
    try {
        $health = Invoke-RestMethod -Uri "$BackendUrl/v1/health" -TimeoutSec 3
        if ($health.status -eq "ok") { $healthy = $true; break }
    } catch {}
    Start-Sleep -Seconds 2
}
if (-not $healthy) { throw "Backend never became healthy at $BackendUrl/v1/health" }
Write-Host "    backend healthy" -ForegroundColor Green

Write-Host "==> Starting a $Scenario run" -ForegroundColor Cyan
$run = Invoke-RestMethod -Uri "$BackendUrl/v1/runs/start" -Method Post `
    -ContentType "application/json" -Body (@{ scenario = $Scenario } | ConvertTo-Json)
$runId = $run.run_id
$t0 = Get-Date
Write-Host "    run_id=$runId unit=$($run.unit_id) eta_minutes=$($run.eta_minutes)"

Write-Host "==> Polling run status" -ForegroundColor Cyan
$status = Invoke-RestMethod -Uri "$BackendUrl/v1/runs/$runId"
$status | ConvertTo-Json -Depth 5 | Write-Host

Write-Host "==> Waiting for the triage engine to draft an alert (polling /v1/alerts/$runId)" -ForegroundColor Cyan
$alert = $null
for ($i = 0; $i -lt 40; $i++) {
    try {
        $alert = Invoke-RestMethod -Uri "$BackendUrl/v1/alerts/$runId" -TimeoutSec 3
        break
    } catch {
        Start-Sleep -Milliseconds 500
    }
}
if (-not $alert) { throw "No alert was drafted within the expected window" }

$latencyS = ((Get-Date) - $t0).TotalSeconds
Write-Host "    alert drafted (~$([math]::Round($latencyS, 1))s wall clock since run start):" -ForegroundColor Green
$alert | ConvertTo-Json -Depth 5 | Write-Host

Write-Host "==> Accepting the alert" -ForegroundColor Cyan
$reviewed = Invoke-RestMethod -Uri "$BackendUrl/v1/alerts/$($alert.alert_id)/review" -Method Post `
    -ContentType "application/json" -Body (@{ action = "accept"; notes = "verified by demo.ps1" } | ConvertTo-Json)
Write-Host "    reviewer_status=$($reviewed.reviewer_status)" -ForegroundColor Green

Write-Host ""
Write-Host "==> Manual verification steps:" -ForegroundColor Yellow
Write-Host "    1. Open $FrontendUrl/agent-01/ambulance (or http://localhost:5173/agent-01/ambulance in dev mode), pick a scenario, watch the live ECG trace + vitals."
Write-Host "    2. Open $FrontendUrl/agent-01/dashboard (or :5173/agent-01/dashboard) in another tab and watch alerts arrive with the <5s LatencyBadge."
Write-Host "    3. To probe the raw WebSocket streams (host has no python/node): "
Write-Host "         docker compose exec backend python tests/manual_ws_probe.py <run_id>"
Write-Host ""
Write-Host "Done." -ForegroundColor Cyan
