param([switch]$Live)
$ErrorActionPreference='Stop'
$app=$PSScriptRoot
$python=(Get-Content -Raw -LiteralPath (Join-Path $app '.runtime\launcher.json') | ConvertFrom-Json).python
Push-Location $app
try{
 $env:RUN_DB_TESTS='1'
 & $python -m pytest -q
 if($LASTEXITCODE -ne 0){throw 'Tests failed.'}
 & $python tests/check_ui.py
 if($LASTEXITCODE -ne 0){throw 'Streamlit interface test failed.'}
 if($Live){
  & $python tests/validate_system.py
  if($LASTEXITCODE -ne 0){throw 'Live system validation failed.'}
 }
}finally{Pop-Location}
