"""Official product identity and release metadata."""

PRODUCT_NAME = "FileLocator"
AUTHOR = "Ayman Bounaouj"
MAINTAINER = AUTHOR
DEVELOPER_PROFILE = "https://github.com/aymanbounaouj"
REPOSITORY_ID = 1493157359
REPOSITORY_OWNER = "aymanbounaouj"
REPOSITORY_SLUG = "FileLocator"
RELEASE_ARTIFACT_PREFIX = "FileLocator"
PROJECT_URL = f"https://github.com/{REPOSITORY_OWNER}/{REPOSITORY_SLUG}"
LICENSE = "MIT"
COPYRIGHT = f"Copyright (c) 2026 {AUTHOR} and {PRODUCT_NAME} contributors"
QT_COPYRIGHT = "Qt Toolkit: Copyright (C) 2018 The Qt Company Ltd. and other contributors."
TAGLINE = "Private. Precise. Local."
FILE_DESCRIPTION = f"{PRODUCT_NAME} Desktop Document Search"
SETUP_DESCRIPTION = f"{FILE_DESCRIPTION} Setup"

__version__ = "0.3.0rc2"
RELEASE_VERSION, _, _candidate = __version__.partition("rc")
RELEASE_CANDIDATE = int(_candidate) if _candidate else None
DISPLAY_VERSION = ".".join(RELEASE_VERSION.split(".")[:2])
PRODUCT_DISPLAY = f"{PRODUCT_NAME} {DISPLAY_VERSION}"
GIT_TAG = f"v{RELEASE_VERSION}-rc.{RELEASE_CANDIDATE}" if RELEASE_CANDIDATE else f"v{RELEASE_VERSION}"
RELEASE_STATUS = f"Release Candidate {RELEASE_CANDIDATE}" if RELEASE_CANDIDATE else "Official Release"
RELEASE_TITLE = f"{PRODUCT_DISPLAY} — {RELEASE_STATUS}"
WINDOWS_VERSION = (*map(int, RELEASE_VERSION.split(".")), RELEASE_CANDIDATE or 0)
EXECUTABLE_NAME = f"{PRODUCT_NAME}.exe"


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
