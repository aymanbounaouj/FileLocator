# Microsoft Store candidate

Kezunor 0.4 Release Candidate 2 uses application version 0.4.0rc2. The review MSIX uses package version 1.0.4.0, with the fourth field reserved for Microsoft. Advance the Store package version independently for future accepted builds. This number does not change the application release status.

| Partner Center field | Owner-provided value |
| --- | --- |
| Product name and publisher display | Kezunor by Ayman Bounaouj |
| Package name | AymanBounaouj.Kezunor |
| Publisher | CN=B977AE43-FE47-4742-8947-CF28EAA3C5DA |
| Package family | AymanBounaouj.Kezunor_s2bdte1vsevj0 |
| Store ID | 9NXFVBZXWBR2 |
| Architecture and price | x64, free |

## Build and review

Use Windows SDK MakeAppx with the frozen Windows portable artifact from the same clean commit. The manifest targets Windows 10 version 2004 and later desktop systems on x64. The Store-only fallback review package includes Python and Tk. The GitHub editions use Qt. The fallback requires successful Arabic rendering and accessibility verification before Store submission. The Store build retains the compiled python-docx templates and omits an expanded authoring tree that uses OPC names reserved by MakeAppx. It declares runFullTrust for the existing Win32 desktop process, user-selected local paths, and contained parser subprocesses. It does not request broadFileSystemAccess or add a background update service.

The review workflow verifies the manifest, allowed payload, block hashes, licenses and SHA-256 manifest. It can create a signed test copy in an isolated Windows runner. The review artifact stays unsigned until Microsoft applies Store signing. The separation lets the same application release ship independently through the existing unsigned GitHub installer and portable ZIP.

## Updates, migration and recovery

Windows package identity governs updates. The Store package uses the Microsoft Store update flow, and the app's GitHub update checks are disabled in that package. The installer and portable app retain repository-ID-based Stable and Preview checks.

The package uses a separate app-data namespace for optional caching. It retains the packaged display language and theme. It does not copy the FileLocator or Kezunor cache, uninstall an existing edition, or require the user to move original documents and exports. Caching stays off unless enabled. Use the file chooser or drag and drop to open the same documents from either edition. Treat application data under the package as separate and potentially removed at uninstall. Keep original documents and exports in folders under your control. Store rollback is governed by Microsoft distribution and available versions. The existing GitHub installer and portable archives remain the documented independent recovery options.

The package installs into a read-only Windows-managed directory. Keep OCR optional and local. External Tesseract availability depends on the Windows environment and PATH. Use the normal OCR setup instructions and record recognition and subprocess behavior on each tested configuration.

## Qt licensing and Store fallback

The Store controls the integrity of its installed package. The Qt review route remains under license review and the Tk fallback build excludes Qt and its bindings. Before Store submission, verify the method by which recipients can use a modified, interface-compatible Qt build, review corresponding-source availability and document the installation procedure under the applicable LGPL terms. The repository's [Qt distribution guide](QT_DISTRIBUTION.md) covers the native archive and lists the component licenses and source references. [GNU LGPLv3](https://www.gnu.org/licenses/lgpl-3.0.html)

## Publication

The Store entry remains pending. Use the reviewed unsigned artifact only after checking the exact identity on the Product identity page in Partner Center. Begin with an eligible private audience or package flight if the dashboard offers one. Require fresh installed compatibility, owner approval and Microsoft certification before describing the listing as available. Store signing does not confer trust on the separate unsigned GitHub executables.

[Microsoft package requirements](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/app-package-requirements) · [Store readiness](https://learn.microsoft.com/en-us/windows/apps/publish/store-readiness-checklist) · [Packaged desktop behavior](https://learn.microsoft.com/en-us/windows/uwp/porting/desktop-to-uwp-behind-the-scenes) · [Existing installation and rollback](INSTALLATION.md)

## Windows certification preflight

The workflow runs the Windows App Certification Kit on an installed, temporarily signed copy on a disposable Windows runner. It verifies the full report, including package type, identity, version, kit exit code and per-test status. For a Desktop Bridge (Centennial) report, Microsoft lists Blocked executables as an optional S-mode compatibility test. A finding in this test remains visible in the sanitized result. Every failing required check, an incomplete report, and an unexpected optional finding still block preflight acceptance. Microsoft determines certification when an owner-approved submission is made. [Microsoft's Desktop Bridge test policy](https://learn.microsoft.com/en-us/windows/uwp/debug-test-perf/windows-desktop-bridge-app-tests#42-blocked-executables)

PDF and Office parsing starts the installed Kezunor executable as a bounded worker. Tk, Qt, CPython and the freezer bootloader also contain process or shell imports. Shell associations and browser links run only when selected by the user. Optional image OCR uses Tesseract with the requested language installed. Optional scanned-PDF OCR also requires Poppler's pdftoppm. Kezunor launches the discovered local executable with argument arrays when the user enables OCR. It has no tool installer. Users in S mode or a restricted enterprise environment may be unable to run independently installed OCR tools. Native text search remains available. Disclose these conditions in the Store description and certification notes. [Store policy on non-integrated software](https://learn.microsoft.com/windows/apps/publish/store-policies#102-security)

The lifecycle job installs a lower-version fixture, upgrades it in place to the reviewed package, exercises the packaged application, then uninstalls and reinstalls it. It uses only synthetic documents and leaves the fixture package and test signature on the disposable runner. This is local Windows package lifecycle evidence. Verification of delivery and updating through Microsoft Store requires a private audience or published listing.

MakeAppx uses its own ZIP entry timestamps. Two same-input packing runs were verified to produce the same member order and bytes, including the manifest and block map, and different archive digests. Verify the actual release candidate using its exact checksum and build provenance. Microsoft signs the Store-delivered bytes separately.
