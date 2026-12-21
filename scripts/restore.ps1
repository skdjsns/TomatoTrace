param([Parameter(Mandatory=$true)][string]$DumpPath,[Parameter(Mandatory=$true)][string]$TargetDatabaseUrl)
$ErrorActionPreference='Stop'
$dump=(Resolve-Path -LiteralPath $DumpPath).Path
# Only a new, empty database dedicated to recovery. No clean, no replacement.
$check=& psql.exe -X -At --dbname=$TargetDatabaseUrl -c "SELECT current_database() LIKE '%\_restore' ESCAPE '\' AND NOT EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public')"
if($LASTEXITCODE -or $check -ne 't'){throw 'Create an empty database ending in _restore first. Existing data cannot be overwritten.'}
& pg_restore.exe --exit-on-error --single-transaction --no-owner --no-acl --dbname=$TargetDatabaseUrl $dump
if($LASTEXITCODE){throw 'pg_restore failed; transaction rolled back'}
Write-Host 'Restore verified by exit status. Run scripts/verify_snapshot.py to check row counts.'
