"""Run inside a disconnected Linux network namespace after provisioning dependencies."""

import errno
from pathlib import Path
import socket
from tempfile import TemporaryDirectory

from desktop_smoke import pump_until
from filelocator.cache import cache_size
from filelocator.engine import SearchOptions, search
from filelocator.gui import App, create_root
from filelocator.ocr import LANGUAGE_CODES, diagnose


def main():
    with socket.socket() as connection:
        connection.settimeout(2)
        try:
            connection.connect(("192.0.2.1", 443))
        except OSError as exc:
            assert exc.errno in {errno.ENETDOWN, errno.ENETUNREACH, errno.EHOSTUNREACH}, exc
        else:
            raise AssertionError("Run this verification in a disconnected network namespace")
    with TemporaryDirectory(prefix="filelocator-offline-") as directory:
        base = Path(directory)
        source = base / "demo.txt"
        source.write_bytes(b"Example offline delivery")
        options = SearchOptions(cache_path=base / "local" / "cache.sqlite3")
        direct = search(source, "offline")
        cold = search(source, "offline", options=options)
        warm = search(source, "offline", options=options)
        assert direct.hits == cold.hits == warm.hits and len(warm.hits) == 1
        assert warm.cache_hits == 1 and cache_size(options.cache_path) > 0
        tools = diagnose()
        assert all(tool[2] for tool in tools.values()) and set(LANGUAGE_CODES) <= set(tools["tesseract"][3])
        root, drop = create_root()
        app = App(root, drop_type=drop)
        try:
            app.path.set(str(source))
            app.query.set("offline")
            app.start()
            pump_until(root, lambda: not app.busy, "offline desktop search")
            assert app.preview.get("highlight.first", "highlight.last") == "offline"
            assert source.read_bytes() == b"Example offline delivery"
        finally:
            app.close()
    print("Offline PASS (kernel denied external connection, cache round trip, Tk search and highlight, OCR setup)")


if __name__ == "__main__":
    main()
