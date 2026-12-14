"""Installed-package checks for synthetic release fixtures."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import tempfile

from .cache import cache_size, default_cache_path
from .distribution import PACKAGE_CACHE_NAMESPACE, distribution_channel
from .engine import SearchOptions, export, search
from .ocr import LANGUAGE_CODES, OCR, diagnose


PROBE_FLAG = "--filelocator-store-probe"
FIXTURE_MARKER = "Kezunor isolated review corpus\n"
PHRASES = {"eng": "LOCAL SEARCH", "fra": "ÉCOLE NATIONALE", "ara": "البحث المحلي"}
STATE_KEY = "review/upgrade_fixture"


def _state(directory, phase):
    from .qt_updates import _settings_for

    settings = _settings_for(PACKAGE_CACHE_NAMESPACE)
    retained = settings.value(STATE_KEY) == FIXTURE_MARKER
    cache_present = bool(cache_size())
    result = search(directory / "documents", "portable marker",
                    options=SearchOptions(cache_path=default_cache_path()))
    if result.issues or result.cancelled or result.truncated or len(result.hits) != 5:
        raise ValueError("Unexpected installed document or cache result")
    if phase == "seed":
        if retained or cache_present:
            raise ValueError("The initial package profile is not clean")
        settings.setValue(STATE_KEY, FIXTURE_MARKER)
        settings.sync()
        if settings.status() != settings.Status.NoError:
            raise ValueError("Packaged settings could not be written")
        export(result, directory / "retained-export.csv", redact_paths=True, fields=("path", "location", "matched"))
    elif phase == "retained" and (not retained or not cache_present or result.cache_hits != 5):
        raise ValueError("The installed upgrade did not preserve packaged settings and cache hits")
    return {"settings_present_before": retained, "cache_present_before": cache_present,
            "cache_hits": result.cache_hits, "matches": len(result.hits)}


def _ocr(directory):
    source = directory / "ocr"
    cases = [(lang, kind, source / f"sample-{lang}.{kind}")
             for lang in LANGUAGE_CODES for kind in ("png", "pdf")]
    before = {path: sha256(path.read_bytes()).digest() for _, _, path in cases}
    detected = diagnose()
    _, tesseract, available, languages = detected["tesseract"]
    _, poppler, pdf_available, _ = detected["pdftoppm"]
    results = []
    for lang, kind, path in cases:
        if not available or lang not in languages or (kind == "pdf" and not pdf_available):
            results.append({"language": lang, "format": kind, "status": "NOT RUN"})
            continue
        report = search(path, PHRASES[lang], options=SearchOptions(ocr=OCR(lang)))
        if (report.issues or report.cancelled or report.truncated or len(report.hits) != 1
                or report.hits[0].method != "ocr" or report.hits[0].page != (1 if kind == "pdf" else None)):
            raise ValueError(f"Unexpected installed OCR result for {lang} {kind}")
        results.append({"language": lang, "format": kind, "status": "PASS"})

    cancelled = None
    if available and "eng" in languages:
        notified = False

        def on_ocr(*_):
            nonlocal notified
            notified = True

        report = search(source / "sample-eng.png", PHRASES["eng"], cancelled=lambda: notified,
                        options=SearchOptions(ocr=OCR("eng")), ocr_progress=on_ocr)
        cancelled = notified and report.cancelled and not report.hits
        if not cancelled:
            raise ValueError("Installed OCR cancellation did not end the search")

    with TemporaryDirectory(prefix="ocr-no-tools-") as empty_path:
        saved = os.environ.get("PATH")
        try:
            os.environ["PATH"] = empty_path
            absent = search(source / "sample-eng.png", PHRASES["eng"], options=SearchOptions(ocr=OCR("eng")))
        finally:
            if saved is None:
                os.environ.pop("PATH", None)
            else:
                os.environ["PATH"] = saved

    missing = bool(absent.issues) and not absent.hits and not absent.cancelled and any(
        "needs tesseract on PATH" in issue.message for issue in absent.issues)
    if not missing or any(sha256(path.read_bytes()).digest() != original for path, original in before.items()):
        raise ValueError("Installed OCR missing-dependency or source integrity check failed")
    return {"tesseract": tesseract, "poppler": poppler, "cases": results, "cancelled": cancelled,
            "missing_dependency_reported": missing, "sources_unchanged": True}


def read_probe(directory, receipt, phase):
    if not getattr(sys, "frozen", False) or distribution_channel() != "store":
        return 2
    directory = Path(directory)
    if (directory / "synthetic-review-marker.txt").read_text(encoding="ascii") != FIXTURE_MARKER:
        return 2
    with TemporaryDirectory(prefix="kezunor-store-review-") as scratch:
        previous = tempfile.tempdir
        try:
            tempfile.tempdir = scratch
            result = _ocr(directory) if phase == "ocr" else _state(directory, phase)
            if any(Path(scratch).iterdir()):
                raise ValueError("Packaged test left parser or OCR scratch files")
        finally:
            tempfile.tempdir = previous
    with Path(receipt).open("x", encoding="utf-8") as stream:
        json.dump({"phase": phase, "distribution": distribution_channel(), "scratch_clean": True, **result}, stream)
    return 0
