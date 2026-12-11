[CmdletBinding()]
param([Parameter(Mandatory)][string]$Destination)

$ErrorActionPreference = 'Stop'
$stage = New-Item -ItemType Directory -Force -Path $Destination
$zip = Join-Path $stage.FullName 'nsis-3.13.zip'
if (Test-Path -LiteralPath $zip) { throw 'Choose a new compiler staging directory.' }
$expected = 'BA63DFFC4410EE89193E1CB5A41989991BD77C61068DA17E3156D136B7B0B3D8'
$route = 'project/nsis/NSIS%203/3.13/nsis-3.13.zip'
$servers = @('downloads.sourceforge.net', 'master.dl.sourceforge.net',
             'pilotfiber.dl.sourceforge.net', 'netix.dl.sourceforge.net')
$verified = $false
foreach ($server in $servers) {
    & curl.exe --proto '=https' --proto-redir '=https' --fail --location --silent --show-error `
        --connect-timeout 12 --max-time 35 --output $zip "https://$server/$route"
    if ($LASTEXITCODE -eq 0 -and (Get-FileHash -Algorithm SHA256 -LiteralPath $zip).Hash -eq $expected) {
        $verified = $true
        break
    }
}
if (!$verified) { throw 'No SourceForge endpoint returned the pinned NSIS archive.' }
$compiler = Join-Path $stage.FullName 'compiler'
Expand-Archive -LiteralPath $zip -DestinationPath $compiler
$entry = Join-Path $compiler 'nsis-3.13/makensis.exe'
if (!(Test-Path -LiteralPath $entry -PathType Leaf)) { throw 'NSIS archive layout changed.' }
Write-Output $entry
