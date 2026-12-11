# Verify FileLocator downloads

Download the artifact and `SHA256SUMS.txt` from the same [official release](https://github.com/aymanbounaouj/FileLocator/releases). In PowerShell, run `Get-FileHash -Algorithm SHA256 -LiteralPath .\your-download.zip` and compare the complete hash. On Linux use `sha256sum --check SHA256SUMS.txt` with the listed downloads present. On macOS use `shasum -a 256 -c SHA256SUMS.txt`.

For a build with a GitHub provenance record, substitute the full release commit and the published filename in this command.

```text
gh attestation verify FILE -R aymanbounaouj/FileLocator --source-digest COMMIT --signer-workflow aymanbounaouj/FileLocator/.github/workflows/release-candidate.yml --deny-self-hosted-runners
```

For a native build’s CycloneDX attestation, add `--predicate-type https://cyclonedx.org/bom`. The SBOM describes direct runtime components and the bundled Python distributions. Native wheels retain upstream notices for their component libraries.

On Windows, `Get-AuthenticodeSignature -LiteralPath .\FileLocator.exe` reports Windows signing status. A checksum establishes byte integrity. A GitHub attestation establishes build provenance. Authenticode identifies a Windows publisher when it has a trusted valid signature. Review [code signing policy](CODE_SIGNING.md) for the current status.
