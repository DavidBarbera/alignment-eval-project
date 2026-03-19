"""
Report generation and formatting.

Outputs evaluation results to the console and to files in outputs/reports/.
"""

import csv
import logging
import os
from datetime import datetime
from pathlib import Path

import numpy as np

logger = logging.getLogger("alignment_eval")


def get_reports_dir() -> str:
    """Return the path to outputs/reports/, creating it if needed."""
    project_root = Path(__file__).resolve().parent.parent
    reports_dir = project_root / "outputs" / "reports"
    os.makedirs(reports_dir, exist_ok=True)
    return str(reports_dir)


def format_report(results: dict, tier_name: str = "phones") -> str:
    """
    Format evaluation results as a human-readable string.

    Parameters
    ----------
    results : dict
        Output from evaluate_alignment().
    tier_name : str
        Name of the tier that was evaluated.

    Returns
    -------
    str : Formatted report text.
    """
    bd = results["boundary_displacement"]
    iou = results["iou"]
    per = results["phone_error_rate"]

    lines = []
    lines.append("")
    lines.append("=" * 65)
    lines.append(f"  FORCED ALIGNMENT EVALUATION REPORT  (tier: {tier_name})")
    lines.append("=" * 65)

    # Boundary Displacement
    lines.append("")
    lines.append("--- Boundary Displacement ---")
    lines.append(f"  Boundaries evaluated : {bd['n_boundaries']}")
    lines.append(f"  Mean displacement    : {bd['mean_ms']:.2f} ms")
    lines.append(f"  Median displacement  : {bd['median_ms']:.2f} ms")
    lines.append(f"  Std deviation        : {bd['std_ms']:.2f} ms")
    lines.append("")
    lines.append("  Percentage within tolerance thresholds:")
    lines.append(f"    <= 10 ms  : {bd['pct_within_10ms']:6.1f}%")
    lines.append(f"    <= 20 ms  : {bd['pct_within_20ms']:6.1f}%")
    lines.append(f"    <= 25 ms  : {bd['pct_within_25ms']:6.1f}%")
    lines.append(f"    <= 50 ms  : {bd['pct_within_50ms']:6.1f}%")
    lines.append(f"    <= 100 ms : {bd['pct_within_100ms']:6.1f}%")

    # IoU
    lines.append("")
    lines.append("--- Intersection over Union (IoU) ---")
    lines.append(f"  Segments evaluated   : {iou['n_segments']}")
    lines.append(f"  Mean IoU             : {iou['mean_iou']:.4f}")
    lines.append(f"  Median IoU           : {iou['median_iou']:.4f}")

    if iou["per_segment_iou"]:
        lines.append("")
        lines.append("  Per-segment breakdown:")
        for label, score in iou["per_segment_iou"]:
            filled = int(score * 30)
            bar = "\u2588" * filled + "\u2591" * (30 - filled)
            lines.append(f"    {label:>6s}  {bar}  {score:.3f}")

    # PER
    lines.append("")
    lines.append("--- Phone Error Rate (PER) ---")
    lines.append(f"  Reference phones     : {per['n_ref_phones']}")
    lines.append(f"  Hypothesis phones    : {per['n_hyp_phones']}")
    lines.append(f"  Substitutions        : {per['n_substitutions']}")
    lines.append(f"  Insertions           : {per['n_insertions']}")
    lines.append(f"  Deletions            : {per['n_deletions']}")
    lines.append(f"  PER                  : {per['per']:.4f}  ({per['per'] * 100:.1f}%)")

    lines.append("")
    lines.append("=" * 65)

    lines.append("")
    lines.append("  Interpretation Guide:")
    lines.append("  - Boundary displacement: MFA typically achieves ~12-17 ms median")
    lines.append("    on English benchmarks. Human inter-annotator agreement is ~10-13 ms.")
    lines.append("  - IoU: 1.0 = perfect overlap; >0.8 is generally good.")
    lines.append("  - PER: 0.0 = perfect; comparable to WER for ASR evaluation.")
    lines.append("")

    return "\n".join(lines)


def print_report(results: dict, tier_name: str = "phones") -> None:
    """Print evaluation report to console."""
    report = format_report(results, tier_name)
    print(report)


def save_report(results: dict, tier_name: str = "phones", label: str = "") -> str:
    """
    Save evaluation report as a text file in outputs/reports/.

    Parameters
    ----------
    results : dict
        Output from evaluate_alignment().
    tier_name : str
        Name of the tier evaluated.
    label : str
        Optional label for the filename.

    Returns
    -------
    str : Path to the saved report file.
    """
    reports_dir = get_reports_dir()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    suffix = f"_{label}" if label else ""
    filename = f"report_{tier_name}{suffix}_{timestamp}.txt"
    filepath = os.path.join(reports_dir, filename)

    report_text = format_report(results, tier_name)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(report_text)

    logger.info(f"Report saved to {filepath}")
    return filepath


def save_displacements_csv(results: dict, tier_name: str = "phones", label: str = "") -> str:
    """
    Save per-boundary displacement data as a CSV file in outputs/reports/.

    Useful for downstream analysis or visualisation in R, pandas, etc.

    Returns
    -------
    str : Path to the saved CSV file.
    """
    reports_dir = get_reports_dir()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    suffix = f"_{label}" if label else ""
    filename = f"displacements_{tier_name}{suffix}_{timestamp}.csv"
    filepath = os.path.join(reports_dir, filename)

    bd = results["boundary_displacement"]
    displacements = bd["displacements_ms"]

    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["boundary_index", "displacement_ms", "within_10ms", "within_25ms", "within_50ms"])
        for i, d in enumerate(displacements):
            writer.writerow([
                i,
                round(d, 3),
                int(d <= 10),
                int(d <= 25),
                int(d <= 50),
            ])

    logger.info(f"Displacement CSV saved to {filepath}")
    return filepath
