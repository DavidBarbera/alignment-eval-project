"""
TextGrid loading and boundary extraction utilities.
"""

import logging

import numpy as np
from praatio import textgrid as tgio

logger = logging.getLogger("alignment_eval")

# Labels commonly used for silence / pauses across different aligner conventions
SILENCE_LABELS = frozenset({"", "sil", "sp", "SIL", "SP", "#", "pau", "SPN", "{SL}"})


def is_silence(label: str) -> bool:
    """Check if a phone label represents silence or a pause."""
    return label.strip() in SILENCE_LABELS


def load_tier_intervals(tg_path: str, tier_name: str) -> list:
    """
    Load intervals from a specific tier in a TextGrid file.

    Parameters
    ----------
    tg_path : str
        Path to the TextGrid file.
    tier_name : str
        Name of the tier to extract.

    Returns
    -------
    list of (start_sec, end_sec, label) tuples.

    Raises
    ------
    FileNotFoundError
        If the TextGrid file does not exist.
    ValueError
        If the requested tier is not found.
    """
    logger.debug(f"Loading TextGrid: {tg_path}, tier: {tier_name}")
    tg = tgio.openTextgrid(tg_path, includeEmptyIntervals=True)

    if tier_name not in tg.tierNames:
        available = ", ".join(tg.tierNames)
        raise ValueError(
            f"Tier '{tier_name}' not found in {tg_path}. Available tiers: {available}"
        )

    tier = tg.getTier(tier_name)
    intervals = [(entry.start, entry.end, entry.label) for entry in tier.entries]
    logger.info(f"Loaded {len(intervals)} intervals from '{tier_name}' in {tg_path}")
    return intervals


def extract_boundaries(intervals: list) -> np.ndarray:
    """
    Extract all unique boundary timepoints from a list of intervals.

    Each interval contributes its start and end time.

    Returns
    -------
    np.ndarray
        Sorted array of boundary times in seconds.
    """
    boundaries = set()
    for start, end, _ in intervals:
        boundaries.add(start)
        boundaries.add(end)
    result = np.sort(np.array(list(boundaries)))
    logger.debug(f"Extracted {len(result)} unique boundaries")
    return result
