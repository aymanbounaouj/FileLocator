[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Artifact,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ExpectedSha256,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-fA-F]{40}$')][string]$ApprovedSignerThumbprint,
    [Parameter(Mandatory)][ValidateNotNullOrEmpty()][string]$ApprovedSignerSubject,
    [Parameter(Mandatory)][string]$SignTool
)
$ErrorActionPreference = 'Stop'
$file = Get-Item -LiteralPath $Artifact
if ($file.PSIsContainer -or $file.Extension -ine '.exe') { throw 'Expected an approved Windows executable.' }
if ((Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash -ine $ExpectedSha256) {
    throw 'Executable bytes differ from the reviewed signing receipt.'
}
$signature = Get-AuthenticodeSignature -LiteralPath $file.FullName
if ($signature.Status -ne 'Valid' -or $signature.SignatureType -ne 'Authenticode' -or -not $signature.SignerCertificate) {
    throw "Authenticode gate rejected $($file.Name): $($signature.Status)."
}
if ($signature.SignerCertificate.Thumbprint -ine $ApprovedSignerThumbprint -or
    $signature.SignerCertificate.Subject -cne $ApprovedSignerSubject) {
    throw 'The signing certificate does not match the approved publisher.'
}
if (-not $signature.TimeStamperCertificate) { throw 'A trusted timestamp is required.' }
$tool = Get-Item -LiteralPath $SignTool
if ($tool.PSIsContainer -or $tool.Name -ine 'signtool.exe') { throw 'Use the verified Windows SDK SignTool.' }
$toolSignature = Get-AuthenticodeSignature -LiteralPath $tool.FullName
$microsoftSigner = $toolSignature.SignerCertificate
if ($toolSignature.Status -ne 'Valid' -or -not $microsoftSigner -or
    $microsoftSigner.GetNameInfo([System.Security.Cryptography.X509Certificates.X509NameType]::SimpleName, $false) -cne 'Microsoft Corporation') {
    throw 'Use a Windows SDK SignTool executable with a valid Microsoft signature.'
}
& $tool.FullName verify /pa /all /tw /v $file.FullName
if ($LASTEXITCODE -ne 0) { throw "SignTool trust and timestamp verification exited $LASTEXITCODE." }
