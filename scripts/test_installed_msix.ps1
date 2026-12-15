[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Package,
    [Parameter(Mandatory)][string]$Baseline,
    [Parameter(Mandatory)][version]$Version,
    [Parameter(Mandatory)][version]$BaselineVersion,
    [Parameter(Mandatory)][string]$SignTool,
    [Parameter(Mandatory)][string]$Corpus,
    [Parameter(Mandatory)][string]$Evidence,
    [Parameter(Mandatory)][string]$LegacyInstaller,
    [Parameter(Mandatory)][string]$NativeInstaller,
    [Parameter(Mandatory)][string]$OcrBin
)
$ErrorActionPreference = 'Stop'
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted') {
    throw 'This certificate and installation test requires an isolated GitHub-hosted Windows runner.'
}
if ($BaselineVersion -ge $Version) { throw 'The reviewed package must have a strictly higher version.' }
$name = 'AymanBounaouj.Kezunor'
$family = 'AymanBounaouj.Kezunor_s2bdte1vsevj0'
if (Get-AppxPackage -Name $name) { throw 'Store smoke test requires a clean account.' }

$root = New-Item -ItemType Directory -Path (Join-Path $env:RUNNER_TEMP ('kezunor-msix-test-' + [guid]::NewGuid()))
$fixture = Join-Path $root.FullName 'candidate-signed.msix'
$fixtureBaseline = Join-Path $root.FullName 'baseline-signed.msix'
Copy-Item -LiteralPath $Package -Destination $fixture
Copy-Item -LiteralPath $Baseline -Destination $fixtureBaseline
$documents = Join-Path $Corpus 'documents'
$originals = @{}
Get-ChildItem -LiteralPath $Corpus -File -Recurse | ForEach-Object {
    $originals[$_.FullName] = (Get-FileHash -LiteralPath $_.FullName).Hash
}

function Install-ReviewPackage($path, $version) {
    Add-AppxPackage -Path $path
    $registered = Get-AppxPackage -Name $name
    if ($registered.PackageFamilyName -ne $family -or [version]$registered.Version -ne $version) {
        throw 'Windows registered an unexpected package identity or version.'
    }
}

function Remove-ReviewPackage {
    Get-AppxPackage -Name $name | ForEach-Object { Remove-AppxPackage -Package $_.PackageFullName }
    if (Get-AppxPackage -Name $name) { throw 'Package uninstall did not complete.' }
}

function Invoke-PackagedProbe($label, $command) {
    $receipt = Join-Path $root.FullName "$label.json"
    $processId = [PackageActivation]::Start("$family!Kezunor", ($command -f $receipt))
    $deadline = [DateTime]::UtcNow.AddSeconds(120)
    while (!(Test-Path -LiteralPath $receipt) -and [DateTime]::UtcNow -lt $deadline) {
        if (!(Get-Process -Id $processId -ErrorAction SilentlyContinue)) { break }
        Start-Sleep -Milliseconds 250
    }
    if (!(Test-Path -LiteralPath $receipt)) { throw "Installed package produced no $label receipt." }
    Get-Process -Id $processId -ErrorAction SilentlyContinue | Wait-Process -Timeout 15
    Get-Content -Raw -LiteralPath $receipt | ConvertFrom-Json
}

function Invoke-StateProbe($phase) {
    $result = Invoke-PackagedProbe $phase ('--filelocator-store-probe "' + $Corpus + '" "{0}" ' + $phase)
    if ($result.phase -ne $phase -or $result.distribution -ne 'store' -or !$result.scratch_clean) {
        throw "Invalid $phase receipt."
    }
    return $result
}

function Assert-StoreStorage {
    $state = Join-Path $env:LOCALAPPDATA "Packages/$family"
    python scripts/check_store_storage.py (Join-Path $state 'LocalCache') (Join-Path $state 'LocalState') (Join-Path $state 'TempState') (Join-Path $env:LOCALAPPDATA 'Kezunor.Packaged')
    if ($LASTEXITCODE) { throw 'Unexpected persistent Store data.' }
}

