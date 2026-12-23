# Billing & Revenue Cycle Agent -- PoC verification script
# Run from the repo root: pwsh ./scripts/demo.ps1

param(
    [string]$BackendUrl = "http://localhost:8061",
    [string]$FrontendUrl = "http://localhost:3005",
    [string]$Agent02Url = "http://localhost:8021"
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

Write-Host "==> Checking a real fee-schedule rate (A0427, ALS1 emergency)" -ForegroundColor Cyan
$rate = Invoke-RestMethod -Uri "$BackendUrl/v1/fee-schedule/A0427"
Write-Host "    `$$($rate.allowed_amount_usd) (CY$($rate.fee_schedule_year), contractor $($rate.contractor) locality $($rate.locality))" -ForegroundColor Green
if ($rate.allowed_amount_usd -ne 576.18) { throw "Expected the real CY2026 CO rate 576.18, got $($rate.allowed_amount_usd)" }

Write-Host "==> Generating a synthetic claim (blank call_id)" -ForegroundColor Cyan
$claim = Invoke-RestMethod -Uri "$BackendUrl/v1/claims/from-call/new" -Method Post
Write-Host "    claim $($claim.claim_id): source=$($claim.pcr_source) call_id=$($claim.call_id)"
Write-Host "    $($claim.line_items.Count) line items, total=`$$($claim.total_allowed_usd)"
Write-Host "    $($claim.denial_risk_flags.Count) denial risk flag(s):"
foreach ($f in $claim.denial_risk_flags) {
    Write-Host "      [$($f.risk)] $($f.carc_category): $($f.detail)"
}

Write-Host "==> Holding that claim with a documentation note" -ForegroundColor Cyan
$held = Invoke-RestMethod -Uri "$BackendUrl/v1/claims/$($claim.claim_id)/review" -Method Post -ContentType "application/json" -Body '{"action":"hold","notes":"Verified via demo.ps1"}'
Write-Host "    claim $($held.claim_id) status=$($held.status)" -ForegroundColor Green

Write-Host "==> Checking whether Agent 02 has a real cleared call to fetch live" -ForegroundColor Cyan
$liveCallId = $null
try {
    $agent02Health = Invoke-RestMethod -Uri "$Agent02Url/v1/health" -TimeoutSec 2
    if ($agent02Health.status -eq "ok") {
        Write-Host "    Agent 02 is up at $Agent02Url" -ForegroundColor Green
    }
} catch {
    Write-Host "    Agent 02 isn't reachable at $Agent02Url -- skipping live cross-agent check (this is fine; use a blank call_id for synthetic data)" -ForegroundColor Yellow
}

if ($liveCallId) {
    $liveClaim = Invoke-RestMethod -Uri "$BackendUrl/v1/claims/from-call/$liveCallId" -Method Post
    Write-Host "    claim from real call $liveCallId -> source=$($liveClaim.pcr_source)" -ForegroundColor Green
} else {
    Write-Host "    (No specific cleared call_id supplied to this script -- pass one via Agent 02's own UI/API"
    Write-Host "     and POST /v1/claims/from-call/{that call_id} manually to see a real agent02_live claim.)"
}

Write-Host "==> Confirming a bogus call_id is rejected, not invented" -ForegroundColor Cyan
try {
    Invoke-RestMethod -Uri "$BackendUrl/v1/claims/from-call/call_does_not_exist_12345" -Method Post
    throw "expected an error for an unknown call_id"
} catch {
    $code = $_.Exception.Response.StatusCode.value__
    if ($code -notin 404, 502) { throw }
    Write-Host "    confirmed: $code, no claim created" -ForegroundColor Green
}

Write-Host ""
Write-Host "==> Manual verification steps:" -ForegroundColor Yellow
Write-Host "    1. Open $FrontendUrl (or http://localhost:5178 in dev mode) -- Claim Review."
Write-Host "    2. Leave the call_id field blank, click 'Load / Extract Claim' -- confirm real fee-schedule"
Write-Host "       pricing, risk-sorted denial flags, and the synthetic-source note."
Write-Host "    3. If Agent 02 (http://localhost:3001) has a cleared call, enter its call_id here instead --"
Write-Host "       confirm the UI labels it 'Sourced from Agent 02 (live...)'."
Write-Host "    4. Click Approve on one claim, Hold with a note on another -- confirm both terminal states render."
Write-Host ""
Write-Host "Done." -ForegroundColor Cyan
