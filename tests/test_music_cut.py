import unittest

import numpy as np

from resolve_pipeline.music_cut import RATE, structural_cut
from resolve_pipeline.speech_edit import eligible_method

NOTE = {"C": 0, "C#": 1, "D": 2, "E": 4, "F": 5, "F#": 6, "G": 7, "Ab": 8, "A": 9, "Bb": 10, "B": 11}


def chord(root, minor=False, secs=2.5, amp=.2):
    t = np.arange(int(secs * RATE)) / RATE
    sig = sum(np.sin(2 * np.pi * 261.63 * 2 ** ((NOTE[root] + k) / 12) * t)
              + .5 * np.sin(2 * np.pi * 130.8 * 2 ** ((NOTE[root] + k) / 12) * t)
              for k in (0, 3 if minor else 4, 7))
    return amp * sig * np.minimum(1, np.minimum(t, secs - t) * 20) / 4


def section(chords, amp=.2):
    return np.concatenate([chord(root, minor, amp=amp) for _ in range(2) for root, minor in chords])


class StructuralCutTests(unittest.TestCase):
    def test_picks_first_statement_of_the_repeated_theme_not_the_loud_bridge(self):
        theme = [("C", 0), ("G", 0), ("A", 1), ("F", 0)]
        verse = [("D", 1), ("E", 1), ("Bb", 0), ("E", 0)]
        bridge = [("F#", 0), ("B", 0), ("C#", 1), ("Ab", 0)]
        song = np.concatenate([chord("A", True, secs=12, amp=.03), section(theme), section(verse),
                               section(theme), section(bridge, amp=.45), section(theme),
                               chord("C", secs=10, amp=.03)]).astype(np.float32)
        cut = structural_cut(None, samples=song)
        self.assertEqual(cut["detail"], "main repeated section, first full statement")
        self.assertLess(abs(cut["start_seconds"] - 12), 1.0, cut)  # theme enters at 12 s; loud bridge is at 72 s

    def test_uniform_track_is_labelled_and_skips_the_intro(self):
        t = np.arange(120 * RATE) / RATE
        pad = (np.sin(2 * np.pi * 220 * t) + np.sin(2 * np.pi * 277.2 * t)) * np.minimum(1, t / 9) * .1
        cut = structural_cut(None, samples=pad.astype(np.float32))
        self.assertTrue(cut["detail"].startswith("no section stands out"), cut)
        self.assertGreaterEqual(cut["start_seconds"], 4)

    def test_silence_has_no_cut(self):
        self.assertIsNone(structural_cut(None, samples=np.zeros(60 * RATE, dtype=np.float32)))

    def test_structural_cuts_are_usable_but_energy_peaks_are_not(self):
        self.assertTrue(eligible_method({"timestamp_method": "structural_section"}))
        self.assertTrue(eligible_method({"timestamp_method": "youtube_replay"}))
        self.assertFalse(eligible_method({"timestamp_method": "audio_energy"}))


if __name__ == "__main__":
    unittest.main()