function Confirm-Coexistence($installer, $variant, $executable) {
    $installed = Join-Path $root.FullName $variant
    $instance = Start-Process -FilePath $installer -ArgumentList "/S /D=$installed" -Wait -PassThru -WindowStyle Hidden
    if ($instance.ExitCode -ne 0) { throw "$variant installation failed." }
    try {
        $program = Join-Path $installed $executable
        $receipt = Join-Path $root.FullName "$variant.json"
        $arguments = '--filelocator-desktop-smoke "' + $documents + '" "' + $receipt + '"'
        $launch = Start-Process -FilePath $program -ArgumentList $arguments -Wait -PassThru -WindowStyle Hidden
        $desktop = Get-Content -LiteralPath $receipt -Raw | ConvertFrom-Json
        if ($launch.ExitCode -ne 0 -or $desktop.matches -ne 5 -or $desktop.warnings -ne 0 -or $desktop.busy) {
            throw "$variant failed to search while the MSIX was installed."
        }
        $packaged = Get-AppxPackage -Name $name
        if ($packaged.PackageFamilyName -ne $family -or [version]$packaged.Version -ne $Version) {
            throw "$variant affected Store package registration."
        }
    } finally {
        $uninstaller = Join-Path $installed 'Uninstall.exe'
        $removal = Start-Process -FilePath $uninstaller -ArgumentList '/S' -Wait -PassThru -WindowStyle Hidden
        if ($removal.ExitCode -ne 0) { throw "$variant removal failed." }
        $deadline = [DateTime]::UtcNow.AddSeconds(15)
        while ((Test-Path -LiteralPath $uninstaller) -and [DateTime]::UtcNow -lt $deadline) {
            Start-Sleep -Milliseconds 200
        }
        if (Test-Path -LiteralPath $uninstaller) { throw "$variant removal did not finish." }
    }
    return $variant
}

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

