param([string]$Python='python',[string]$PostgresHome='C:\Program Files\PostgreSQL\18')
$ErrorActionPreference='Stop'
$app=$PSScriptRoot
# A short path avoids Windows path limits in Streamlit's bundled examples.
$environment=Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'Codex\geoai-env'
if(-not (Test-Path -LiteralPath (Join-Path $environment 'Scripts\python.exe'))){
 & $Python -m venv $environment
 if($LASTEXITCODE -ne 0){throw 'Creating the Python environment failed.'}
}
$pythonExe=Join-Path $environment 'Scripts\python.exe'
& $pythonExe -m pip install -r (Join-Path $app 'requirements.txt')
if($LASTEXITCODE -ne 0){throw 'Installing Python dependencies failed.'}
& $pythonExe (Join-Path $app 'scripts\setup_native.py') --postgres-home $PostgresHome
if($LASTEXITCODE -ne 0){throw 'Native database setup failed.'}
Write-Host 'Install Ollama if needed, then run: ollama pull llama3.2:3b'
Write-Host 'Run Start.ps1 to launch the app.'
