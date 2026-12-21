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

& $PythonExe (Join-Path $projectRoot "scripts\init_db.py")
if($LASTEXITCODE){throw "Initialization failed"}
& (Get-Command npm.cmd).Source --prefix (Join-Path $projectRoot "frontend") run build
if ($LASTEXITCODE) {throw "Frontend build failed"}

$backendLog = Join-Path $projectRoot "logs\runs\waitress.stdout.log"
$backendError = Join-Path $projectRoot "logs\runs\waitress.stderr.log"
Start-Process `
    -FilePath $PythonExe `
    -ArgumentList @("-m", "waitress", "--listen=127.0.0.1:8000", "backend.wsgi:app") `
    -WorkingDirectory $projectRoot `
    -WindowStyle Hidden `
    -RedirectStandardOutput $backendLog `
    -RedirectStandardError $backendError

& (Join-Path $PSScriptRoot "start_nginx.ps1") -Action Start
Write-Output "TomatoTrace production preview: http://127.0.0.1:8080"

