param(
    [ValidateSet("Start", "Stop", "Test")]
    [string]$Action = "Start",
    [string]$NginxExe = ""
)

$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path
if (-not $NginxExe) {
    $command = Get-Command nginx.exe -ErrorAction SilentlyContinue
    if ($command) {
        $NginxExe = $command.Source
    } else {
        $packageRoot = Join-Path $env:LOCALAPPDATA "Microsoft\WinGet\Packages"
        $candidate = Get-ChildItem `
            -Path (Join-Path $packageRoot "nginxinc.nginx*") `
            -Filter "nginx.exe" `
            -Recurse `
            -ErrorAction SilentlyContinue |
            Sort-Object LastWriteTime -Descending |
            Select-Object -First 1
        if ($candidate) {
            $NginxExe = $candidate.FullName
        }
    }
}
$nginx = $NginxExe
$config = Join-Path $projectRoot "deployment\nginx-local.conf"

if (-not (Test-Path -LiteralPath $nginx)) {
    throw "Nginx was not found; pass -NginxExe with the local nginx.exe path"
}

foreach ($relative in @("logs", "tmp\nginx\client-body", "tmp\nginx\proxy", "tmp\nginx\fastcgi", "tmp\nginx\uwsgi", "tmp\nginx\scgi")) {
    New-Item -ItemType Directory -Path (Join-Path $projectRoot $relative) -Force | Out-Null
}

switch ($Action) {
    "Test" {
        & $nginx -p "$projectRoot\" -c $config -t
    }
    "Start" {
        $process = Start-Process `
            -FilePath $nginx `
            -ArgumentList @("-p", "$projectRoot\", "-c", $config) `
            -WindowStyle Hidden `
            -PassThru
        Start-Sleep -Seconds 1
        if ($process.HasExited) {
            throw "Nginx exited during startup with code $($process.ExitCode)"
        }
        Write-Output "TomatoTrace Nginx: http://127.0.0.1:8080"
    }
    "Stop" {
        & $nginx -p "$projectRoot\" -c $config -s stop
    }
}
