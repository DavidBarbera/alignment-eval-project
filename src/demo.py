"""
Demo TextGrid generation.

Creates synthetic reference and hypothesis TextGrid files
for testing and demonstration.
"""

import logging
import os
from pathlib import Path

from praatio import textgrid as tgio
from praatio.utilities import constants

logger = logging.getLogger("alignment_eval")


def get_examples_dir() -> str:
    """Return the path to data/examples/, creating it if needed."""
    project_root = Path(__file__).resolve().parent.parent
    examples_dir = project_root / "data" / "examples"
    os.makedirs(examples_dir, exist_ok=True)
    return str(examples_dir)


def create_demo_textgrids() -> tuple:
    """
    Create example reference and hypothesis TextGrid files.

    Simulates a short utterance "the cat sat" with phone-level
    segmentation showing realistic alignment differences:
        - Small shifts (5-15 ms) on most boundaries
        - One larger error (35 ms) on a vowel-consonant boundary
        - Phone labels match (no PER errors)

    Files are saved to data/examples/.

    Returns
    -------
    (ref_path, hyp_path) : tuple of str
    """
    examples_dir = get_examples_dir()

    # --- Reference (human-annotated) ---
    ref_tg = tgio.Textgrid()

    ref_phone_entries = [
        constants.Interval(0.000, 0.050, "sil"),
        constants.Interval(0.050, 0.110, "DH"),
        constants.Interval(0.110, 0.180, "AH"),
        constants.Interval(0.180, 0.240, "K"),
        constants.Interval(0.240, 0.370, "AE"),
        constants.Interval(0.370, 0.440, "T"),
        constants.Interval(0.440, 0.510, "S"),
        constants.Interval(0.510, 0.600, "AE"),
        constants.Interval(0.600, 0.680, "T"),
        constants.Interval(0.680, 0.750, "sil"),
    ]
    ref_word_entries = [
        constants.Interval(0.000, 0.050, "sil"),
        constants.Interval(0.050, 0.180, "the"),
        constants.Interval(0.180, 0.440, "cat"),
        constants.Interval(0.440, 0.680, "sat"),
        constants.Interval(0.680, 0.750, "sil"),
    ]

    ref_tg.addTier(tgio.IntervalTier("phones", ref_phone_entries, 0.0, 0.750))
    ref_tg.addTier(tgio.IntervalTier("words", ref_word_entries, 0.0, 0.750))

    ref_path = os.path.join(examples_dir, "reference.TextGrid")
    ref_tg.save(ref_path, format="long_textgrid", includeBlankSpaces=True)
    logger.info(f"Created reference TextGrid: {ref_path}")

    # --- Hypothesis (auto-aligned with realistic errors) ---
    hyp_tg = tgio.Textgrid()

    hyp_phone_entries = [
        constants.Interval(0.000, 0.055, "sil"),     # +5 ms
        constants.Interval(0.055, 0.118, "DH"),       # +5/+8 ms
        constants.Interval(0.118, 0.190, "AH"),       # +8/+10 ms
        constants.Interval(0.190, 0.248, "K"),         # +10/+8 ms
        constants.Interval(0.248, 0.405, "AE"),       # +8/+35 ms (large)
        constants.Interval(0.405, 0.447, "T"),         # +35/+7 ms
        constants.Interval(0.447, 0.522, "S"),         # +7/+12 ms
        constants.Interval(0.522, 0.608, "AE"),       # +12/+8 ms
        constants.Interval(0.608, 0.685, "T"),         # +8/+5 ms
        constants.Interval(0.685, 0.750, "sil"),      # +5/0 ms
    ]
    hyp_word_entries = [
        constants.Interval(0.000, 0.055, "sil"),
        constants.Interval(0.055, 0.190, "the"),
        constants.Interval(0.190, 0.447, "cat"),
        constants.Interval(0.447, 0.685, "sat"),
        constants.Interval(0.685, 0.750, "sil"),
    ]

    hyp_tg.addTier(tgio.IntervalTier("phones", hyp_phone_entries, 0.0, 0.750))
    hyp_tg.addTier(tgio.IntervalTier("words", hyp_word_entries, 0.0, 0.750))

    hyp_path = os.path.join(examples_dir, "hypothesis.TextGrid")
    hyp_tg.save(hyp_path, format="long_textgrid", includeBlankSpaces=True)
    logger.info(f"Created hypothesis TextGrid: {hyp_path}")

    return ref_path, hyp_path