$certificate = $null
$trusted = $null
$networkRule = $null
$networkEvidence = 'NOT RUN'
try {
    $certificate = New-SelfSignedCertificate -Type CodeSigningCert -Subject 'CN=B977AE43-FE47-4742-8947-CF28EAA3C5DA' -FriendlyName 'Ephemeral Kezunor package test' -CertStoreLocation 'Cert:\CurrentUser\My' -NotAfter (Get-Date).AddDays(1)
    $cer = Join-Path $root.FullName 'test.cer'
    Export-Certificate -Cert $certificate -FilePath $cer | Out-Null
    $trusted = Import-Certificate -FilePath $cer -CertStoreLocation 'Cert:\LocalMachine\TrustedPeople'
    foreach ($path in @($fixtureBaseline,$fixture)) {
        & $SignTool sign /fd SHA256 /sha1 $certificate.Thumbprint $path
        if ($LASTEXITCODE) { throw 'SignTool could not sign the isolated test copy.' }
        & $SignTool verify /pa $path
        if ($LASTEXITCODE) { throw 'The isolated test signature did not validate.' }
    }
    Install-ReviewPackage $fixtureBaseline $BaselineVersion
    $seed = Invoke-StateProbe 'seed'
    $export = Join-Path $Corpus 'retained-export.csv'
    $exportBefore = (Get-FileHash -LiteralPath $export).Hash

    Install-ReviewPackage $fixture $Version
    # Restrict only this candidate executable on the disposable test runner.
    # Its parser workers run from the same path. Test services and the host keep Internet access.
    $program = Join-Path (Get-AppxPackage -Name $name).InstallLocation 'Kezunor.exe'
    try {
        $profiles = @(Get-NetConnectionProfile | ForEach-Object {
            if ($_.NetworkCategory -eq 'DomainAuthenticated') { 'Domain' } else { $_.NetworkCategory.ToString() }
        } | Select-Object -Unique)
        if ($profiles.Count -and !(Get-NetFirewallProfile -PolicyStore ActiveStore -Name $profiles |
                                     Where-Object { $_.Enabled -ne 'True' })) {
            $networkRule = 'KezunorReview-' + [guid]::NewGuid().ToString()
            New-NetFirewallRule -Name $networkRule -DisplayName $networkRule -Program $program `
                -Direction Outbound -Action Block -Profile Any | Out-Null
            if (Get-NetFirewallRule -PolicyStore ActiveStore -Name $networkRule -ErrorAction SilentlyContinue |
                    Where-Object { $_.Enabled -eq 'True' -and $_.Action -eq 'Block' }) {
                $networkEvidence = 'OUTBOUND BLOCK ACTIVE'
            }
        }
    } catch {
        Write-Warning 'The isolated runner could not verify a candidate-specific outbound block.'
    }
    $retention = Invoke-StateProbe 'retained'
    Assert-StoreStorage
    $screen = Join-Path (Split-Path -Parent $Evidence) 'qt-store-preview.png'
    $result = Invoke-PackagedProbe 'qt' ('--filelocator-desktop-smoke "' + $documents + '" "{0}" --capture "' + $screen + '"')
    if ($result.backend -ne 'qt' -or $result.distribution -ne 'store' -or !$result.updates_managed -or
        @($result.cache_namespaces).Count -ne 0 -or $result.busy -or !$result.highlighting -or
        $result.warnings -ne 0 -or $result.matches -ne 5 -or
        ($result.methods -join ',') -ne 'document,pdf-text,pdf-text,spreadsheet,text' -or
        ($result.pages -join ',') -ne '1,178' -or !$result.bidi -or !$result.drag_and_drop -or
        !$result.keyboard -or !(Test-Path -LiteralPath $screen)) {
        throw "Installed Qt acceptance failed: $($result | ConvertTo-Json -Compress)"
    }
    $uiProcess = [PackageActivation]::Start("$family!Kezunor", '')
    try {
        $uia = & pwsh -NoProfile -File scripts/inspect_store_uia.ps1 -AppProcessId $uiProcess | ConvertFrom-Json
    } finally {
        $desktop = Get-Process -Id $uiProcess -ErrorAction SilentlyContinue
        if ($desktop -and $desktop.CloseMainWindow()) { $desktop | Wait-Process -Timeout 15 }
    }
    $ocr = Invoke-StateProbe 'ocr'
    Assert-StoreStorage
    $coexistence = @(
        Confirm-Coexistence $LegacyInstaller 'FileLocator' 'FileLocator.exe'
        Confirm-Coexistence $NativeInstaller 'Kezunor-installer' 'Kezunor.exe'
    )

    Remove-ReviewPackage
    Install-ReviewPackage $fixture $Version
    $reinstalled = Invoke-StateProbe 'reinstalled'
    Assert-StoreStorage
    Remove-ReviewPackage
    Assert-StoreStorage
    if ((Get-FileHash -LiteralPath $export).Hash -ne $exportBefore) {
        throw 'An external export changed during installed lifecycle testing.'
    }
    foreach ($entry in $originals.GetEnumerator()) {
        if ((Get-FileHash -LiteralPath $entry.Key).Hash -ne $entry.Value) {
            throw 'An original synthetic document changed.'
        }
    }
    [ordered]@{
        family=$family; test_signed=$true; publicly_trusted=$false; removed=$true
        baseline_version=$BaselineVersion.ToString(); upgraded_version=$Version.ToString()
        launch_checks=@($result); clean_install=$seed; retained=$retention; reinstalled=$reinstalled
        coexistence=$coexistence; external_files_preserved=$true; ocr=$ocr; ui_automation=$uia
        storage_privacy_passed=$retention.persistent_cache_blocked -and $retention.retired_cache_removed -and $reinstalled.persistent_cache_blocked
        packaged_executable_network_check=$networkEvidence
    } | ConvertTo-Json -Depth 8 | Set-Content -Encoding utf8 -Path $Evidence

    $kit = Join-Path ([Environment]::GetFolderPath('ProgramFilesX86')) 'Windows Kits/10/App Certification Kit/appcert.exe'
    $destination = Join-Path (Split-Path $Evidence) 'wack-summary.json'
    if (Test-Path -LiteralPath $kit) {
        $report = Join-Path $root.FullName 'wack.xml'
        & $kit reset
        if ($LASTEXITCODE) { throw 'Windows App Certification Kit could not reset.' }
        & $kit test -appxpackagepath $fixture -reportoutputpath $report
        $kitExitCode = $LASTEXITCODE
        if (Test-Path -LiteralPath $report) {
            python scripts/wack_release_gate.py summarize $report $destination $kitExitCode
            if ($LASTEXITCODE) { throw 'Windows certification report could not be read.' }
        } else {
            @{status='NO REPORT'; exit_code=$kitExitCode; checks=@()} |
                ConvertTo-Json | Set-Content -Encoding utf8 $destination
        }
    } else {
        @{status='NOT RUN'; checks=@()} | ConvertTo-Json | Set-Content -Encoding utf8 $destination
    }
} finally {
    if ($networkRule) { Remove-NetFirewallRule -Name $networkRule -ErrorAction SilentlyContinue }
    Get-AppxPackage -Name $name | ForEach-Object { Remove-AppxPackage -Package $_.PackageFullName -ErrorAction SilentlyContinue }
    if ($trusted) { Remove-Item -LiteralPath "Cert:\LocalMachine\TrustedPeople\$($trusted.Thumbprint)" -ErrorAction SilentlyContinue }
    if ($certificate) { Remove-Item -LiteralPath "Cert:\CurrentUser\My\$($certificate.Thumbprint)" -ErrorAction SilentlyContinue }
}
