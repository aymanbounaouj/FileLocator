"""Temporary and opt-in desktop caches of successful extractions."""
from collections import OrderedDict
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import stat
import sys

from .file_access import open_regular
from .distribution import PACKAGE_CACHE_NAMESPACE, distribution_channel, persistent_cache_allowed
from .identity import CACHE_NAMESPACE, LEGACY_CACHE_NAMESPACE
from .ocr import Cancelled

APPLICATION_ID = 0x464C4F43
SCHEMA_VERSION = 1
MAX_CACHE_BYTES = 128 * 1024**2
MAX_ENTRY_BYTES = 16 * 1024**2
SESSION_CACHE_BYTES = 16 * 1024**2
SESSION_CACHE_FILES = 64


def _windows_data():
    return Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))


def cache_paths():
    if not persistent_cache_allowed():
        return ()
    if sys.platform == "win32":
        base = _windows_data()
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        supplied = Path(os.environ.get("XDG_DATA_HOME", ""))
        base = supplied if supplied.is_absolute() else Path.home() / ".local" / "share"
    return tuple(base / name / "extractions.sqlite3" for name in (CACHE_NAMESPACE, LEGACY_CACHE_NAMESPACE))


def default_cache_path():
    """Open an existing legacy store in place so the previous app can still use it."""
    paths = cache_paths()
    for path in paths:
        try:
            _guard_path(path.absolute())
            if path.is_file():
                return path
        except (OSError, ValueError):
            # Let the cache consumer report the inaccessible store and fall back to direct search.
            return path
    return paths[0] if paths else None


def fingerprint(path, cancelled, max_bytes):
    digest = sha256()
    count = 0
    with open_regular(path) as source:
        for chunk in iter(lambda: source.read(1024**2), b""):
            if cancelled():
                raise Cancelled()
            count += len(chunk)
            if count > max_bytes:
                raise OSError("File changed or exceeded the read limit")
            digest.update(chunk)
    return digest.hexdigest()


def _guard_path(path):
    # The engine imports this module. Resolve its policy only when checking a path.
    from .engine import require_local_path

    require_local_path(path)
    for part in (*reversed(path.parents), path):
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("Cache path cannot use symbolic links or junctions")
    if path.exists() and not path.is_file():
        raise ValueError("Cache path must be a regular file")


def _cache_files(path):
    return (path, *(path.with_name(path.name + suffix) for suffix in ("-journal", "-wal", "-shm")))


def cache_size(path=None):
    """Measure cache storage without opening the database or creating anything."""
    if not persistent_cache_allowed():
        return 0
    paths = (Path(path),) if path is not None else cache_paths()
    total = 0
    for item in (item for entry in paths for item in _cache_files(entry.expanduser().absolute())):
        _guard_path(item)
        try:
            total += item.stat().st_size
        except FileNotFoundError:
            pass
    return total


def remove_retired_store_cache():
    """Remove only the retired package cache and its recognized SQLite sidecars."""
    if sys.platform != "win32" or distribution_channel() != "store":
        return False, False
    path = (_windows_data() / PACKAGE_CACHE_NAMESPACE / "extractions.sqlite3").absolute()
    files = _cache_files(path)
    removed = failed = False
    try:
        for item in files:
            _guard_path(item)
    except (OSError, ValueError):
        return False, True
    for item in files:
        try:
            item.unlink()
            removed = True
        except FileNotFoundError:
            pass
        except OSError:
            failed = True
    return removed, failed


