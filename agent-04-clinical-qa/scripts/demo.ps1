# Clinical Quality & Compliance Agent -- PoC verification script
# Run from the repo root: pwsh ./scripts/demo.ps1

param(
    [string]$BackendUrl = "http://localhost:8041",
    [string]$FrontendUrl = "http://localhost:3003"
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

Write-Host "==> Generating a demo case batch" -ForegroundColor Cyan
$batch = Invoke-RestMethod -Uri "$BackendUrl/v1/cases/generate" -Method Post -ContentType "application/json" -Body '{"batch_size":200}'
Write-Host "    batch $($batch.batch_id): $($batch.case_count) cases, $($batch.flags_created) flags created" -ForegroundColor Green
if ($batch.flags_created -eq 0) { throw "Expected at least one deviation flag from a 200-case batch" }

Write-Host "==> Fetching pending flags for this batch" -ForegroundColor Cyan
$flags = Invoke-RestMethod -Uri "$BackendUrl/v1/flags?status=pending&batch_id=$($batch.batch_id)"
Write-Host "    $($flags.Count) pending flags"
$bySeverity = $flags | Group-Object severity | ForEach-Object { "$($_.Name)=$($_.Count)" }
Write-Host "    severity breakdown: $($bySeverity -join ', ')"

Write-Host "==> Pulling full scoring for the first flagged case" -ForegroundColor Cyan
$firstFlag = $flags[0]
$scoring = Invoke-RestMethod -Uri "$BackendUrl/v1/cases/$($firstFlag.case_id)/scoring"
$applicable = @($scoring.measures | Where-Object { $_.applicable })
Write-Host "    case $($firstFlag.case_id): $($applicable.Count) applicable measure(s) of $($scoring.measures.Count) total"

Write-Host "==> Reviewing that flag as Justified" -ForegroundColor Cyan
$reviewed = Invoke-RestMethod -Uri "$BackendUrl/v1/flags/$($firstFlag.flag_id)/review" -Method Post -ContentType "application/json" -Body '{"status":"justified","notes":"Verified via demo.ps1 -- explained by scene safety hold."}'
Write-Host "    flag $($reviewed.flag_id) status=$($reviewed.review_status)" -ForegroundColor Green

Write-Host "==> Fetching the CQI report (JSON)" -ForegroundColor Cyan
$report = Invoke-RestMethod -Uri "$BackendUrl/v1/reports/cqi?period=latest"
Write-Host "    case_count=$($report.case_count) measures_scored=$($report.measures_scored) flags_requiring_review=$($report.flags_requiring_review)"
Write-Host "    CARES bystander CPR (all OHCA) benchmark: $($report.benchmark_context.bystander_cpr_rate_all_ohca)"

Write-Host "==> Exporting the CQI report as PDF" -ForegroundColor Cyan
$pdfPath = Join-Path $env:TEMP "agent04_cqi_report.pdf"
Invoke-WebRequest -Uri "$BackendUrl/v1/reports/cqi?period=latest&format=pdf" -OutFile $pdfPath
$pdfBytes = [System.IO.File]::ReadAllBytes($pdfPath)
$header = [System.Text.Encoding]::ASCII.GetString($pdfBytes[0..4])
if ($header -ne "%PDF-") { throw "Exported file does not look like a PDF (header: $header)" }
Write-Host "    PDF written to $pdfPath ($($pdfBytes.Length) bytes, header OK)" -ForegroundColor Green

Write-Host ""
Write-Host "==> Manual verification steps:" -ForegroundColor Yellow
Write-Host "    1. Open $FrontendUrl (or http://localhost:5176 in dev mode) -- Review Queue."
Write-Host "    2. Sort by severity/date/status, filter by status; click a flag."
Write-Host "    3. Confirm the evidence card, the full 5-measure scorecard (N/A rows included), and"
Write-Host "       the Justified/Deviation Confirmed buttons with note-suggestion chips."
Write-Host "    4. Open CQI Report, toggle latest/all, confirm pass-rate bars and the CARES benchmark"
Write-Host "       panel, then click Export PDF and confirm a real PDF downloads."
Write-Host ""
Write-Host "Done." -ForegroundColor Cyan
