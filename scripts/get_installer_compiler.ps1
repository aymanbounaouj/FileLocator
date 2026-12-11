[CmdletBinding()]
param([Parameter(Mandatory)][string]$Destination)

$ErrorActionPreference = 'Stop'
$stage = New-Item -ItemType Directory -Force -Path $Destination
$zip = Join-Path $stage.FullName 'nsis-3.13.zip'
if (Test-Path -LiteralPath $zip) { throw 'Choose a new compiler staging directory.' }
Invoke-WebRequest -Uri 'https://downloads.sourceforge.net/project/nsis/NSIS%203/3.13/nsis-3.13.zip' -OutFile $zip
$expected = 'BA63DFFC4410EE89193E1CB5A41989991BD77C61068DA17E3156D136B7B0B3D8'
if ((Get-FileHash -Algorithm SHA256 -LiteralPath $zip).Hash -ne $expected) {
    throw 'NSIS archive digest did not match the pinned compiler.'
}
$compiler = Join-Path $stage.FullName 'compiler'
Expand-Archive -LiteralPath $zip -DestinationPath $compiler
$entry = Join-Path $compiler 'nsis-3.13/makensis.exe'
if (!(Test-Path -LiteralPath $entry -PathType Leaf)) { throw 'NSIS archive layout changed.' }
Write-Output $entry
