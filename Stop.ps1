$ErrorActionPreference='Stop'
$app=$PSScriptRoot
$pidfile=Join-Path $app '.runtime\streamlit.pid'
if(Test-Path -LiteralPath $pidfile){
 $appPid=[int](Get-Content -LiteralPath $pidfile)
 $process=Get-CimInstance Win32_Process -Filter "ProcessId=$appPid" -ErrorAction SilentlyContinue
 if($process -and $process.CommandLine.Contains((Join-Path $app 'app.py'))){Stop-Process -Id $appPid}
}
$pgctl=Join-Path $app '.runtime\pgsql\bin\pg_ctl.exe'
& $pgctl -D (Join-Path $app '.runtime\pgdata') -m fast -w stop
