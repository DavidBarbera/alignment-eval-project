"""
Main entry point for the forced alignment evaluation tool.

Usage:
    python -m src.main --demo
    python -m src.main --ref data/reference.TextGrid --hyp data/hypothesis.TextGrid --tier phones
"""

import argparse
import textwrap

import numpy as np

from .log_config import setup_logger
from .loader import load_tier_intervals
from .metrics import compute_boundary_displacement, compute_iou, compute_phone_error_rate
from .reporting import print_report, save_report, save_displacements_csv
from .demo import create_demo_textgrids


def evaluate_alignment(
    ref_path: str,
    hyp_path: str,
    tier_name: str = "phones",
    exclude_edges: bool = True,
    exclude_silence_boundaries: bool = False,
) -> dict:
    """
    Run the full evaluation pipeline comparing two TextGrid files.

    Parameters
    ----------
    ref_path : str
        Path to the reference (human-annotated) TextGrid.
    hyp_path : str
        Path to the hypothesis (aligner output) TextGrid.
    tier_name : str
        Name of the tier to evaluate.
    exclude_edges : bool
        Exclude file-start/end boundaries from displacement calculation.
    exclude_silence_boundaries : bool
        Exclude boundaries adjacent to silence from displacement calculation.

    Returns
    -------
    dict containing all metrics.
    """
    logger = setup_logger()
    logger.info(f"Evaluating: ref={ref_path}, hyp={hyp_path}, tier={tier_name}")

    ref_intervals = load_tier_intervals(ref_path, tier_name)
    hyp_intervals = load_tier_intervals(hyp_path, tier_name)

    boundary_results = compute_boundary_displacement(
        ref_intervals, hyp_intervals,
        exclude_edges=exclude_edges,
        exclude_silence=exclude_silence_boundaries,
    )
    iou_results = compute_iou(ref_intervals, hyp_intervals)
    per_results = compute_phone_error_rate(ref_intervals, hyp_intervals)

    return {
        "boundary_displacement": boundary_results,
        "iou": iou_results,
        "phone_error_rate": per_results,
    }


def run_demo():
    """Run the full evaluation on synthetic demo data."""
    logger = setup_logger()
    logger.info("=== Running demo ===")

    ref_path, hyp_path = create_demo_textgrids()

    for tier in ("phones", "words"):
        logger.info(f"--- Evaluating {tier.upper()} tier ---")
        results = evaluate_alignment(ref_path, hyp_path, tier_name=tier)

        print_report(results, tier_name=tier)
        save_report(results, tier_name=tier, label="demo")
        save_displacements_csv(results, tier_name=tier, label="demo")

    # Show programmatic access example
    phone_results = evaluate_alignment(ref_path, hyp_path, tier_name="phones")
    bd = phone_results["boundary_displacement"]
    print("\n--- Programmatic Access Examples ---")
    print(f"  All displacements (ms): {np.round(bd['displacements_ms'], 1)}")
    print(f"  Boundaries within 25ms: {bd['pct_within_25ms']:.0f}%")
    print(f"  Mean IoU: {phone_results['iou']['mean_iou']:.3f}")
    print(f"  Phone Error Rate: {phone_results['phone_error_rate']['per']:.1%}")

    logger.info("=== Demo complete ===")


def main():
    parser = argparse.ArgumentParser(
        description="Evaluate forced alignment quality against a reference TextGrid.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""\
            Examples:
              python -m src.main --demo
              python -m src.main --ref data/ref.TextGrid --hyp data/hyp.TextGrid --tier phones
              python -m src.main --ref data/ref.TextGrid --hyp data/hyp.TextGrid --tier words --save
        """),
    )
    parser.add_argument("--demo", action="store_true", help="Run with built-in demo data")
    parser.add_argument("--ref", type=str, help="Path to reference (gold standard) TextGrid")
    parser.add_argument("--hyp", type=str, help="Path to hypothesis (aligner output) TextGrid")
    parser.add_argument("--tier", type=str, default="phones",
                        help="Tier name to evaluate (default: phones)")
    parser.add_argument("--exclude-silence", action="store_true",
                        help="Exclude boundaries adjacent to silence")
    parser.add_argument("--save", action="store_true",
                        help="Save report and CSV to outputs/reports/")

    args = parser.parse_args()

    if args.demo:
        run_demo()
    elif args.ref and args.hyp:
        logger = setup_logger()
        results = evaluate_alignment(
            args.ref, args.hyp,
            tier_name=args.tier,
            exclude_silence_boundaries=args.exclude_silence,
        )
        print_report(results, tier_name=args.tier)

        if args.save:
            save_report(results, tier_name=args.tier)
            save_displacements_csv(results, tier_name=args.tier)
    else:
        parser.print_help()
        print("\nError: provide either --demo or both --ref and --hyp arguments.")


if __name__ == "__main__":
    main()
