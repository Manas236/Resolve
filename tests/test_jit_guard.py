"""Regression for the F4 segfault: concurrent writers corrupted librosa's Numba cache."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]

WORKER = textwrap.dedent("""
    import sys
    sys.path.insert(0, sys.argv[1])
    from resolve_pipeline.caption_style import music_markers
    from resolve_pipeline.speech_edit import song_tags
    music_markers(sys.argv[2], 1, 8)
    song_tags(sys.argv[2], "test", start=0)
""")


def has_librosa():
    try:
        import librosa  # noqa: F401
        return True
    except ImportError:
        return False


class JitGuardTests(unittest.TestCase):
    def test_configure_respects_an_explicit_cache_dir(self):
        code = ("import os,sys; sys.path.insert(0, sys.argv[1]); import resolve_pipeline, numba;"
                "print(os.environ['NUMBA_CACHE_DIR'])")
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, NUMBA_CACHE_DIR=tmp)
            out = subprocess.check_output([sys.executable, "-c", code, str(ROOT)], env=env, text=True)
            self.assertEqual(out.strip(), tmp)
            env = {k: v for k, v in os.environ.items() if k != "NUMBA_CACHE_DIR"} | {"XDG_CACHE_HOME": tmp, "LOCALAPPDATA": ""}
            env.pop("LOCALAPPDATA")
            out = subprocess.check_output([sys.executable, "-c", code, str(ROOT)], env=env, text=True)
            self.assertTrue(out.strip().startswith(str(Path(tmp) / "Resolve" / "numba-cache-v1")), out)

    def test_lock_is_exclusive_across_processes(self):
        holder = ("import sys,time; sys.path.insert(0, sys.argv[1]);"
                  "from resolve_pipeline.jit_guard import librosa_lock\n"
                  "with librosa_lock():\n print('held', flush=True); time.sleep(2)")
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, NUMBA_CACHE_DIR=tmp)
            proc = subprocess.Popen([sys.executable, "-c", holder, str(ROOT)], env=env,
                                    stdout=subprocess.PIPE, text=True)
            self.assertEqual(proc.stdout.readline().strip(), "held")
            waiter = ("import sys,time; sys.path.insert(0, sys.argv[1]);"
                      "from resolve_pipeline.jit_guard import librosa_lock\n"
                      "t=time.monotonic()\nwith librosa_lock(): print(time.monotonic()-t)")
            waited = float(subprocess.check_output([sys.executable, "-c", waiter, str(ROOT)],
                                                   env=env, text=True))
            proc.wait(10)
            self.assertGreater(waited, 1.0)

    @unittest.skipUnless(has_librosa(), "librosa not installed")
    def test_concurrent_cold_starts_do_not_corrupt_the_cache(self):
        # Unguarded, 4 concurrent cold starts corrupted the cache in 4 of 6 rounds
        # and every later warm start segfaulted (exit 139).
        with tempfile.TemporaryDirectory() as tmp:
            song = Path(tmp) / "song.wav"
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i",
                            "sine=frequency=220:duration=12", "-af", "apulsator=hz=2", str(song)], check=True)
            env = dict(os.environ, NUMBA_CACHE_DIR=str(Path(tmp) / "cache"))
            cmd = [sys.executable, "-c", WORKER, str(ROOT), str(song)]
            cold = [subprocess.Popen(cmd, env=env, stderr=subprocess.PIPE) for _ in range(3)]
            codes = [p.wait(600) for p in cold]
            self.assertEqual(codes, [0, 0, 0], [p.stderr.read()[-400:] for p in cold])
            for _ in range(2):
                warm = subprocess.run(cmd, env=env, capture_output=True, timeout=300)
                self.assertEqual(warm.returncode, 0, warm.stderr[-400:])


if __name__ == "__main__":
    unittest.main()
