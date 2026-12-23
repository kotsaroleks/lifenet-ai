# Hospital Capacity & Routing Agent -- PoC verification script
# Run from the repo root: pwsh ./scripts/demo.ps1

param(
    [string]$BackendUrl = "http://localhost:8051",
    [string]$FrontendUrl = "http://localhost:3004"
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

Write-Host "==> Fetching real Denver-metro hospital network" -ForegroundColor Cyan
$hospitals = Invoke-RestMethod -Uri "$BackendUrl/v1/network/hospitals"
Write-Host "    $($hospitals.Count) real hospitals loaded"
$denverHealth = $hospitals | Where-Object { $_.facility_id -eq "060011" }
Write-Host "    e.g. $($denverHealth.name) -- trauma_level=$($denverHealth.capabilities.trauma_level) stroke=$($denverHealth.capabilities.stroke_center_level)"

Write-Host "==> Requesting a stroke routing recommendation near a non-stroke-designated area" -ForegroundColor Cyan
$body = @{ location = @{ lat = 39.55; lon = -104.83 }; suspected_condition = "stroke" } | ConvertTo-Json
$rec = Invoke-RestMethod -Uri "$BackendUrl/v1/routing/recommend" -Method Post -ContentType "application/json" -Body $body
Write-Host "    $($rec.candidates.Count) candidates scored"
$recommended = $rec.candidates | Where-Object { $_.facility_id -eq $rec.recommendation }
Write-Host "    recommended: $($recommended.name) ($($recommended.capability_match), $($recommended.drive_time_min) min, source=$($recommended.route_source))"
Write-Host "    explain: $($rec.explain)"
$noEdCandidate = $rec.candidates | Where-Object { $_.facility_id -eq "064003" }
if ($noEdCandidate) { throw "Colorado Mental Health Hospital (no ED) should never appear as a routing candidate" }
Write-Host "    confirmed: no-ED hospital correctly excluded from candidacy" -ForegroundColor Green

Write-Host "==> Advancing the capacity simulator" -ForegroundColor Cyan
$tick = Invoke-RestMethod -Uri "$BackendUrl/v1/simulator/tick" -Method Post
Write-Host "    tick #$($tick.tick_number), $($tick.hospitals.Count) hospitals updated"

Write-Host "==> Fetching capacity history for Denver Health" -ForegroundColor Cyan
$history = Invoke-RestMethod -Uri "$BackendUrl/v1/network/hospitals/060011/capacity-history"
Write-Host "    $($history.Count) history point(s)"

Write-Host ""
Write-Host "==> Manual verification steps:" -ForegroundColor Yellow
Write-Host "    1. Open $FrontendUrl (or http://localhost:5177 in dev mode) -- Network Map."
Write-Host "    2. Confirm real Denver-metro hospital pins colored green/amber/red by occupancy."
Write-Host "    3. Pick a scenario + starting location, click 'Get Routing Recommendation'."
Write-Host "    4. Confirm route lines are drawn (solid = real OSRM route, dashed = fallback estimate),"
Write-Host "       the recommended hospital's line is visually distinct, and the explain panel is legible."
Write-Host "    5. Click a hospital pin, confirm its capacity trend chart; click 'Advance Capacity Tick'"
Write-Host "       a few times and watch pins shift color and the trend chart update."
Write-Host ""
Write-Host "Done." -ForegroundColor Cyan
