[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Package,
    [Parameter(Mandatory)][string]$SignTool,
    [Parameter(Mandatory)][string]$Corpus,
    [Parameter(Mandatory)][string]$Evidence
)
$ErrorActionPreference = 'Stop'
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted') {
    throw 'This certificate and installation test requires an isolated GitHub-hosted Windows runner.'
}
$name = 'AymanBounaouj.Kezunor'
$family = 'AymanBounaouj.Kezunor_s2bdte1vsevj0'
if (Get-AppxPackage -Name $name) { throw 'Store smoke test requires a clean account.' }
$root = New-Item -ItemType Directory -Path (Join-Path $env:RUNNER_TEMP ('kezunor-msix-test-' + [guid]::NewGuid()))
$fixture = Join-Path $root.FullName 'test-signed.msix'
Copy-Item -LiteralPath $Package -Destination $fixture
$certificate = $null
$trusted = $null
try {
    $certificate = New-SelfSignedCertificate -Type CodeSigningCert -Subject 'CN=B977AE43-FE47-4742-8947-CF28EAA3C5DA' -FriendlyName 'Ephemeral Kezunor package test' -CertStoreLocation 'Cert:\CurrentUser\My' -NotAfter (Get-Date).AddDays(1)
    $cer = Join-Path $root.FullName 'test.cer'
    Export-Certificate -Cert $certificate -FilePath $cer | Out-Null
    $trusted = Import-Certificate -FilePath $cer -CertStoreLocation 'Cert:\LocalMachine\TrustedPeople'
    & $SignTool sign /fd SHA256 /sha1 $certificate.Thumbprint $fixture
    if ($LASTEXITCODE) { throw 'SignTool could not sign the isolated test copy.' }
    & $SignTool verify /pa $fixture
    if ($LASTEXITCODE) { throw 'The isolated test signature did not validate.' }
    Add-AppxPackage -Path $fixture
    $registered = Get-AppxPackage -Name $name
    if ($registered.PackageFamilyName -ne $family) { throw 'Windows registered an unexpected package identity.' }
    Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
[ComImport, Guid("2e941141-7f97-4756-ba1d-9decde894a3d"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IActivation {
    [PreserveSig] int ActivateApplication([MarshalAs(UnmanagedType.LPWStr)] string id,
        [MarshalAs(UnmanagedType.LPWStr)] string args, uint options, out uint pid);
}
[ComImport, Guid("45BA127D-10A8-46EA-8AB7-56EA9078943C")]
class Activation {}
public static class PackageActivation {
    public static uint Start(string id, string args) {
        uint pid;
        Marshal.ThrowExceptionForHR(((IActivation)new Activation()).ActivateApplication(id, args, 0, out pid));
        return pid;
    }
}
"@
    $observed = @()
    foreach ($backend in @('qt','tk')) {
        $receipt = Join-Path $root.FullName "$backend.json"
        $switch = if ($backend -eq 'tk') { '--tk ' } else { '' }
        $command = $switch + '--filelocator-desktop-smoke "' + $Corpus + '" "' + $receipt + '"'
        $processId = [PackageActivation]::Start("$family!Kezunor", $command)
        $deadline = [DateTime]::UtcNow.AddSeconds(70)
        while (!(Test-Path -LiteralPath $receipt) -and [DateTime]::UtcNow -lt $deadline) { Start-Sleep -Milliseconds 350 }
        if (!(Test-Path -LiteralPath $receipt)) { throw "Installed $backend produced no smoke receipt (PID $processId)." }
        $result = Get-Content -Raw -LiteralPath $receipt | ConvertFrom-Json
        if ($result.backend -ne $backend -or $result.distribution -ne 'store' -or !$result.updates_managed -or
            ($result.cache_namespaces -join ',') -ne 'Kezunor.Packaged' -or $result.busy -or !$result.highlighting -or
            $result.warnings -ne 0 -or $result.matches -ne 5 -or
            ($result.methods -join ',') -ne 'document,pdf-text,pdf-text,spreadsheet,text' -or
            ($result.pages -join ',') -ne '1,178' -or ($backend -eq 'qt' -and (!$result.bidi -or !$result.drag_and_drop))) {
            throw "Installed $backend acceptance failed: $($result | ConvertTo-Json -Compress)"
        }
        $observed += $result
        Get-Process -Id $processId -ErrorAction SilentlyContinue | Wait-Process -Timeout 15 -ErrorAction SilentlyContinue
    }
    Remove-AppxPackage -Package $registered.PackageFullName
    if (Get-AppxPackage -Name $name) { throw 'Package uninstall did not complete.' }
    [ordered]@{family=$family; test_signed=$true; publicly_trusted=$false; removed=$true;
               launch_checks=$observed} | ConvertTo-Json -Depth 6 | Set-Content -Encoding utf8 -Path $Evidence
    $kit = Join-Path ([Environment]::GetFolderPath('ProgramFilesX86')) 'Windows Kits/10/App Certification Kit/appcert.exe'
    $destination = Split-Path $Evidence
    $certification = [ordered]@{status='NOT RUN'; exit_code=$null; checks=@()}
    if (Test-Path -LiteralPath $kit) {
        $report = Join-Path $root.FullName 'wack.xml'
        & $kit reset
        if ($LASTEXITCODE) { throw 'Windows App Certification Kit could not reset.' }
        & $kit test -appxpackagepath $fixture -reportoutputpath $report
        $certification.exit_code = $LASTEXITCODE
        if (Test-Path -LiteralPath $report) {
            [xml]$result = Get-Content -LiteralPath $report -Raw
            $certification.status = [string]$result.REPORT.OVERALL_RESULT
            $certification.checks = @($result.SelectNodes('//TEST') | ForEach-Object {
                [ordered]@{check=$_.GetAttribute('NAME'); result=$_.SelectSingleNode('RESULT').InnerText}
            })
        } else {
            $certification.status = 'NO REPORT'
        }
    }
    $certification | ConvertTo-Json -Depth 5 | Set-Content -Encoding utf8 (Join-Path $destination 'wack-summary.json')
} finally {
    Get-AppxPackage -Name $name | ForEach-Object { Remove-AppxPackage -Package $_.PackageFullName -ErrorAction SilentlyContinue }
    if ($trusted) { Remove-Item -LiteralPath "Cert:\LocalMachine\TrustedPeople\$($trusted.Thumbprint)" -ErrorAction SilentlyContinue }
    if ($certificate) { Remove-Item -LiteralPath "Cert:\CurrentUser\My\$($certificate.Thumbprint)" -ErrorAction SilentlyContinue }
}
