param(
    [string]$PythonExe = "python"
)

$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path
if (-not $env:JWT_SECRET) {
    throw "Set JWT_SECRET in the environment before starting the application"
}

& (Join-Path $PSScriptRoot "postgres_dev.ps1") -Action Start

[void][IO.Directory]::CreateDirectory((Join-Path $projectRoot "logs/runs"))
$env:API_BASE_URL = "http://127.0.0.1:8000/api/v1"
$env:OLLAMA_BASE_URL = "http://127.0.0.1:11434"

& $PythonExe (Join-Path $projectRoot "scripts\init_db.py")
if($LASTEXITCODE){throw "Initialization failed"}

$backendLog = Join-Path $projectRoot "logs\runs\backend.stdout.log"
$backendError = Join-Path $projectRoot "logs\runs\backend.stderr.log"
$frontendLog = Join-Path $projectRoot "logs\runs\frontend.stdout.log"
$frontendError = Join-Path $projectRoot "logs\runs\frontend.stderr.log"

Start-Process `
    -FilePath $PythonExe `
    -ArgumentList @("-m", "backend.app") `
    -WorkingDirectory $projectRoot `
    -WindowStyle Hidden `
    -RedirectStandardOutput $backendLog `
    -RedirectStandardError $backendError

Start-Process `
    -FilePath (Get-Command npm.cmd).Source `
    -ArgumentList @("run", "dev", "--", "--host", "127.0.0.1") `
    -WorkingDirectory (Join-Path $projectRoot "frontend") `
    -WindowStyle Hidden `
    -RedirectStandardOutput $frontendLog `
    -RedirectStandardError $frontendError

Write-Output "Backend: http://127.0.0.1:8000/api/v1/health"
Write-Output "Frontend: http://127.0.0.1:5173"

