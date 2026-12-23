# Fleet Readiness Agent -- PoC verification script
# Run from the repo root: pwsh ./scripts/demo.ps1

param(
    [string]$BackendUrl = "http://localhost:8031",
    [string]$FrontendUrl = "http://localhost:3002",
    [int]$MaxTicks = 30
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

Write-Host "==> Fetching initial fleet" -ForegroundColor Cyan
$fleet = Invoke-RestMethod -Uri "$BackendUrl/v1/fleet"
Write-Host "    $($fleet.Count) devices loaded"
$greenCount = ($fleet | Where-Object { $_.status -eq "green" }).Count
Write-Host "    $greenCount currently green"

Write-Host "==> Advancing the fleet simulator until at least one ticket appears (max $MaxTicks ticks)" -ForegroundColor Cyan
$foundTicket = $false
for ($i = 0; $i -lt $MaxTicks; $i++) {
    $result = Invoke-RestMethod -Uri "$BackendUrl/v1/simulator/tick" -Method Post
    if ($result.new_tickets.Count -gt 0) {
        Write-Host "    tick #$($result.tick_number): $($result.new_tickets.Count) new ticket(s)" -ForegroundColor Green
        foreach ($t in $result.new_tickets) {
            Write-Host "      [$($t.reason)] $($t.device_id): $($t.detail)"
        }
        $foundTicket = $true
        break
    }
}
if (-not $foundTicket) { throw "No tickets appeared within $MaxTicks ticks -- unexpected given the fleet's starting distribution" }

Write-Host "==> Final fleet status counts" -ForegroundColor Cyan
$finalFleet = Invoke-RestMethod -Uri "$BackendUrl/v1/fleet"
$counts = $finalFleet | Group-Object status | ForEach-Object { "$($_.Name)=$($_.Count)" }
Write-Host "    $($counts -join ', ')"

Write-Host "==> Acknowledging one open ticket" -ForegroundColor Cyan
$openTickets = Invoke-RestMethod -Uri "$BackendUrl/v1/tickets?status=open"
$ticketId = $openTickets[0].ticket_id
$acked = Invoke-RestMethod -Uri "$BackendUrl/v1/tickets/$ticketId/ack" -Method Post
Write-Host "    ticket $ticketId status=$($acked.status)" -ForegroundColor Green

Write-Host "==> Fetching device detail + projected trend for a flagged device" -ForegroundColor Cyan
$atRiskDevice = $finalFleet | Where-Object { $_.status -ne "green" } | Select-Object -First 1
if ($atRiskDevice) {
    $detail = Invoke-RestMethod -Uri "$BackendUrl/v1/fleet/$($atRiskDevice.device_id)"
    Write-Host "    $($detail.device_id) trajectory=$($detail.source_trajectory) days_to_threshold=$($detail.days_to_threshold)"
    Write-Host "    battery_history points: $($detail.battery_history.Count), projected_trend points: $($detail.projected_trend.Count)"
}

Write-Host ""
Write-Host "==> Manual verification steps:" -ForegroundColor Yellow
Write-Host "    1. Open $FrontendUrl (or http://localhost:5175 in dev mode) -- Fleet Grid."
Write-Host "    2. Click 'Advance Fleet Tick' a few times, watch tiles shift color and days-to-failure update."
Write-Host "    3. Click into an amber/red device -- confirm the capacity-fade chart shows a solid real-data line"
Write-Host "       and a dashed projected line crossing the red 70% threshold reference line."
Write-Host "    4. Open Service Queue, click Acknowledge on an open ticket, confirm it moves to Acknowledged."
Write-Host ""
Write-Host "Done." -ForegroundColor Cyan
