# Code signing policy

Kezunor 0.4 RC1 Windows installer and portable executables are unsigned. SmartScreen warnings may appear. Microsoft documents how SmartScreen uses reputation for a file and, when applicable, its signer. A new signed binary can still receive a warning. [Microsoft SmartScreen guidance](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation) · [Microsoft code signing options](https://learn.microsoft.com/windows/apps/package-and-deploy/code-signing-options)

Future signing is restricted to reviewed Kezunor builds from an exact commit in the official repository. An authorized maintainer must confirm the source, checksums, CI, provenance and approval record before sending artifacts for a signature. Release verification must report the publisher, signature, and timestamp status for every signed executable. Kezunor has no approved signing publisher today.

## SignPath readiness

The public MIT repository, existing portable release, project description and published source can support an application. SignPath evaluates active maintenance, the released distribution form, licensing of all bundled components, team responsibility and signing policy visibility. FileLocator RC2 has a published installer and portable bundle. [Kezunor 0.4 RC1](https://github.com/aymanbounaouj/Kezunor/releases/tag/v0.4.0-rc.1) also has a published installer and portable bundle. The owner will need to confirm authorized roles, terms, documentation and eligibility with SignPath before applying. [SignPath Foundation](https://signpath.org/) · [Eligibility and conditions](https://signpath.org/terms)

Application facts for owner review are the public Kezunor repository, the project MIT license, third-party notices, the protected default branch, review gates, and the verified Windows installer and portable release. Approval and a trusted certificate are pending.
