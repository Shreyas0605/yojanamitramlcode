# Approved 2026-12-02: start the full-catalogue LEE run on NVIDIA (free tier) once the rules backfill has finished,
# so both don't compete for the same rate limit. Safe to re-run: finished schemes are skipped (checkpoints).
#   powershell -ExecutionPolicy Bypass -File llm_eligibility_extractor\tools\run_full_after.ps1 -WaitPid <backfill pid>
param([int]$WaitPid = 0)
$lee = Split-Path -Parent $PSScriptRoot
Set-Location $lee
$log = Join-Path $lee 'output\full.log'
if ($WaitPid -gt 0) { try { Wait-Process -Id $WaitPid -ErrorAction Stop } catch {} }
"=== full run starting $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" | Out-File -Append -Encoding utf8 $log
$env:LLM_PROVIDER = 'nvidia'
$env:LLM_MAX_CONCURRENCY = '3'
$env:LLM_MIN_INTERVAL_S = '3'
$env:LLM_MAX_RETRIES = '9'
$env:LLM_TIMEOUT_S = '400'
$env:PYTHONIOENCODING = 'utf-8'
& "$lee\.venv\Scripts\python.exe" -m lee.cli run --run-name full --all --approve-full-run --workers 3 2>&1 | Out-File -Append -Encoding utf8 $log
# second pass: retry anything that failed (e.g. transient rate limits)
& "$lee\.venv\Scripts\python.exe" -m lee.cli run --run-name full --all --approve-full-run --workers 2 --retry-failed 2>&1 | Out-File -Append -Encoding utf8 $log
"=== full run finished $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" | Out-File -Append -Encoding utf8 $log
