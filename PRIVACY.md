# FileLocator privacy

FileLocator searches folders and files on your device. Search, preview, local OCR, and the optional cache have no FileLocator service, account, telemetry, advertising, or crash-report upload. Official links open in your browser only when you select them. Opening a source passes it to your operating system’s associated app, whose behavior depends on that app. A folder synchronized by another program may be copied by that program.

Queries, selected paths, extracted text, and results live in the current session by default. Settings shows whether the optional cache is enabled, its location, and the disk size of the database and sidecars. If you consent to caching, FileLocator stores source paths, content hashes, and unencrypted extracted text on the device. New Unix cache files use owner-only permissions. Windows uses your profile directory and its inherited access controls. OCR searches bypass the persistent cache.

Private session disables cache access. Reset session clears application-owned query, path, filter, preview, and results and cancels work in progress. Clear cache removes extracted data from the application’s database and disables caching. Clear local app data also resets the session. Existing exports and original documents stay with you. Reports may include private text even when file paths are reduced to file names. Clipboard history is managed by your operating system.

Complex parsing and OCR use temporary local files. Normal completion, cancellation and coordinated shutdown run cleanup. A crash or loss of power can leave scratch files. FileLocator cannot guarantee forensic erasure or control filesystem blocks, paging, snapshots, backups, synchronized folders, or other apps.

Avoid attaching private documents, search reports, paths, or unredacted screenshots to public issues. Use the project’s [private vulnerability reporting channel](https://github.com/aymanbounaouj/FileLocator/security) for security concerns.
