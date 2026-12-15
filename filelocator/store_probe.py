"""Installed-package checks for synthetic release fixtures."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import tempfile

from .cache import ExtractionCache, SessionCache, remove_retired_store_cache
from .distribution import distribution_channel
from .engine import SearchOptions, export, is_link, require_local_path, search
from .ocr import LANGUAGE_CODES, OCR, diagnose
from .states import issue_state


PROBE_FLAG = "--filelocator-store-probe"
FIXTURE_MARKER = "Kezunor isolated review corpus\n"
PHRASES = {"eng": "LOCAL SEARCH", "fra": "ÉCOLE NATIONALE", "ara": "البحث المحلي"}


# Exact test fixtures from the signed MSYS2 UCRT64 packages. Normal OCR never reads this input.
OCR_FIXTURE_HASHES = {
    "bin/tesseract.exe": "f66212cd3ed02533bfa584b468c5daf1eaeb76d41e81ced7b9e77788575d4a57",
    "bin/pdftoppm.exe": "116965deba7432b4dd3c28f60d094faae83b034c9691a6d32ad988bcb3bb3b64",
    "share/tessdata/eng.traineddata": "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2",
    "share/tessdata/fra.traineddata": "ced037562e8c80c13122dece28dd477d399af80911a28791a66a63ac1e3445ca",
    "share/tessdata/ara.traineddata": "e3206d3dc87fd50c24a0fb9f01838615911d25168f4e64415244b67d2bb3e729",
}


def _fixture_ocr(directory):
    selector = directory / "ocr-test-toolchain.txt"
    if not selector.exists():
        return _ocr(directory)
    with selector.open(encoding="utf-8-sig") as stream:
        toolchain = Path(stream.read(512).strip())
    if not toolchain.is_absolute():
        raise ValueError("The OCR fixture toolchain must be an absolute local path")
    require_local_path(toolchain)
    for relative, expected in OCR_FIXTURE_HASHES.items():
        candidate = toolchain / relative
        if any(is_link(part) for part in (candidate, *candidate.parents)) or not candidate.is_file():
            raise ValueError("The reviewed OCR fixture is unavailable")
        digest = sha256()
        with candidate.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024**2), b""):
                digest.update(chunk)
        if digest.hexdigest() != expected:
            raise ValueError(f"The reviewed OCR fixture digest changed for {relative}")
    environment = {"PATH": os.pathsep.join((str(toolchain / "bin"), str(Path(os.environ["SystemRoot"]) / "System32"))),
                   "TESSDATA_PREFIX": str(toolchain / "share/tessdata")}
    previous = {name: os.environ.get(name) for name in environment}
    try:
        os.environ.update(environment)
        return _ocr(directory)
    finally:
        for name, value in previous.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


def _state(directory, phase):
    from .store_preferences import load_preferences, preferences_path, save_preferences

    retained = load_preferences() == ("fr", "dark")
    retired = preferences_path().with_name("extractions.sqlite3")
    removed, cleanup_failed = remove_retired_store_cache()
    if cleanup_failed:
        raise ValueError("Could not remove retired Store cache")
    try:
        ExtractionCache(retired)
    except PermissionError:
        pass
    else:
        raise ValueError("The installed Store build accepted a persistent cache")
    options = SearchOptions(cache_path=retired, session_cache=SessionCache())
    result = search(directory / "documents", "portable marker", options=options)
    repeated = search(directory / "documents", "portable marker", options=options)
    synthetic = directory / "KZ401-SYNTHETIC-PATH.txt"
    marker_report = search(synthetic, "KZ401-SYNTHETIC-EXTRACT", "exact", options=options)
    empty = search(synthetic, "KZ401-SYNTHETIC-QUERY", "exact", options=options)
    if len(marker_report.hits) != 1 or marker_report.issues or empty.hits or empty.issues:
        raise ValueError("Unexpected synthetic privacy search results")
    if result.issues or result.cancelled or result.truncated or len(result.hits) != 5:
        raise ValueError("Unexpected installed document or cache result")
    if repeated.hits != result.hits or repeated.cache_hits != 5 or result.cache_hits:
        raise ValueError("Unexpected first or repeated session search")
    if (phase == "retained" and not (retained and removed)) or (phase == "reinstalled" and retained):
        raise ValueError("Unexpected packaged upgrade or reinstall state")
    if preferences_path().parent.exists():
        stored = tuple(sorted(path.name for path in preferences_path().parent.iterdir()))
        if any(name.startswith("extractions.sqlite3") for name in stored):
            raise ValueError("Installed Store build left a persistent extraction cache")
    if phase == "seed":
        save_preferences("fr", "dark")
        export(result, directory / "retained-export.csv", redact_paths=True, fields=("path", "location", "matched"))
    return {"settings_present_before": retained, "retired_cache_removed": removed, "persistent_cache_blocked": True,
            "initial_cache_hits": result.cache_hits, "session_cache_hits": repeated.cache_hits,
            "matches": len(result.hits)}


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
        passed = (not report.issues and not report.cancelled and not report.truncated and len(report.hits) == 1
                  and report.hits[0].method == "ocr" and report.hits[0].page == (1 if kind == "pdf" else None))
        results.append({"language": lang, "format": kind, "status": "PASS" if passed else "FAIL",
                        "matches": len(report.hits), "warnings": len(report.issues),
                        "warning_states": [issue_state(issue.message) for issue in report.issues]})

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
            if phase == "ocr":
                try:
                    result = _fixture_ocr(directory)
                except (OSError, ValueError, TimeoutError) as failure:
                    result = {"error_type": type(failure).__name__, "cases": []}
            else:
                result = _state(directory, phase)
            if any(Path(scratch).iterdir()):
                raise ValueError("Packaged test left parser or OCR scratch files")
        finally:
            tempfile.tempdir = previous
    with Path(receipt).open("x", encoding="utf-8") as stream:
        json.dump({"phase": phase, "distribution": distribution_channel(), "scratch_clean": True, **result}, stream)
    return 0
