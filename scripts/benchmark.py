"""Measure direct, cold-cache, and warm-cache searches over generated documents."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
from time import perf_counter, sleep

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from filelocator.cache import cache_size, clear_cache
from filelocator.engine import SearchOptions, search


def make_document(path, rows=20):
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
        content = "\n".join(f"(Example line {i}: Cobalt target) Tj T*" for i in range(rows))
        stream.set_data(f"BT /F 12 Tf 20 720 Td 22 TL\n{content}\nET".encode("ascii"))
        page.replace_contents(stream)
        document.write(path)


def peak_working_set():
    if platform.system() == "Windows":
        import ctypes as ct
        from ctypes import wintypes as wt

        class Counters(ct.Structure):
            _fields_ = [("size", wt.DWORD), ("page_faults", wt.DWORD), ("peak", ct.c_size_t),
                        ("working", ct.c_size_t), ("others", ct.c_size_t * 6)]

        values = Counters()
        values.size = ct.sizeof(values)
        handle = ct.windll.kernel32.GetCurrentProcess
        handle.restype = wt.HANDLE
        read = ct.windll.psapi.GetProcessMemoryInfo
        read.argtypes = (wt.HANDLE, ct.POINTER(Counters), wt.DWORD)
        if not read(handle(), ct.byref(values), values.size):
            raise ct.WinError()
        return values.peak
    import resource

    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak if platform.system() == "Darwin" else peak * 1024


def desktop_timings(directory, expected_hits):
    from filelocator.gui import App, create_root

    start = perf_counter()
    subprocess.run([sys.executable, "-I", "-c", "from filelocator.gui import App, create_root; "
                    "root, drop = create_root(); app = App(root, drop_type=drop); "
                    "root.update(); app.close()"], check=True, timeout=20)
    startup = perf_counter() - start
    root, drop = create_root()
    app = App(root, drop_type=drop)
    latency = []
    previous = perf_counter()

    def pulse():
        nonlocal previous
        now = perf_counter()
        latency.append(now - previous)
        previous = now
        root.after(16, pulse)

    def pump(predicate):
        end = perf_counter() + 60
        while not predicate() and perf_counter() < end:
            root.update()
            sleep(.005)
        assert predicate()

    try:
        app.path.set(str(directory))
        app.query.set("cobalt target")
        root.after(16, pulse)
        app.start()
        pump(lambda: not app.busy and len(app.tree.get_children()) == expected_hits)
        assert app.selected()
        max_pulse = max(latency)
        app.start()
        pump(lambda: app.status_state[0] in {"progress", "summary"})
        assert app.busy, "Expected cancellation while running"
        cancelled = perf_counter()
        app.stop_search()
        pump(lambda: not app.busy)
        assert app.report.cancelled
        return {"startup_seconds": round(startup, 4),
                "maximum_event_loop_gap_ms": round(max_pulse * 1000, 2),
                "cancellation_ms": round((perf_counter() - cancelled) * 1000, 2)}
    finally:
        app.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--files", type=int, default=8)
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--mixed", action="store_true", help="Use six PDFs and fill the remainder with UTF-8 text")
    parser.add_argument("--gui", action="store_true", help="Measure a real Tk search, startup and cancellation")
    options = parser.parse_args()
    limit = 1000 if options.mixed else 50
    if not 1 <= options.files <= limit or not 1 <= options.rounds <= 20:
        parser.error(f"Choose 1–{limit} files and 1–20 rounds")
    with tempfile.TemporaryDirectory(prefix="filelocator-bench-") as folder:
        base = Path(folder)
        corpus = base / "corpus"
        corpus.mkdir()
        cache = base / "data" / "extractions.sqlite3"
        pdf_count = min(6, options.files) if options.mixed else options.files
        for number in range(pdf_count):
            make_document(corpus / f"generated-{number:03}.pdf")
        for number in range(pdf_count, options.files):
            (corpus / f"generated-{number:04}.txt").write_text(
                f"Synthetic note {number}.\nCobalt target follows here.\n", encoding="utf-8")
        hits = pdf_count * 20 + options.files - pdf_count
        timings = {"direct": [], "cold_cache": [], "warm_cache": []}
        for _ in range(options.rounds):
            clear_cache(cache)
            reports = {}
            for key in timings:
                start = perf_counter()
                report = search(corpus, "cobalt target", options=SearchOptions(cache_path=cache if key != "direct" else None))
                timings[key].append(perf_counter() - start)
                assert len(report.hits) == hits and not report.issues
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
            "pdfs": pdf_count,
            "hits_each": hits,
            "median_seconds": {key: round(statistics.median(values), 4) for key, values in timings.items()},
            "cache_bytes": cache_size(cache),
            "peak_parent_working_set_bytes": peak_working_set(),
            "equivalence": True,
        }
        if options.gui:
            result["desktop"] = desktop_timings(corpus, hits)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
