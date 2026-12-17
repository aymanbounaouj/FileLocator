# Software updates

## Microsoft Store edition

Microsoft Store manages updates for the [Store edition](https://apps.microsoft.com/detail/9NXFVBZXWBR2). Check for updates in the Microsoft Store Library, or let the Store update the app according to your Windows settings. GitHub Stable and Preview checks apply to standalone editions. The Store listing currently offers Kezunor 0.4 RC2.

## Standalone editions

The Qt desktop checks for compatible releases while document search stays local. **Help → Check for updates** starts a manual check. **Settings → Updates** shows the installed version, release channel, the last successful check and the automatic check preference.

Stable shows newer final releases. Preview also considers newer alpha, beta and release candidates. For a matching release, open its official GitHub page to choose the listed package. Windows lists the installer first and the portable ZIP as an alternative when both are published. Search and app startup remain available without an internet connection. The Tk desktop offers a manual browser link from Help.

Automatic checks are off by default. You can opt in to a check at most once a day. Private sessions pause scheduled checks. You can defer a notification until the next day or skip reminders for that version and channel. A manual check can still show a skipped release.

## Architecture

- Identity lives in the product metadata module. Update discovery uses GitHub repository ID 1493157359 and validates the public record, expected owner and current URL. The repository slug can change without changing the pinned ID. The distribution filename prefix is a separate release format contract.
- The checker requests the public repository record and its release-list pages over certificate-verified HTTPS to api.github.com. It uses fixed ID-based routes and never follows redirects. Local code constructs the release and package URLs from the verified route, tag and expected filename. A different owner, forged URL, duplicate or substituted asset cannot become a browser destination.
- The release tag grammar accepts three numeric version components and optional SemVer-style alpha, beta or rc sequence numbers. The locked packaging library compares these with the installed Python version using the corresponding PEP 440 versions. Drafts, channel-inappropriate versions and versions at or below the installed version cannot become update offers.
- Platform matching uses the supported native package inventory: Windows x64, Ubuntu-compatible Linux x64, and macOS ARM64. The checker ignores incompatible assets and never runs a downloaded file. Exact asset names, uploaded state and positive bounded byte size must match. Other platforms can use the project releases and source instructions separately.
- The worker uses socket timeouts of up to seven seconds and a check budget of 20 seconds. Each response is limited to 2 MiB and no more than four pages of 30 releases are read. A truncated or overlong listing fails closed. The dialog can cancel, and a cancelled worker discards its results and skips later requests. OS DNS resolution or an in-progress socket operation may outlast the visible cancellation briefly. Rate-limit responses pause attempts locally based on bounded retry metadata.
- Qt owns views, scheduled consent and local preferences. A worker thread handles requests and parsing. A result queue updates the UI independently of search workers. Opt-in, channel, successful check time, last scheduled attempt, backoff and selected reminders are local settings. The service receives no preference or search data. [Privacy details](../PRIVACY.md)

## Threat model

| Threat | Control | Residual risk |
| --- | --- | --- |
| Spoofed repository, renamed slug reused by another repository | Pin the numeric repository ID and expected owner, validate GitHub's public record and build canonical URLs from its current slug. Reject redirects on the API connection. | A deliberate transfer to a different owner requires a policy update. GitHub account compromise and changes after validation remain possible. |
| Remote notes or API fields used for code, links, redirects or paths | Open only a computed GitHub release page after a user action. Notes are bounded plain text. Control-format characters are filtered. No asset downloads, script execution, path writes or external URLs are derived from release metadata. | GitHub and the browser control what happens after the user opens the official page. |
| Rollback, draft or accidental prerelease in Stable | Require a supported tag, explicit publish state, a matching channel flag and a strictly newer version. | The notification checker has no cryptographically signed release sequence or expiry yet. |
| Substituted or incompatible assets | Exact expected distribution filename, platform, uploaded state, size, and GitHub URL. Duplicate names cannot be offered. | Filename checks establish metadata consistency. They do not authenticate the publisher of a downloaded binary. |
| Oversized, malformed, slow or rate-limited responses | Bound pages, response bytes, note length, retries and socket time. Fail closed on transport or source validation errors. Keep calls off the UI thread. | Restricted networks can block direct HTTPS. The error is visible and the user can retry later. |
| Network use contrary to consent | No startup request by default. User opt-in governs scheduling, private mode stops scheduled work, and explicit action opens the browser. | A scheduled request already on the network can expose routine connection metadata before cancellation. |
| Future signing-key loss or forged publisher | The current feature only notifies and offers a public release page. No automatic installation or executable trust is inferred from a hash. | An unattended or one-click installer needs an independently reviewed trust design. |

## Trust requirements for future downloads

Before adding verified in-app downloads, establish a signed metadata format and trusted root keys provisioned with the application. Evaluate The Update Framework for expiring timestamp and snapshot metadata, signed target hashes and lengths, rollback protection, key rotation and recovery. Verify repository, commit, workflow and artifact digest when consuming GitHub provenance. Define platform signing and verification for eventual installation, an explicit confirmation step, safe staging, and a recovery path. Hashes verify byte integrity. Publisher authentication requires an independent trust anchor and a verified signature. No signing keys or signatures have been created by this work.

[GitHub Releases API](https://docs.github.com/en/rest/releases/releases) · [Python version rules](https://packaging.python.org/en/latest/specifications/version-specifiers/) · [TUF specification](https://theupdateframework.github.io/specification/latest/) · [GitHub artifact attestations](https://docs.github.com/en/actions/concepts/security/artifact-attestations)

## Live rename verification

Run the read-only probe with `python scripts/verify_update_discovery.py --expect-slug FileLocator` before rename. After an approved rename and before publishing a new release, run it with `--expect-slug` set to the approved live repository slug. It checks the resolved repository, the RC2 Preview offer and historical asset names on all supported platforms, and Stable channel exclusion. See the [protected migration plan](PROTECTED_MIGRATION.md).

The 20-second budget is applied between operations and by the UI. OS DNS and individual response operations can outlast the UI deadline. Cancellation suppresses the result, prevents further requests for that check, and leaves a single worker until the transport returns.

## Transition from FileLocator

The repository ID stays 1493157359. Published FileLocator assets keep their original names. Kezunor candidates use the Kezunor artifact prefix from 0.4.0rc1. A FileLocator update-only release must keep its prefix and verify the future transition. The published FileLocator RC1 and RC2 builds predate the checker. Their first upgrade is a manual download from the official release. The update draft's known preferences migrate once per profile. [Migration and rollback](MIGRATION.md)
