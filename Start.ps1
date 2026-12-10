param([switch]$NoBrowser)
$ErrorActionPreference='Stop'
$app=$PSScriptRoot
$config=Join-Path $app '.runtime\launcher.json'
if(-not (Test-Path -LiteralPath $config)){throw 'Run Setup.ps1 first.'}
$python=(Get-Content -Raw -LiteralPath $config | ConvertFrom-Json).python
if(-not (Test-Path -LiteralPath $python)){throw 'Python environment is missing. Run Setup.ps1.'}
$pgctl=Join-Path $app '.runtime\pgsql\bin\pg_ctl.exe'
$pgdata=Join-Path $app '.runtime\pgdata'
& $pgctl -D $pgdata status *> $null
if($LASTEXITCODE -ne 0){
 $process=Start-Process -FilePath $pgctl -ArgumentList @('-D',('"'+$pgdata+'"'),'-l',('"'+(Join-Path $app '.runtime\postgres.log')+'"'),'-w','start') -WindowStyle Hidden -PassThru
 if(-not $process.WaitForExit(15000) -or $process.ExitCode -ne 0){throw 'The project database failed to start. See .runtime\postgres.log.'}
}
$healthy=$false
try{$healthy=(Invoke-WebRequest 'http://127.0.0.1:8501/_stcore/health' -TimeoutSec 2).StatusCode -eq 200}catch{}
if(-not $healthy){
 $process=Start-Process -FilePath $python -ArgumentList @('-m','streamlit','run',('"'+(Join-Path $app 'app.py')+'"'),'--server.address','127.0.0.1','--server.port','8501','--server.headless','true','--browser.gatherUsageStats','false') -WorkingDirectory $app -WindowStyle Hidden -RedirectStandardOutput (Join-Path $app '.runtime\streamlit.log') -RedirectStandardError (Join-Path $app '.runtime\streamlit-error.log') -PassThru
 $process.Id | Set-Content -LiteralPath (Join-Path $app '.runtime\streamlit.pid')
 for($attempt=0;$attempt -lt 20;$attempt++){
  try{if((Invoke-WebRequest 'http://127.0.0.1:8501/_stcore/health' -TimeoutSec 1).StatusCode -eq 200){$healthy=$true;break}}catch{}
  Start-Sleep -Milliseconds 500
 }
 if(-not $healthy){throw 'Streamlit failed to start. See .runtime\streamlit-error.log.'}
}
Write-Host 'GeoAI Airport Explorer is running at http://127.0.0.1:8501'
if(-not $NoBrowser){Start-Process 'http://127.0.0.1:8501'}
