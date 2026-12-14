# Kezunor Windows RC2 readiness

The intended next signing-enabled Preview candidate is Kezunor 0.4 Release Candidate 2, tag v0.4.0-rc.2, Python version 0.4.0rc2. Select the version and full source SHA only after the protected signing path and publisher have been approved. Public RC1 remains the rollback reference.

## Build and signing gates

1. Install the reviewed release lock and supported compiler in a clean GitHub-hosted Windows job. Build the portable launcher. Export the NSIS-generated uninstaller for signing before final setup assembly.
2. Use scripts/build_installer.py with --export-uninstaller to produce Uninstall.exe from the reviewed payload. Upload a bounded inner artifact containing exactly Kezunor.exe and Uninstall.exe. Produce trusted build attestations for both. The approved protected-main SHA, post-merge CI and CodeQL, workflow run ID, GitHub artifact ID and digest must all match before a signing request.
3. Use scripts/verify_signing_input.py to verify the download and both attestations. A production signing job must use the approved GitHub.com trusted-build policy, an approved environment restricted to main, and a dedicated signing secret. Pull requests and self-hosted runners have no production-signing access. The maintainer approves each exact digest and artifact ID. Keep setup and inner approval records distinct.
4. After the provider returns signed bytes, verify the launcher and uninstaller with scripts/verify_signed_executable.ps1. Get the exact certificate subject and thumbprint from the independently verified provider receipt. Run Windows SDK SignTool verification and require a trusted timestamp. Preserve the original upstream signatures on dependency DLLs.
5. Build the portable ZIP with the exact signed launcher. Compile setup with --signed-uninstaller, --signing-receipt, --receipt-sha256 and --signtool. The receipt records source, version, portable_sha256, publisher, thumbprint and executables keyed by Kezunor.exe and Uninstall.exe with their SHA-256 values. The receipt digest must come from the approved handoff. The compiler checks both signatures before embedding the payload and preserves the identical signed launcher for the FileLocator alias. Stage setup for its own vetted signing request using the setup phase. The provider round trip and signed installer lifecycle remain pending.
6. Independently verify the packaged installer, portable launcher and installed uninstaller on a clean Windows start. Check signatures, trusted chain, publisher, timestamp and approved digests. Record actual SmartScreen behavior with protections enabled.
7. Generate SHA256SUMS and the platform CycloneDX SBOMs from final output bytes. Pass each exact native package to scripts/release_sbom.py with --artifact. Attest final bytes with GitHub build provenance and bind the attestations to the final SBOM predicates. Re-download the candidate outputs and verify every relationship, credential scan, notice and digest before owner review.

The SBOM graph resolves active PyPI runtime requirements and explicitly models known native links. The document marks incompleteness for upstream embedded or OS dependencies that have no verified relationship data. Use upstream SBOMs and platform package inventories to close those gaps before making broader completeness claims.

## Clean Windows lifecycle

Run the portable and installer smoke tests on a fresh disposable Windows account with no FileLocator or Kezunor registration. Use the exact source and signed candidate files. Test clean install, repair, uninstall and reinstall. Repeat upgrade and rollback with the SHA-256-pinned FileLocator 0.3 RC2 and Kezunor 0.4 RC1 installers. After installing, check the publisher and signatures for both launchers and executable alias, preserve the generated user's cache, configuration and documents, and verify long-document page coordinates. Compare all preserved bytes independently.

Use a fresh browser download when observing SmartScreen. Keep default OS protections and record the actual decision, publisher and Windows build. A hosted smoke result and an interactive SmartScreen assessment are individual pieces of evidence.

The provider policy, credentials, certificate and actual signed release workflow remain pending. The readiness branch contains no production signing dispatch, secret or version bump.

[SignPath GitHub integration](https://docs.signpath.io/trusted-build-systems/github) · [NSIS external uninstaller signing](https://nsis.sourceforge.io/Signing_an_Uninstaller_externally) · [CycloneDX dependency compositions](https://cyclonedx.org/use-cases/compositions-dependencies/)
