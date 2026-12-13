"""Product display, repository and native distribution identifiers."""

PRODUCT_NAME = "Dossavio"
LEGACY_PRODUCT_NAME = "FileLocator"
DISTRIBUTION_NAME = "dossavio-desktop"
LEGACY_DISTRIBUTION_NAME = "filelocator-desktop"
AUTHOR = "Ayman Bounaouj"
MAINTAINER = AUTHOR
DEVELOPER_PROFILE = "https://github.com/aymanbounaouj"
REPOSITORY_ID = 1493157359
REPOSITORY_OWNER = "aymanbounaouj"
# Keep the current remote route until an owner-approved rename is complete.
REPOSITORY_SLUG = "FileLocator"

# Native archive contracts are versioned independently of the display name.
RELEASE_ARTIFACT_PREFIX = "Dossavio"
LEGACY_RELEASE_ARTIFACT_PREFIX = "FileLocator"
RELEASE_ARTIFACT_PREFIXES = (("0.4.0rc1", RELEASE_ARTIFACT_PREFIX),)

# Retain these namespaces across future display-name changes.
CACHE_NAMESPACE = "Dossavio"
LEGACY_CACHE_NAMESPACE = "FileLocator"
UPDATE_SETTINGS_NAMESPACE = "Dossavio"
LEGACY_UPDATE_SETTINGS_NAMESPACE = "FileLocator"
ICON_PNG = "icon.png"
ICON_ICO = "icon.ico"
MACOS_BUNDLE_ID = "io.github.aymanbounaouj.dossavio"
PROJECT_URL = f"https://github.com/{REPOSITORY_OWNER}/{REPOSITORY_SLUG}"
LICENSE = "MIT"
COPYRIGHT = f"Copyright (c) 2026 {AUTHOR} and {LEGACY_PRODUCT_NAME} contributors"
QT_COPYRIGHT = "Qt Toolkit: Copyright (C) 2018 The Qt Company Ltd. and other contributors."
TAGLINE = "Private. Precise. Local."
FILE_DESCRIPTION = f"{PRODUCT_NAME} Desktop Document Search"
SETUP_DESCRIPTION = f"{FILE_DESCRIPTION} Setup"

__version__ = "0.4.0rc1"
RELEASE_VERSION, _, _candidate = __version__.partition("rc")
RELEASE_CANDIDATE = int(_candidate) if _candidate else None
DISPLAY_VERSION = ".".join(RELEASE_VERSION.split(".")[:2])
PRODUCT_DISPLAY = f"{PRODUCT_NAME} {DISPLAY_VERSION}"
GIT_TAG = f"v{RELEASE_VERSION}-rc.{RELEASE_CANDIDATE}" if RELEASE_CANDIDATE else f"v{RELEASE_VERSION}"
RELEASE_STATUS = f"Release Candidate {RELEASE_CANDIDATE}" if RELEASE_CANDIDATE else "Official Release"
RELEASE_TITLE = f"{PRODUCT_DISPLAY} — {RELEASE_STATUS}"
WINDOWS_VERSION = (*map(int, RELEASE_VERSION.split(".")), RELEASE_CANDIDATE or 0)
EXECUTABLE_NAME = f"{PRODUCT_NAME}.exe"
LEGACY_EXECUTABLE_NAME = f"{LEGACY_PRODUCT_NAME}.exe"


def windows_version_strings(filename, description):
    return {
        "ProductName": PRODUCT_NAME,
        "FileDescription": description,
        "CompanyName": AUTHOR,
        "Publisher": AUTHOR,
        "LegalCopyright": COPYRIGHT,
        "ProductVersion": __version__,
        "FileVersion": __version__,
        "OriginalFilename": filename,
    }


ABOUT_LINKS = {
    "repository": PROJECT_URL,
    "developer_profile": DEVELOPER_PROFILE,
    "third_party_notices": f"{PROJECT_URL}/blob/HEAD/THIRD_PARTY_NOTICES.md",
    "downloads": f"{PROJECT_URL}/releases",
    "report_security": f"{PROJECT_URL}/security",
}
