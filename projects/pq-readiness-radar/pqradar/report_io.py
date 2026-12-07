"""Bounded analysis writes only to an explicitly selected regular report file."""
import os
from pathlib import Path
import stat


def write_report(path, content, force=False):
    path = Path(path)
    if path.is_symlink():
        raise ValueError("Symlink output paths are not accepted")
    flags = os.O_WRONLY | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    if not force:
        flags |= os.O_EXCL
    fd = os.open(path, flags, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError("Output must be a regular file")
        if force:
            os.ftruncate(stream.fileno(), 0)
        stream.write(content)
