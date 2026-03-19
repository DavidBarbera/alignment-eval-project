"""
Alignment quality metrics.

Implements the standard evaluation measures used in forced alignment research:
    - Boundary Displacement
    - Intersection over Union (IoU)
    - Phone Error Rate (PER)
"""

import logging

import numpy as np

from .loader import extract_boundaries, is_silence

logger = logging.getLogger("alignment_eval")


# =============================================================================
# BOUNDARY DISPLACEMENT
# =============================================================================

def compute_boundary_displacement(
    ref_intervals: list,
    hyp_intervals: list,
    exclude_edges: bool = True,
    exclude_silence: bool = False,
) -> dict:
    """
    Compute absolute boundary displacement between reference and hypothesis.

    For each boundary in the reference, finds the nearest boundary in the
    hypothesis and computes the absolute time difference.

    Parameters
    ----------
    ref_intervals : list of (start, end, label)
    hyp_intervals : list of (start, end, label)
    exclude_edges : bool
        If True, exclude the very first and very last boundaries
        (file start/end — trivially aligned).
    exclude_silence : bool
        If True, exclude boundaries adjacent to silence segments.

    Returns
    -------
    dict with displacement statistics.
    """
    ref_bounds = extract_boundaries(ref_intervals)
    hyp_bounds = extract_boundaries(hyp_intervals)

    if exclude_edges and len(ref_bounds) > 2:
        ref_bounds = ref_bounds[1:-1]
        logger.debug("Excluded file-edge boundaries")

    if exclude_silence:
        silence_boundaries = set()
        for start, end, label in ref_intervals:
            if is_silence(label):
                silence_boundaries.add(start)
                silence_boundaries.add(end)
        before = len(ref_bounds)
        ref_bounds = np.array([b for b in ref_bounds if b not in silence_boundaries])
        logger.debug(f"Excluded {before - len(ref_bounds)} silence-adjacent boundaries")

    empty_result = {
        "displacements_ms": np.array([]),
        "mean_ms": float("nan"), "median_ms": float("nan"), "std_ms": float("nan"),
        "pct_within_10ms": float("nan"), "pct_within_20ms": float("nan"),
        "pct_within_25ms": float("nan"), "pct_within_50ms": float("nan"),
        "pct_within_100ms": float("nan"), "n_boundaries": 0,
    }

    if len(ref_bounds) == 0 or len(hyp_bounds) == 0:
        logger.warning("No boundaries to evaluate after filtering")
        return empty_result

    # Nearest-neighbour matching
    displacements = []
    for rb in ref_bounds:
        min_diff = float(np.min(np.abs(hyp_bounds - rb)))
        displacements.append(min_diff)

    displacements_ms = np.array(displacements) * 1000.0
    n = len(displacements_ms)

    result = {
        "displacements_ms": displacements_ms,
        "mean_ms": float(np.mean(displacements_ms)),
        "median_ms": float(np.median(displacements_ms)),
        "std_ms": float(np.std(displacements_ms)),
        "pct_within_10ms": float(np.sum(displacements_ms <= 10) / n * 100),
        "pct_within_20ms": float(np.sum(displacements_ms <= 20) / n * 100),
        "pct_within_25ms": float(np.sum(displacements_ms <= 25) / n * 100),
        "pct_within_50ms": float(np.sum(displacements_ms <= 50) / n * 100),
        "pct_within_100ms": float(np.sum(displacements_ms <= 100) / n * 100),
        "n_boundaries": n,
    }

    logger.info(
        f"Boundary displacement: mean={result['mean_ms']:.2f} ms, "
        f"median={result['median_ms']:.2f} ms, "
        f"<=25ms={result['pct_within_25ms']:.1f}% "
        f"(n={n})"
    )
    return result


# =============================================================================
# INTERSECTION OVER UNION
# =============================================================================

