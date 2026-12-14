# Kezunor privacy

Kezunor searches folders and files on your device. Search, preview, local OCR, and the optional cache have no Kezunor service, account, telemetry, advertising, or crash-report upload. Official links open in your browser only when you select them. Opening a source passes it to your operating system’s associated app, whose behavior depends on that app. A folder synchronized by another program may be copied by that program.

Queries, selected paths, extracted text, and results live in the current session by default. Settings shows whether the optional cache is enabled, its location, and the disk size of the database and sidecars. If you consent to caching, Kezunor stores source paths, content hashes, and unencrypted extracted text on the device. New Unix cache files use owner-only permissions. Windows uses your profile directory and its inherited access controls. OCR searches bypass the persistent cache.

Private session disables cache access. Reset session clears application-owned query, path, filter, preview, and results and cancels work in progress. In the installer and portable editions, Clear cache removes the current and recognized legacy cache and disables caching. The upgrade can reuse your existing FileLocator cache in place after renewed consent. The Microsoft Store candidate uses a separate cache and never opens or deletes those desktop caches. In the Qt desktop, Clear local app data also resets the session and current update preferences. A migration marker prevents importing old preferences again. Legacy preferences remain available to the legacy app during rollback. Existing exports and original documents stay with you. Reports may include private text even when file paths are reduced to file names. Clipboard history is managed by your operating system.

Complex parsing and OCR use temporary local files. Normal completion, cancellation and coordinated shutdown run cleanup. A crash or loss of power can leave scratch files. Kezunor cannot guarantee forensic erasure or control filesystem blocks, paging, snapshots, backups, synchronized folders, or other apps.

Avoid attaching private documents, search reports, paths, or unredacted screenshots to public issues. Use the project’s [private vulnerability reporting channel](https://github.com/aymanbounaouj/Kezunor/security) for security concerns.


## Software update checks

Local search, preview and OCR work offline. In the installer and portable editions, the Qt desktop contacts GitHub when you select **Check for updates** or explicitly enable automatic checks in **Settings → Updates**. Automatic checks are off by default and pause during private sessions. A manual check in a private session leaves the saved last-check time intact. The Microsoft Store candidate relies on the Store for updates and makes no GitHub update requests.

GitHub receives ordinary connection data such as your IP address, request time, a generic update-check label and the requested public repository routes. Requests carry no login, search query, file name, local path, document content, cache data, installed version, platform or machine identifier. Channel, opt-in, timing, snooze and skip preferences stay on this device. The dialog opens GitHub in your default browser only when you choose to open the release. The browser applies its own connection and cookie settings. [Update design and trust boundaries](docs/UPDATE_SYSTEM.md)
