param([string]$DatabaseUrl=$env:DATABASE_URL,[string]$OutputDir=(Join-Path $env:LOCALAPPDATA 'TomatoTrace-BIO3514-v120\backups'))
$ErrorActionPreference='Stop'
if(!$DatabaseUrl){throw 'Set DATABASE_URL or provide -DatabaseUrl.'}
[void][IO.Directory]::CreateDirectory($OutputDir)
$file=Join-Path $OutputDir ('tomato_trace-'+(Get-Date -Format 'yyyyMMdd-HHmmss-fff')+'.dump')
if(Test-Path -LiteralPath $file){throw 'File exists'}
& pg_dump.exe --format=custom --no-owner --file=$file --dbname=$DatabaseUrl
if($LASTEXITCODE){throw 'pg_dump failed'}
Get-FileHash -LiteralPath $file -Algorithm SHA256
