import argparse
from datetime import datetime
import sqlite3

from .identity import PRODUCT_NAME, __version__
from .engine import MAX_FILES, MAX_RESULTS, SearchOptions, export, search
from .matching import MODES, prepare
from .ocr import OCR
from .cache import clear_cache, default_cache_path
from .distribution import persistent_cache_allowed


def main(argv=None):
    parser = argparse.ArgumentParser(description="Search local document content")
    parser.add_argument("--version", action="version", version=f"{PRODUCT_NAME} {__version__}")
    parser.add_argument("path", nargs="?")
    parser.add_argument("query", nargs="?")
    parser.add_argument("--mode", choices=MODES, default="flexible")
    parser.add_argument("--threshold", type=float, default=.85, help="Fuzzy similarity from .70 to 1")
    parser.add_argument("--type", action="append", default=[], help="File extension, repeat to include several")
    parser.add_argument("--name", default="", help="Case-insensitive filename glob")
    parser.add_argument("--modified-after", help="Earliest modification date (YYYY-MM-DD, local time)")
    parser.add_argument("--max-files", type=int, default=MAX_FILES)
    parser.add_argument("--max-results", type=int, default=MAX_RESULTS)
    parser.add_argument("--ocr", action="store_true", help="Allow local OCR for scans and images")
    parser.add_argument("--ocr-language", default="eng", help="Installed Tesseract languages, for example eng+fra")
    parser.add_argument("--output", help="New CSV or JSON report path")
    parser.add_argument("--cache", action="store_true", help="Allow persistent local storage of extracted text and paths")
    cache_operation = parser.add_mutually_exclusive_group()
    cache_operation.add_argument("--clear-cache", action="store_true", help="Clear stored text and paths, then exit")
    cache_operation.add_argument("--rebuild-cache", action="store_true", help="Clear the cache and refill it from this search")
    args = parser.parse_args(argv)
    if not persistent_cache_allowed() and (args.cache or args.clear_cache or args.rebuild_cache):
        parser.error("Persistent extraction caching is unavailable in packaged Kezunor")
    try:
        if args.clear_cache:
            clear_cache()
            print("Local cache cleared.")
            return 0
        if args.path is None or args.query is None:
            parser.error("path and query are required for search")
        if args.rebuild_cache and (not args.cache or args.ocr):
            parser.error("--rebuild-cache requires --cache and a non-OCR search")
        modified_after = datetime.fromisoformat(args.modified_after).timestamp() if args.modified_after else None
        options = SearchOptions(
            frozenset(args.type), args.name, modified_after, args.max_files, args.max_results,
            OCR(args.ocr_language) if args.ocr else None,
            default_cache_path() if args.cache else None,
        )
        if args.rebuild_cache:
            prepare(args.query, args.mode, args.threshold)
            clear_cache()
        report = search(args.path, args.query, args.mode, args.threshold, options=options)
        if args.output:
            export(report, args.output)
    except (ValueError, OSError, sqlite3.Error) as exc:
        parser.exit(2, f"{exc}\n")

    for hit in report.hits:
        print(f"{hit.path} | {hit.location} | {hit.context}")
    for issue in report.issues:
        print(f"WARNING: {issue.path}: {issue.message}")
    print(f"{len(report.hits)} matches; {report.files_attempted}/{report.files_found} files attempted; "
          f"{len(report.issues)} warnings; truncated={report.truncated}")
    if args.cache and not args.ocr:
        print(f"Cache: {report.cache_hits} hits, {report.cache_misses} misses")
    return 1 if report.issues or report.truncated or report.cancelled else 0


if __name__ == "__main__":
    raise SystemExit(main())
