from base64 import b64decode
import os
import sys

import pytest

from filelocator import ocr


@pytest.mark.skipif(os.name != "nt", reason="Windows user-scoped Data Protection API")
def test_store_parser_scratch_is_not_plaintext(tmp_path):
    from filelocator.windows_data import unprotect_bytes
    from filelocator.worker import _ProtectedRecords, _emit

    sentinel = b"KZ-STORE-PRIVATE-SYNTHETIC"
    file = tmp_path / "scratch"
    with file.open("wb") as output:
        stream = _ProtectedRecords(output)
        _emit(stream, "warning", sentinel.decode())
    encoded = file.read_bytes()
    assert sentinel not in encoded
    assert sentinel in unprotect_bytes(b64decode(encoded))
    corrupted = bytearray(b64decode(encoded))
    corrupted[-1] ^= 1
    with pytest.raises(OSError):
        unprotect_bytes(corrupted)


def test_store_ocr_pipe_transfers_only_bounded_bytes(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    echo = [sys.executable, "-I", "-c",
            "import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())"]
    data = b"KZ-synthetic-image-marker"
    assert ocr._memory_output(echo, lambda: False, image=data) == data
    with pytest.raises(ValueError, match="safety limit"):
        ocr._memory_output(echo, lambda: False, image=data, limit=4)
    with pytest.raises(ocr.Cancelled):
        ocr._memory_output(echo, lambda: True, image=data)
    assert not list(tmp_path.iterdir())
