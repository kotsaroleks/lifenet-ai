# Training & Simulation Agent -- PoC verification script
# Run from the repo root: pwsh ./scripts/demo.ps1

param(
    [string]$BackendUrl = "http://localhost:8071",
    [string]$FrontendUrl = "http://localhost:3006"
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

Write-Host "==> Generating a cardiac scenario" -ForegroundColor Cyan
$scenario = Invoke-RestMethod -Uri "$BackendUrl/v1/scenarios/generate" -Method Post -ContentType "application/json" -Body '{"case_type":"cardiac"}'
Write-Host "    scenario $($scenario.scenario_id): $($scenario.presentation)"
Write-Host "    case_mix_weight_source: $($scenario.case_mix_weight_source.source_label) ($($scenario.case_mix_weight_source.raw_pct)%)"

Write-Host "==> Starting a trainee session" -ForegroundColor Cyan
$traineeId = "trainee_demo_script"
$session = Invoke-RestMethod -Uri "$BackendUrl/v1/scenarios/$($scenario.scenario_id)/sessions" -Method Post -ContentType "application/json" -Body "{`"trainee_id`":`"$traineeId`"}"
Write-Host "    session $($session.session_id) started, first decision: $($session.next_decision_point.prompt)"

Write-Host "==> Answering all 3 decision points (deliberately getting one wrong)" -ForegroundColor Cyan
$answers = @(
    @{ decision_point = "dp_1"; choice = "Full set of vitals first" },   # wrong -- recommended is 12-lead ECG first
    @{ decision_point = "dp_2"; choice = "Aspirin per protocol" },       # correct
    @{ decision_point = "dp_3"; choice = "PCI-capable facility, notify en route" }  # correct
)
foreach ($answer in $answers) {
    $body = $answer | ConvertTo-Json
    $session = Invoke-RestMethod -Uri "$BackendUrl/v1/sessions/$($session.session_id)/decide" -Method Post -ContentType "application/json" -Body $body
}
Write-Host "    session status=$($session.status) score_pct=$($session.score_pct)" -ForegroundColor Green
if ($session.score_pct -ne ([math]::Round(200.0/3, 1))) { Write-Host "    (score arithmetic looks off -- expected ~66.7%)" -ForegroundColor Yellow }

Write-Host "==> Fetching feedback" -ForegroundColor Cyan
$feedback = Invoke-RestMethod -Uri "$BackendUrl/v1/sessions/$($session.session_id)/feedback"
foreach ($item in $feedback.feedback) {
    $mark = if ($item.trainee_choice -eq $item.recommended_choice) { "correct" } else { "REVIEW" }
    Write-Host "    [$mark] $($item.decision_point): chose '$($item.trainee_choice)' -- $($item.citation)"
}
Write-Host "    weakest_competency_area: $($feedback.weakest_competency_area)"

Write-Host "==> Confirming the out-of-order decision guardrail" -ForegroundColor Cyan
$scenario2 = Invoke-RestMethod -Uri "$BackendUrl/v1/scenarios/generate" -Method Post -ContentType "application/json" -Body '{"case_type":"trauma"}'
$session2 = Invoke-RestMethod -Uri "$BackendUrl/v1/scenarios/$($scenario2.scenario_id)/sessions" -Method Post -ContentType "application/json" -Body "{`"trainee_id`":`"$traineeId`"}"
$rejected = $false
try {
    Invoke-RestMethod -Uri "$BackendUrl/v1/sessions/$($session2.session_id)/decide" -Method Post -ContentType "application/json" -Body '{"decision_point":"dp_2","choice":"Needle decompression"}' | Out-Null
} catch {
    $rejected = $true
}
if ($rejected) {
    Write-Host "    out-of-order decision correctly rejected" -ForegroundColor Green
} else {
    throw "expected the out-of-order decision (dp_2 before dp_1) to be rejected, but it succeeded"
}

Write-Host "==> Fetching the demo cohort summary" -ForegroundColor Cyan
$cohort = Invoke-RestMethod -Uri "$BackendUrl/v1/cohort/demo_cohort_alpha/summary"
Write-Host "    $($cohort.average_score_by_competency_area.Count) competency area(s) with data, $($cohort.recently_generated_scenario_mix.Count) scenario type(s) in the recent mix"

Write-Host ""
Write-Host "==> Manual verification steps:" -ForegroundColor Yellow
Write-Host "    1. Open $FrontendUrl (or http://localhost:5179 in dev mode) -- Trainee Session."
Write-Host "    2. Pick a scenario type + trainee ID, work through all 3 decision points, watch the timer run."
Write-Host "    3. Confirm it navigates to the Feedback Report -- correct/review coloring, citations, notes."
Write-Host "    4. Open Training Officer Dashboard -- confirm the bar chart, heatmap, and recent-mix list"
Write-Host "       reflect the sessions you just ran."
Write-Host ""
Write-Host "Done." -ForegroundColor Cyan
