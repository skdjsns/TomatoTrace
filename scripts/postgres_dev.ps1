param([ValidateSet('Start','Stop','Status')][string]$Action='Start',
      [string]$DataRoot=(Join-Path $env:LOCALAPPDATA 'TomatoTrace-BIO3514-v120'),
      [int]$Port=55437, [string]$PgBin='C:\Program Files\PostgreSQL\18\bin')
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath($DataRoot)
$data=Join-Path $root 'postgres'
$ctl=Join-Path $PgBin 'pg_ctl.exe'
if(-not (Test-Path -LiteralPath $ctl)){throw 'PostgreSQL 18 not found; supply -PgBin.'}
$marker=Join-Path $root 'bio3514.cluster'
if((Test-Path -LiteralPath $data) -and !(Test-Path -LiteralPath $marker)){throw 'Not a course-managed cluster. Supply a new -DataRoot.'}
if($Action -eq 'Status'){& $ctl -D $data status; return}
if($Action -eq 'Stop'){& $ctl -D $data -w stop -m fast; if($LASTEXITCODE){throw 'Stop failed'}; return}
if(!$env:PGPASSWORD){throw 'Set PGPASSWORD for the local demo first.'}
if(!(Test-Path -LiteralPath (Join-Path $data 'PG_VERSION'))){
  [void][IO.Directory]::CreateDirectory($root)
  $file=Join-Path $root ([IO.Path]::GetRandomFileName())
  try {
    [IO.File]::WriteAllText($file,$env:PGPASSWORD)
    & (Join-Path $PgBin 'initdb.exe') -D $data -U tomato_dev --auth=scram-sha-256 --encoding=UTF8 --locale=C "--pwfile=$file"
    if($LASTEXITCODE){throw 'initdb failed; do not reuse an incomplete cluster.'}
    [IO.File]::WriteAllText($marker,'TomatoTrace v1.2.0')
  } finally { if(Test-Path -LiteralPath $file){Remove-Item -LiteralPath $file} }
}
& $ctl -D $data status | Out-Null
if($LASTEXITCODE -ne 0){
 & $ctl -D $data -l (Join-Path $root 'postgres.log') -o "-p $Port -h 127.0.0.1 -c timezone=Asia/Shanghai" -w start
 if($LASTEXITCODE){throw 'Startup failed. Check the log or choose another port.'}
}
$opts=@('-h','127.0.0.1','-p',"$Port",'-U','tomato_dev')
$actual=& (Join-Path $PgBin 'psql.exe') @opts -X -d postgres -Atc 'SHOW data_directory'
if($LASTEXITCODE -or !$actual -or [IO.Path]::GetFullPath($actual) -ne $data){throw 'Port belongs to a different cluster.'}
foreach($db in @('tomato_trace','tomato_trace_test')){
 $exists=& (Join-Path $PgBin 'psql.exe') @opts -X -d postgres -Atc "SELECT 1 FROM pg_database WHERE datname='$db'"
 if($LASTEXITCODE){throw 'Database check failed'}
 if($exists -ne '1'){& (Join-Path $PgBin 'createdb.exe') @opts $db; if($LASTEXITCODE){throw 'createdb failed'}}
}
$env:DATABASE_URL="postgresql://tomato_dev@127.0.0.1:$Port/tomato_trace"
$env:TEST_DATABASE_URL="postgresql://tomato_dev@127.0.0.1:$Port/tomato_trace_test"
Write-Host "TomatoTrace: 127.0.0.1:$Port (local demo only)"
