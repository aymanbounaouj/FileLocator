# Verify a release or candidate

Kezunor 0.4 RC1 uses `0.4.0rc1` and the proposed tag `v0.4.0-rc.1`. For an unpublished candidate, obtain the artifact and manifest from its exact GitHub Actions run. Verify the source SHA, signer workflow, per-platform SBOM and complete SHA-256 digest. Inspect `Kezunor.exe` or the corresponding native bundle metadata. The following historical verification references continue to apply to FileLocator packages.

FileLocator 0.3 Release Candidate 2 uses Git tag `v0.3.0-rc.2` and Python build `0.3.0rc2`. The release artifacts were built from protected main at commit `98343bc79dba7f37a70bd5ce2042d9c3167aa323`. [Published downloads](https://github.com/aymanbounaouj/Kezunor/releases/tag/v0.3.0-rc.2) · [SHA-256 manifest](https://github.com/aymanbounaouj/Kezunor/releases/download/v0.3.0-rc.2/SHA256SUMS.txt)

FileLocator 0.3 Release Candidate 1 uses Git tag `v0.3.0-rc.1` and Python build `0.3.0rc1`. The public manifest covers all platform and Python packages and their SBOMs. [Published downloads](https://github.com/aymanbounaouj/Kezunor/releases/tag/v0.3.0-rc.1) · [SHA-256 manifest](https://github.com/aymanbounaouj/Kezunor/releases/download/v0.3.0-rc.1/SHA256SUMS.txt)

For Kezunor 0.4 Release Candidate 1, check `v0.4.0-rc.1`, Python version `0.4.0rc1` and the exact protected-main source linked from its release. Verify the issuer workflow, commit, and SBOM using GitHub artifact attestations before relying on the build provenance.

Download the artifact and `SHA256SUMS.txt` from the same [official release](https://github.com/aymanbounaouj/Kezunor/releases). In PowerShell, run `Get-FileHash -Algorithm SHA256 -LiteralPath .\your-download.zip` and compare the complete hash. On Linux use `sha256sum --check SHA256SUMS.txt` with the listed downloads present. On macOS use `shasum -a 256 -c SHA256SUMS.txt`.

For a build with a GitHub provenance record, substitute the full release commit and the published filename in this command.

```text
gh attestation verify FILE -R aymanbounaouj/FileLocator --source-digest COMMIT --signer-workflow aymanbounaouj/FileLocator/.github/workflows/release-candidate.yml --deny-self-hosted-runners
```

For a native build’s CycloneDX attestation, add `--predicate-type https://cyclonedx.org/bom`. The candidate ships a separate SBOM per native platform, such as `SBOM-FileLocator-0.3.0rc2-windows-x86_64.cdx.json`. The SBOM describes direct runtime components and bundled Python distributions. Native packages include upstream notices for their component libraries.

On Windows, `(Get-Item -LiteralPath .\FileLocator.exe).VersionInfo` displays the product name, CompanyName, file and product versions, and legal copyright. Installed Apps displays Ayman Bounaouj in the Publisher field. These values are product metadata. Use Authenticode for publisher authentication.

On Windows, `Get-AuthenticodeSignature -LiteralPath .\FileLocator.exe` reports Windows signing status. A checksum establishes byte integrity. A GitHub attestation establishes build provenance. Authenticode identifies a Windows publisher when it has a trusted valid signature. Review [code signing policy](CODE_SIGNING.md) for the current status.

The macOS bundle uses `0.3.0` in its numeric version fields. Its `Contents/Info.plist` also carries `FileLocatorPackageVersion` (`0.3.0rc2`) and `FileLocatorReleaseStatus` (`Release Candidate 2`) alongside the display name and project copyright.
