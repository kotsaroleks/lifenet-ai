# Autonomous ePCR Documentation Agent -- PoC verification script
# Run from the repo root: pwsh ./scripts/demo.ps1 [-ScenarioTemplate chest_pain|mvc_trauma|fall|respiratory_distress|stroke]

param(
    [ValidateSet("chest_pain", "mvc_trauma", "fall", "respiratory_distress", "stroke")]
    [string]$ScenarioTemplate = "chest_pain",
    [string]$BackendUrl = "http://localhost:8021",
    [string]$FrontendUrl = "http://localhost:3001"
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

Write-Host "==> Starting a $ScenarioTemplate call" -ForegroundColor Cyan
$call = Invoke-RestMethod -Uri "$BackendUrl/v1/calls/start" -Method Post `
    -ContentType "application/json" -Body (@{ scenario_template = $ScenarioTemplate } | ConvertTo-Json)
$callId = $call.call_id
Write-Host "    call_id=$callId"
Write-Host "    transcript: $($call.transcript)"
Write-Host "    spans extracted: $($call.spans.Count)"

Write-Host "==> Fetching the PCR draft" -ForegroundColor Cyan
$draft = Invoke-RestMethod -Uri "$BackendUrl/v1/calls/$callId/pcr-draft"
Write-Host "    completeness: $($draft.completeness.populated)/$($draft.completeness.required_total) required fields"
Write-Host "    missing: $($draft.completeness.missing -join ', ')"
Write-Host "    narrative: $($draft.narrative_draft)"

Write-Host "==> Confirming Clear Call is blocked while incomplete" -ForegroundColor Cyan
try {
    Invoke-RestMethod -Uri "$BackendUrl/v1/calls/$callId/clear" -Method Post
    throw "expected 409, call unexpectedly cleared while incomplete"
} catch {
    if ($_.Exception.Response.StatusCode.value__ -ne 409) { throw }
    Write-Host "    confirmed: 409 Conflict, clear blocked" -ForegroundColor Green
}

Write-Host "==> Filling in every missing required field" -ForegroundColor Cyan
foreach ($missingEntry in $draft.completeness.missing) {
    $elementId = ($missingEntry -split " ")[0]
    $datatype = ($draft.nemsis_element_meta | Where-Object element_id -eq $elementId).datatype
    $value = if ($datatype -eq "number") { 1 } else { "documented" }
    Invoke-RestMethod -Uri "$BackendUrl/v1/calls/$callId/pcr-draft/field" -Method Post `
        -ContentType "application/json" -Body (@{ element_id = $elementId; value = $value } | ConvertTo-Json) | Out-Null
    Write-Host "    filled $elementId"
}

$finalDraft = Invoke-RestMethod -Uri "$BackendUrl/v1/calls/$callId/pcr-draft"
Write-Host "    completeness now: $($finalDraft.completeness.populated)/$($finalDraft.completeness.required_total)" -ForegroundColor Green

Write-Host "==> Clearing the call" -ForegroundColor Cyan
$cleared = Invoke-RestMethod -Uri "$BackendUrl/v1/calls/$callId/clear" -Method Post
Write-Host "    status=$($cleared.status)" -ForegroundColor Green

Write-Host ""
Write-Host "==> Manual verification steps:" -ForegroundColor Yellow
Write-Host "    1. Open $FrontendUrl (or http://localhost:5174 in dev mode)."
Write-Host "    2. Pick a scenario, confirm the transcript renders with highlighted spans."
Write-Host "    3. Confirm the completeness bar and Clear Call button react live to inline field edits."
Write-Host "    4. To test cross-agent live vitals: start an Agent 01 run at http://localhost:8010,"
Write-Host "       then start a call here with vitals_timeline_ref set to that run_id, and confirm"
Write-Host "       the draft's vitals_source is 'live' instead of 'reference_only'."
Write-Host ""
Write-Host "Done." -ForegroundColor Cyan
