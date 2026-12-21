param([Parameter(Mandatory=$true)][string]$SourceDirectory,
      [Parameter(Mandatory=$true)][string]$DestinationZip)
$ErrorActionPreference='Stop'
# Package an already prepared, reviewed release folder only. Never include a worktree.
$root=(Resolve-Path -LiteralPath $SourceDirectory).Path
if(!(Test-Path -LiteralPath (Join-Path $root 'RELEASE.json')) -or !(Test-Path -LiteralPath (Join-Path $root 'tomato-trace-source.zip'))){throw 'Expected a prepared BIO3514 release directory.'}
if(Test-Path -LiteralPath $DestinationZip){throw 'Choose a new ZIP filename.'}
if([IO.Path]::GetFullPath($DestinationZip).StartsWith(($root+'\'),[StringComparison]::OrdinalIgnoreCase)){throw 'Output must be outside source directory.'}
# To run it, extract the source ZIP into a separate directory first.
Add-Type -AssemblyName System.IO.Compression.FileSystem
[IO.Compression.ZipFile]::CreateFromDirectory($root,[IO.Path]::GetFullPath($DestinationZip))
Get-FileHash -LiteralPath $DestinationZip
