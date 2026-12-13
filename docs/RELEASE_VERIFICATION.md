# Verify downloads

For Dossavio 0.4 Release Candidate 1, the expected tag is `v0.4.0-rc.1`, the Python build is `0.4.0rc1`, and native filenames begin with `Dossavio-0.4.0rc1-`. Verify provenance using the actual repository and workflow identity shown by the release attestation. Windows metadata is available on `Dossavio.exe`. The macOS plist records `DossavioPackageVersion` and `DossavioReleaseStatus`. The release record will carry the candidate commit and final checksums after the build is verified.

## Published FileLocator releases

FileLocator 0.3 Release Candidate 2 uses Git tag `v0.3.0-rc.2` and Python build `0.3.0rc2`. The release artifacts were built from protected main at commit `98343bc79dba7f37a70bd5ce2042d9c3167aa323`. [Published downloads](https://github.com/aymanbounaouj/FileLocator/releases/tag/v0.3.0-rc.2) · [SHA-256 manifest](https://github.com/aymanbounaouj/FileLocator/releases/download/v0.3.0-rc.2/SHA256SUMS.txt)

FileLocator 0.3 Release Candidate 1 uses Git tag `v0.3.0-rc.1` and Python build `0.3.0rc1`. The public manifest covers all platform and Python packages and their SBOMs. [Published downloads](https://github.com/aymanbounaouj/FileLocator/releases/tag/v0.3.0-rc.1) · [SHA-256 manifest](https://github.com/aymanbounaouj/FileLocator/releases/download/v0.3.0-rc.1/SHA256SUMS.txt)

Download the artifact and `SHA256SUMS.txt` from the same [official release](https://github.com/aymanbounaouj/FileLocator/releases). In PowerShell, run `Get-FileHash -Algorithm SHA256 -LiteralPath .\your-download.zip` and compare the complete hash. On Linux use `sha256sum --check SHA256SUMS.txt` with the listed downloads present. On macOS use `shasum -a 256 -c SHA256SUMS.txt`.

For a build with a GitHub provenance record, substitute the full release commit and the published filename in this command.

```text
gh attestation verify FILE -R aymanbounaouj/FileLocator --source-digest COMMIT --signer-workflow aymanbounaouj/FileLocator/.github/workflows/release-candidate.yml --deny-self-hosted-runners
```

For a native build’s CycloneDX attestation, add `--predicate-type https://cyclonedx.org/bom`. The candidate ships a separate SBOM per native platform, such as `SBOM-FileLocator-0.3.0rc2-windows-x86_64.cdx.json`. The SBOM describes direct runtime components and bundled Python distributions. Native packages include upstream notices for their component libraries.

On Windows, `(Get-Item -LiteralPath .\FileLocator.exe).VersionInfo` displays the product name, CompanyName, file and product versions, and legal copyright. Installed Apps displays Ayman Bounaouj in the Publisher field. These values are product metadata. Use Authenticode for publisher authentication.

On Windows, `Get-AuthenticodeSignature -LiteralPath .\FileLocator.exe` reports Windows signing status. A checksum establishes byte integrity. A GitHub attestation establishes build provenance. Authenticode identifies a Windows publisher when it has a trusted valid signature. Review [code signing policy](CODE_SIGNING.md) for the current status.

The macOS bundle uses `0.3.0` in its numeric version fields. Its `Contents/Info.plist` also carries `FileLocatorPackageVersion` (`0.3.0rc2`) and `FileLocatorReleaseStatus` (`Release Candidate 2`) alongside the display name and project copyright.