class SessionCache:
    """Bounded, in-memory extraction data shared by sequential window searches."""

    def __init__(self):
        self._entries = OrderedDict()
        self._size = 0

    def get(self, path, signature, digest):
        entry = self._entries.get(path)
        if entry is None or entry[:2] != (signature, digest):
            return None
        self._entries.move_to_end(path)
        return json.loads(entry[2])

    def put(self, path, signature, digest, units):
        old = self._entries.pop(path, None)
        if old is not None:
            self._size -= len(old[2])
        payload = json.dumps(units, ensure_ascii=False, separators=(",", ":")).encode()
        if len(payload) > SESSION_CACHE_BYTES:
            return
        while self._size + len(payload) > SESSION_CACHE_BYTES or len(self._entries) >= SESSION_CACHE_FILES:
            _, (_, _, discarded) = self._entries.popitem(last=False)
            self._size -= len(discarded)
        self._entries[path] = (signature, digest, payload)
        self._size += len(payload)


class ExtractionCache:
    def __init__(self, path, *, create=True):
        if not persistent_cache_allowed():
            raise PermissionError("Persistent extraction caching is unavailable in packaged Kezunor")
        path = Path(path).expanduser().absolute()
        cache_size(path)
        new = False
        if create:
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            try:
                descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            except FileExistsError:
                pass
            else:
                os.close(descriptor)
                new = True
        self.connection = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=.25)
        try:
            if new:
                self.connection.executescript(f"""
                    PRAGMA auto_vacuum=FULL;
                    BEGIN IMMEDIATE;
                    PRAGMA application_id={APPLICATION_ID};
                    PRAGMA user_version={SCHEMA_VERSION};
                    CREATE TABLE state (epoch INTEGER NOT NULL);
                    INSERT INTO state VALUES (0);
                    CREATE TABLE extracts (
                        path TEXT PRIMARY KEY,
                        signature TEXT NOT NULL,
                        digest TEXT NOT NULL,
                        payload BLOB NOT NULL,
                        updated INTEGER NOT NULL DEFAULT (unixepoch())
                    );
                    COMMIT;
                """)
            self.connection.execute("PRAGMA trusted_schema=OFF")
            app = self.connection.execute("PRAGMA application_id").fetchone()[0]
            version = self.connection.execute("PRAGMA user_version").fetchone()[0]
            if app != APPLICATION_ID or version != SCHEMA_VERSION:
                raise ValueError("The specified file is not a compatible extraction cache")
            self.connection.execute("PRAGMA secure_delete=ON")
            self.epoch = self.connection.execute("SELECT epoch FROM state").fetchone()[0]
        except BaseException:
            self.close()
            raise

    def get(self, path, signature, digest):
        row = self.connection.execute(
            "SELECT payload FROM extracts WHERE path=? AND signature=? AND digest=? "
            "AND length(payload)<=? AND (SELECT epoch FROM state)=?",
            (str(path), signature, digest, MAX_ENTRY_BYTES, self.epoch),
        ).fetchone()
        return json.loads(row[0]) if row else None

    def put(self, path, signature, digest, units):
        payload = json.dumps(units, ensure_ascii=False, separators=(",", ":")).encode()
        if len(payload) > MAX_ENTRY_BYTES:
            return
        with self.connection:
            self.connection.execute(
                "INSERT OR REPLACE INTO extracts(path, signature, digest, payload) "
                "SELECT ?, ?, ?, ? WHERE (SELECT epoch FROM state)=?",
                (str(path), signature, digest, payload, self.epoch),
            )
            self.connection.execute(
                "DELETE FROM extracts WHERE path IN ("
                "SELECT path FROM (SELECT path, sum(length(payload)) OVER (ORDER BY updated DESC, rowid DESC) "
                "AS running_size FROM extracts) WHERE running_size > ?)",
                (MAX_CACHE_BYTES,),
            )

    def clear(self):
        with self.connection:
            self.connection.execute("UPDATE state SET epoch=epoch+1")
            self.connection.execute("DELETE FROM extracts")

    def close(self):
        self.connection.close()


def clear_cache(path=None):
    if not persistent_cache_allowed():
        return
    paths = (Path(path),) if path is not None else cache_paths()
    for entry in paths:
        cache_size(entry)
    for entry in paths:
        if entry.expanduser().exists():
            cache = ExtractionCache(entry, create=False)
            try:
                cache.clear()
            finally:
                cache.close()