def compute_iou(ref_intervals: list, hyp_intervals: list) -> dict:
    """
    Compute Intersection over Union (IoU) for matched segments.

    Matches each reference segment to the hypothesis segment with the
    highest temporal overlap. Only non-silence segments are considered.

    Returns
    -------
    dict with per-segment IoU and summary statistics.
    """
    ref_segs = [(s, e, l) for s, e, l in ref_intervals if not is_silence(l)]
    hyp_segs = [(s, e, l) for s, e, l in hyp_intervals if not is_silence(l)]

    if not ref_segs or not hyp_segs:
        logger.warning("No non-silence segments for IoU calculation")
        return {"per_segment_iou": [], "mean_iou": float("nan"),
                "median_iou": float("nan"), "n_segments": 0}

    per_segment_iou = []

    for ref_start, ref_end, ref_label in ref_segs:
        best_iou = 0.0

        for hyp_start, hyp_end, _ in hyp_segs:
            inter_start = max(ref_start, hyp_start)
            inter_end = min(ref_end, hyp_end)
            intersection = max(0.0, inter_end - inter_start)
            union = (ref_end - ref_start) + (hyp_end - hyp_start) - intersection

            if union > 0:
                iou = intersection / union
                if iou > best_iou:
                    best_iou = iou

        per_segment_iou.append((ref_label, best_iou))

    iou_values = np.array([v for _, v in per_segment_iou])

    result = {
        "per_segment_iou": per_segment_iou,
        "mean_iou": float(np.mean(iou_values)),
        "median_iou": float(np.median(iou_values)),
        "n_segments": len(per_segment_iou),
    }

    logger.info(
        f"IoU: mean={result['mean_iou']:.4f}, "
        f"median={result['median_iou']:.4f} "
        f"(n={result['n_segments']})"
    )
    return result


# =============================================================================
# PHONE ERROR RATE
# =============================================================================

def _levenshtein(seq1: list, seq2: list) -> tuple:
    """
    Levenshtein edit distance with operation breakdown.

    Returns (distance, substitutions, insertions, deletions).
    """
    n, m = len(seq1), len(seq2)
    dp = [[(0, 0, 0, 0) for _ in range(m + 1)] for _ in range(n + 1)]

    for i in range(1, n + 1):
        dp[i][0] = (i, 0, 0, i)
    for j in range(1, m + 1):
        dp[0][j] = (j, 0, j, 0)

    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if seq1[i - 1] == seq2[j - 1]:
                dp[i][j] = dp[i - 1][j - 1]
            else:
                sub = dp[i - 1][j - 1]
                ins = dp[i][j - 1]
                dele = dp[i - 1][j]
                dp[i][j] = min(
                    (sub[0] + 1, sub[1] + 1, sub[2], sub[3]),
                    (ins[0] + 1, ins[1], ins[2] + 1, ins[3]),
                    (dele[0] + 1, dele[1], dele[2], dele[3] + 1),
                    key=lambda x: x[0],
                )

    return dp[n][m]


def compute_phone_error_rate(ref_intervals: list, hyp_intervals: list) -> dict:
    """
    Compute Phone Error Rate (PER) between reference and hypothesis sequences.

    PER = (Substitutions + Insertions + Deletions) / N_reference_phones

    Only non-silence segments are considered.

    Returns
    -------
    dict with PER and operation counts.
    """
    ref_phones = [l for _, _, l in ref_intervals if not is_silence(l)]
    hyp_phones = [l for _, _, l in hyp_intervals if not is_silence(l)]

    if not ref_phones:
        logger.warning("No reference phones for PER calculation")
        return {
            "per": float("nan"), "n_substitutions": 0, "n_insertions": len(hyp_phones),
            "n_deletions": 0, "n_ref_phones": 0, "n_hyp_phones": len(hyp_phones),
            "ref_sequence": ref_phones, "hyp_sequence": hyp_phones,
        }

    distance, subs, ins, dels = _levenshtein(ref_phones, hyp_phones)
    per = distance / len(ref_phones)

    result = {
        "per": float(per),
        "n_substitutions": subs,
        "n_insertions": ins,
        "n_deletions": dels,
        "n_ref_phones": len(ref_phones),
        "n_hyp_phones": len(hyp_phones),
        "ref_sequence": ref_phones,
        "hyp_sequence": hyp_phones,
    }

    logger.info(
        f"PER: {per:.4f} ({per * 100:.1f}%) — "
        f"S={subs} I={ins} D={dels} "
        f"(ref={len(ref_phones)}, hyp={len(hyp_phones)})"
    )
    return result
