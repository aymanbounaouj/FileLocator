# Move from FileLocator to Kezunor

Kezunor 0.4 Release Candidate 1 uses Python version `0.4.0rc1` and candidate tag `v0.4.0-rc.1`. Published FileLocator builds require a manual first upgrade. Use the official [downloads](DOWNLOAD.md) and verify the SHA-256 manifest before running setup.

## Windows installation

Close FileLocator. Run the Kezunor x64 setup and keep the registered installation path. Open Kezunor from the Start menu and confirm the name, release status and technical build in **Help → About**. The installer keeps one per-user Installed Apps entry. The old executable filename remains available as a shortcut target in upgraded installations. Keep original documents and exported reports where they are.

For portable use, extract the new archive into a separate empty folder. Start `Kezunor.exe` beside its bundled runtime. Keep the previous portable package until you have verified your usual searches. On Linux x64 run `Kezunor/Kezunor` in the extracted package. On macOS ARM64 open `Kezunor.app`.

## Local data and preferences

- The cache remains opt-in. An existing FileLocator cache is reused in place when there is no Kezunor cache. Fresh profiles use the Kezunor data directory. Both versions can reuse a shared legacy database without duplicating extracted content. If both databases exist, Kezunor prefers its own.
- Clear cache removes extracted records from both recognized stores. It leaves source files and exports in place.
- The unpublished update checker stored channel, consent, check timing, reminders and skipped versions in the FileLocator Qt namespace. Kezunor copies recognized values once, preserves existing Kezunor choices and leaves legacy preferences available for rollback. Clearing current preferences prevents another import.
- Search history, selected paths, filters, theme, language and private-session state were session-only in FileLocator and remain session-only. Kezunor never imports query, path or document data as a preference.
- The legacy `filelocator` and `filelocator-gui` commands remain aliases. Use isolated environments for the two historical Python distributions. They share the legacy implementation package. Installing both in one environment can make upgrades and removals ambiguous.

## Rollback

For Windows setup, close Kezunor and uninstall it from Installed Apps. Reinstall the verified historical FileLocator package. Choose an empty installation directory if the old folder still contains unrelated files. The installer leaves exported reports, original files and optional local cache data in place. If you started with the portable build, close Kezunor and relaunch the original portable copy. Restore any backed-up local data only while both versions are closed.

## Compatibility identifiers

| Identifier | Reason |
| --- | --- |
| `filelocator` implementation package, legacy CLI and GUI commands, parser and smoke flags, environment variables and scratch prefixes | Existing integration and frozen-launcher compatibility. The canonical CLI is `kezunor`. |
| Windows `Software\FileLocator` registration, old shortcut targets and `FileLocator.exe` alias installed on upgrade | In-place upgrade and a single uninstall record. Clean installs use a Kezunor folder and executable. |
| Legacy cache and Qt Updates namespaces | Continued local access or rollback without copying extracted text. |
| `FileLocator CI gate` | Existing protected check context. Both the workflow and the ruleset must agree. |
| Previous downloads, tags, source links, screenshots and verification logs | Historical release evidence. Original filenames and hashes remain valid. |
| FileLocator contributors in MIT attribution | Preserve the original license and copyright notices. |
