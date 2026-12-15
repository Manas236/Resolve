"""Keep librosa's Numba cache safe when several Resolve processes run at once.

librosa compiles Numba code on first use and caches it on disk. When two
processes write that cache at the same time it can be left corrupted, and from
then on every process that loads it segfaults. That only clears once the cache
is deleted. Reproduced 15 Dec 2026: 4 concurrent cold starts corrupted the cache
in 4 of 6 rounds and every warm start after those rounds crashed (exit 139). A single writer
never crashed. On the office PC the dashboard, a render CLI and acquisition can
all touch librosa at once.

Fix: Resolve keeps its own versioned cache folder (old, possibly corrupted
caches are left behind), and only one process at a time imports or calls
librosa. Once the cache is warm a call takes milliseconds, so the wait is short.
"""
from contextlib import contextmanager
import os
from pathlib import Path
import sys
import threading

CACHE_VERSION = 1
_thread_lock = threading.RLock()


def cache_dir():
    configured = os.environ.get("NUMBA_CACHE_DIR")
    if configured:
        return Path(configured)
    base = (os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_CACHE_HOME")
            or str(Path.home() / ".cache"))
    py = f"py{sys.version_info.major}{sys.version_info.minor}"
    return Path(base) / "Resolve" / f"numba-cache-v{CACHE_VERSION}-{py}"


def configure():
    """Point Numba at Resolve's cache. Must run before numba is imported."""
    if "numba" in sys.modules:
        return False
    os.environ.setdefault("NUMBA_CACHE_DIR", str(cache_dir()))
    return True


@contextmanager
def librosa_lock():
    """Exclusive across processes (file lock) and threads (RLock)."""
    root = cache_dir()
    root.mkdir(parents=True, exist_ok=True)
    with _thread_lock, open(root / ".resolve-librosa.lock", "a+b") as handle:
        if os.name == "nt":
            import msvcrt
            handle.seek(0)
            while True:
                try:
                    msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
                    break
                except OSError:  # LK_LOCK gives up after ~10 s; keep waiting.
                    continue
            try:
                yield
            finally:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(handle, fcntl.LOCK_UN)
