# Finish (or refresh) the historical backfill. Safe to run any number of times.
#   powershell -ExecutionPolicy Bypass -File backfill\finish.ps1                # now
#   powershell -ExecutionPolicy Bypass -File backfill\finish.ps1 -WaitPid 1234  # after the backfill process exits
# 1) export rule sets from backfill\work.db   2) import into the LOCAL database (auto-backup + verify; only
#    ym_scheme_requirements / ym_attribute_definition are written)   3) validation report.
param([int]$WaitPid = 0)
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$log = Join-Path $root 'backfill\logs\finish.log'
if ($WaitPid -gt 0) { try { Wait-Process -Id $WaitPid -ErrorAction Stop } catch {} }
"=== finish started $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" | Out-File -Append -Encoding utf8 $log
# the import must target the app's own database (.env), never the working copy
Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
$env:YM_LLM_DISABLED = '1'
& "$root\venv\Scripts\python.exe" -I backfill\export_rule_sets.py 2>&1 | Select-String -Pattern 'exported|Error|Traceback' | Out-File -Append -Encoding utf8 $log
& "$root\venv\Scripts\python.exe" -I scripts\import_rule_sets.py backfill\export\rule_sets.json.gz --apply 2>&1 | Select-String -Pattern 'APPLIED|DRY RUN|Error|Traceback|refusing|failed' | Out-File -Append -Encoding utf8 $log
& "$root\venv\Scripts\python.exe" -I backfill\report.py 2>&1 | Select-String -Pattern '^\{|Error|Traceback' | Out-File -Append -Encoding utf8 $log
"=== finish done $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" | Out-File -Append -Encoding utf8 $log
