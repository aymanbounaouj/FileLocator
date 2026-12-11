"""Open a regular file for bounded read-only access."""

from contextlib import contextmanager
import os
import stat


@contextmanager
def open_regular(path):
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    # On POSIX the leaf can change between discovery and open. Avoid blocking on a substituted pipe.
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as source:
        if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
            raise OSError("Source must be a regular file")
        yield source
