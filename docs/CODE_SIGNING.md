# Code signing policy

Kezunor 0.4 Release Candidate 1 has unsigned Windows installer and portable executables. The released files can be verified using the official GitHub checksums and provenance. The project currently has no trusted signing publisher. [Download and verification instructions](RELEASE_VERIFICATION.md)

## Windows messages

| Message or symptom | What to check |
| --- | --- |
| **Unknown publisher** in a User Account Control prompt | Check the executable's Authenticode status. The official RC1 installer and portable app return NotSigned. |
| **Windows protected your PC** or an unrecognized-app warning | SmartScreen considers the reputation of the exact file and, when signed, the publisher. A signed new binary may still require reputation to build. |
| **Smart App Control blocked an app** | Check Windows Security for the control that issued the message. Smart App Control evaluates application trust and may enforce a block under the device's policy. |
| **Threat detected** with a detection name | Treat it as a security incident. Keep the file quarantined under the device policy and record the detection name, release and checksum for private reporting. |
| **Signature invalid or hash mismatch** | Stop. Confirm the source, digest and publisher from the official release before using the file. |
| **Can't run on this PC** or a loader or architecture error | Check the supported Windows architecture and OS before retrying. See the installation guide. |

Do not turn off Windows security controls. The release verification establishes the unsigned status and official file identity. The warning reported by a user can only be attributed to a particular control with its exact message. [Microsoft SmartScreen guidance](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation) · [Microsoft Smart App Control guidance](https://learn.microsoft.com/en-us/windows/apps/develop/smart-app-control/code-signing-for-smart-app-control) · [Install](INSTALLATION.md) · [Private security reporting](../SECURITY.md)

## Microsoft Store and direct downloads

The Store review path uses MSIX. Microsoft signs approved Store packages through its distribution process. The Windows installer and portable launcher distributed separately through GitHub have their own Authenticode status. [MSIX candidate](MSIX.md)

## Future trusted signing

- Start with the official protected repository, approved exact source commit, passing CI, downloaded build artifacts, SHA-256 values and GitHub attestations.
- Restrict signing to first-party Kezunor executables and installer payloads accepted by the signing provider. Retain upstream DLL signatures and notices. Require the artifact definition to match expected files and metadata.
- Isolate the signing request from pull-request jobs and public build credentials. The owner authorizes signing roles and each exact release request. Keep private signing keys with the provider and require MFA for privileged GitHub and signing accounts.
- Verify the signed installer and executable independently on clean Windows. Check Authenticode status, expected publisher, certificate chain and trusted timestamp. Regenerate the manifest, SBOM and attestations for the final bytes and verify installation, upgrade, rollback and the reported Windows warning behavior.
- Give any changed distribution bytes a new versioned prerelease. Preserve every historical binary and release digest.

SignPath Foundation offers free signing to projects it accepts. Kezunor has a public MIT repository, published Windows packages, ongoing development, license notices, an installation and uninstall path, and a privacy policy. Eligibility still depends on provider review of bundled components, repository ownership, roles, MFA, artifact rules and its terms. A Foundation certificate would identify the Foundation as publisher. [SignPath Foundation terms](https://signpath.org/terms) · [Privacy](../PRIVACY.md) · [Third-party notices](../THIRD_PARTY_NOTICES.md)

Microsoft documents free Partner Center onboarding. Identity and account eligibility, package certification and the Store-specific release path would still need independent owner approval and testing. [Partner Center enrollment](https://learn.microsoft.com/en-us/windows/apps/publish/partner-center/open-a-developer-account?tabs=individual) · [Store certification](https://learn.microsoft.com/en-us/windows/apps/publish/faq/get-your-app-certified)
