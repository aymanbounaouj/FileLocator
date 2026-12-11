"""Measure direct, cold-cache, and warm-cache searches over a generated PDF corpus."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import platform
import statistics
import tempfile
from time import perf_counter

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from filelocator.cache import clear_cache
from filelocator.engine import SearchOptions, search


def make_document(path):
    with PdfWriter() as document:
        page = document.add_blank_page(width=560, height=760)
        font = DictionaryObject({
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        })
        page[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({NameObject("/F"): font}),
        })
        stream = DecodedStreamObject()
        rows = "\n".join(f"(Example line {i}: Cobalt target) Tj T*" for i in range(20))
        stream.set_data(f"BT /F 12 Tf 20 720 Td 22 TL\n{rows}\nET".encode("ascii"))
        page.replace_contents(stream)
        document.write(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--files", type=int, default=8)
    parser.add_argument("--rounds", type=int, default=3)
    options = parser.parse_args()
    if not 1 <= options.files <= 50 or not 1 <= options.rounds <= 20:
        parser.error("Choose 1–50 files and 1–20 rounds")
    with tempfile.TemporaryDirectory(prefix="filelocator-bench-") as folder:
        base = Path(folder)
        corpus = base / "corpus"
        corpus.mkdir()
        cache = base / "data" / "extractions.sqlite3"
        for number in range(options.files):
            make_document(corpus / f"generated-{number:03}.pdf")
        timings = {"direct": [], "cold_cache": [], "warm_cache": []}
        for _ in range(options.rounds):
            clear_cache(cache)
            reports = {}
            for key in timings:
                start = perf_counter()
                report = search(corpus, "cobalt target", options=SearchOptions(cache_path=cache if key != "direct" else None))
                timings[key].append(perf_counter() - start)
                assert len(report.hits) == options.files * 20 and not report.issues
                assert report.cache_hits == (options.files if key == "warm_cache" else 0)
                payload = asdict(report)
                del payload["cache_hits"], payload["cache_misses"]
                reports[key] = payload
            assert reports["direct"] == reports["cold_cache"] == reports["warm_cache"]
        result = {
            "platform": platform.system(),
            "python": platform.python_version(),
            "files": options.files,
            "rounds": options.rounds,
            "hits_each": options.files * 20,
            "median_seconds": {key: round(statistics.median(values), 4) for key, values in timings.items()},
            "equivalence": True,
        }
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
