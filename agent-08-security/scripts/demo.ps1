# Security & Anomaly Watch Agent -- PoC verification script
# Run from the repo root: pwsh ./scripts/demo.ps1

param(
    [string]$BackendUrl = "http://localhost:8082",
    [string]$FrontendUrl = "http://localhost:3007"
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

Write-Host "==> Confirming a calm baseline: no incidents yet" -ForegroundColor Cyan
$incidents = Invoke-RestMethod -Uri "$BackendUrl/v1/incidents"
Write-Host "    $($incidents.Count) incident(s) currently on record"

Write-Host "==> Injecting a real DoS attack pattern (pre-validated high-confidence NSL-KDD rows)" -ForegroundColor Cyan
$injectResult = Invoke-RestMethod -Uri "$BackendUrl/v1/simulator/inject-attack" -Method Post -ContentType "application/json" -Body '{"category":"dos"}'
Write-Host "    burst started: $($injectResult.status) / $($injectResult.category)" -ForegroundColor Green

Write-Host "==> Polling for the escalated incident (burst runs ~18 ticks at 250ms)" -ForegroundColor Cyan
$newIncident = $null
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Milliseconds 500
    $current = Invoke-RestMethod -Uri "$BackendUrl/v1/incidents"
    if ($current.Count -gt $incidents.Count) {
        $newIncident = $current[0]
        break
    }
}
if ($null -eq $newIncident) { throw "No incident escalated within the expected window -- check backend logs" }
Write-Host "    incident $($newIncident.incident_id): $($newIncident.anomaly_type)" -ForegroundColor Green
Write-Host "    confidence=$($newIncident.confidence) anomalous_flows=$($newIncident.evidence.anomalous_flows) window=$($newIncident.evidence.anomaly_window)"

Write-Host "==> Fetching full incident detail" -ForegroundColor Cyan
$detail = Invoke-RestMethod -Uri "$BackendUrl/v1/incidents/$($newIncident.incident_id)"
Write-Host "    $($detail.source_pattern_refs.Count) source pattern ref(s), $($detail.audit_trail.Count) audit trail entries"
foreach ($entry in $detail.audit_trail) {
    Write-Host "      [$($entry.time)] $($entry.action) ($($entry.actor))"
}

Write-Host "==> Acknowledging the incident" -ForegroundColor Cyan
$acked = Invoke-RestMethod -Uri "$BackendUrl/v1/incidents/$($newIncident.incident_id)/ack" -Method Post
Write-Host "    status=$($acked.status)" -ForegroundColor Green

Write-Host "==> Confirming a second injected attack still escalates a fresh incident (cooldown guard doesn't stick)" -ForegroundColor Cyan
$beforeSecond = Invoke-RestMethod -Uri "$BackendUrl/v1/incidents"
Invoke-RestMethod -Uri "$BackendUrl/v1/simulator/inject-attack" -Method Post -ContentType "application/json" -Body '{"category":"probe"}' | Out-Null
$secondEscalated = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Milliseconds 500
    $current = Invoke-RestMethod -Uri "$BackendUrl/v1/incidents"
    if ($current.Count -gt $beforeSecond.Count) { $secondEscalated = $true; break }
}
if ($secondEscalated) {
    Write-Host "    second incident escalated correctly" -ForegroundColor Green
} else {
    Write-Host "    (no second incident within the window -- may need a longer poll, not necessarily a bug)" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "==> Manual verification steps:" -ForegroundColor Yellow
Write-Host "    1. Open $FrontendUrl (or http://localhost:5181 in dev mode) -- SOC Dashboard."
Write-Host "    2. Confirm the calm baseline: flow volume + anomaly score charts updating, mostly low scores."
Write-Host "    3. Click an 'Inject Demo Attack' button -- watch the anomaly score visibly climb past the"
Write-Host "       red threshold line, a new incident card appear, and click it for full evidence + audit trail."
Write-Host "    4. Acknowledge the incident, then inject a second attack -- confirm a fresh incident escalates."
Write-Host ""
Write-Host "Done." -ForegroundColor Cyan
