#!/usr/bin/env python3
"""
rank.py — Main entry point for the Intelligent Candidate Discovery pipeline.

Usage:
    python rank.py --candidates ./candidates.jsonl --out ./submission.csv

This is the ranking step that must run within:
  - 5 minutes wall-clock
  - 16 GB RAM
  - CPU only, no GPU
  - No network calls

Architecture:
  Stage 1: Hard Filter    → Eliminate obviously irrelevant candidates
  Stage 2: Feature Score  → Multi-dimensional scoring for remaining candidates
  Stage 3: Honeypot Check → Flag impossible profiles
  Stage 4: Rank           → Composite scoring + sort
  Stage 5: Reasoning      → Generate fact-grounded justifications
  Output:  CSV            → submission.csv with top 100
"""

import argparse
import sys
import time
import os
from typing import List, Dict, Any

from utils import load_candidates, write_submission_csv
from filters import passes_hard_filters
from scorer import compute_final_score, rank_candidates
from reasoning import generate_all_reasonings


def main():
    parser = argparse.ArgumentParser(
        description="Intelligent Candidate Discovery & Ranking Pipeline"
    )
    parser.add_argument(
        "--candidates", "-c",
        required=True,
        help="Path to candidates.jsonl or candidates.jsonl.gz"
    )
    parser.add_argument(
        "--out", "-o",
        default="submission.csv",
        help="Output CSV path (default: submission.csv)"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Print detailed progress"
    )
    args = parser.parse_args()

    print("=" * 60)
    print("  Intelligent Candidate Discovery & Ranking Pipeline")
    print("  RedRob INDIA.RUNS Challenge")
    print("=" * 60)

    start_time = time.time()

    # ── Stage 1: Load & Filter ─────────────────────────────────────────
    print("\n[Stage 1] Loading candidates and applying hard filters...")
    stage1_start = time.time()

    shortlisted = []
    total_loaded = 0
    filtered_out = 0

    for candidate in load_candidates(args.candidates):
        total_loaded += 1

        if total_loaded % 10000 == 0:
            elapsed = time.time() - stage1_start
            print(f"  Processed {total_loaded:,} candidates ({elapsed:.1f}s)...")

        if passes_hard_filters(candidate):
            shortlisted.append(candidate)
        else:
            filtered_out += 1

    stage1_time = time.time() - stage1_start
    print(f"  ✓ Loaded {total_loaded:,} candidates in {stage1_time:.1f}s")
    print(f"  ✓ Shortlisted: {len(shortlisted):,} | Filtered out: {filtered_out:,}")

    if len(shortlisted) < 100:
        print(f"\n  [WARN] Only {len(shortlisted)} candidates passed filters!")
        print("  Relaxing filters to ensure we have enough candidates...")
        # If too few pass, include all and let scoring handle it
        shortlisted = []
        for candidate in load_candidates(args.candidates):
            shortlisted.append(candidate)

    # ── Stage 2 & 3: Score (features + behavioral + honeypot) ─────────
    print(f"\n[Stage 2-3] Scoring {len(shortlisted):,} candidates...")
    stage2_start = time.time()

    scored: List[Dict[str, Any]] = []
    honeypots_flagged = 0

    for i, candidate in enumerate(shortlisted):
        if (i + 1) % 5000 == 0:
            elapsed = time.time() - stage2_start
            print(f"  Scored {i + 1:,}/{len(shortlisted):,} ({elapsed:.1f}s)...")

        result = compute_final_score(candidate)
        scored.append(result)

        if result["honeypot_score"] > 0.5:
            honeypots_flagged += 1

    stage2_time = time.time() - stage2_start
    print(f"  ✓ Scored {len(scored):,} candidates in {stage2_time:.1f}s")
    print(f"  ✓ Honeypots flagged: {honeypots_flagged}")

    # ── Stage 4: Rank ─────────────────────────────────────────────────
    print("\n[Stage 4] Ranking top 100...")
    stage4_start = time.time()

    top_100 = rank_candidates(scored)

    # Check honeypot rate in top 100
    honeypots_in_top100 = sum(1 for c in top_100 if c["honeypot_score"] > 0.5)
    print(f"  ✓ Honeypots in top 100: {honeypots_in_top100} ({honeypots_in_top100}%)")
    if honeypots_in_top100 > 10:
        print("  [WARN] Honeypot rate > 10%! Risk of disqualification!")

    stage4_time = time.time() - stage4_start
    print(f"  ✓ Ranked in {stage4_time:.1f}s")

    # ── Stage 5: Generate Reasoning ───────────────────────────────────
    print("\n[Stage 5] Generating reasoning for top 100...")
    stage5_start = time.time()

    top_100 = generate_all_reasonings(top_100)

    stage5_time = time.time() - stage5_start
    print(f"  ✓ Reasoning generated in {stage5_time:.1f}s")

    # ── Output ────────────────────────────────────────────────────────
    print(f"\n[Output] Writing to {args.out}...")

    # Prepare submission rows
    submission = []
    for entry in top_100:
        submission.append({
            "candidate_id": entry["candidate_id"],
            "rank": entry["rank"],
            "score": entry["final_score"],
            "reasoning": entry["reasoning"],
        })

    write_submission_csv(submission, args.out)

    # ── Summary ───────────────────────────────────────────────────────
    total_time = time.time() - start_time
    print(f"\n{'=' * 60}")
    print(f"  Pipeline complete in {total_time:.1f}s")
    print(f"  Budget: 300s | Used: {total_time:.1f}s | Remaining: {300 - total_time:.1f}s")
    print(f"{'=' * 60}")

    # Print top 10 summary
    print(f"\n  Top 10 candidates:")
    print(f"  {'Rank':<6} {'ID':<16} {'Score':<8} {'Title':<30} {'YoE':<6}")
    print(f"  {'-'*70}")
    for entry in top_100[:10]:
        title = entry["profile"].get("current_title", "?")[:28]
        yoe = entry["profile"].get("years_of_experience", 0)
        print(f"  {entry['rank']:<6} {entry['candidate_id']:<16} {entry['final_score']:.4f}  {title:<30} {yoe:.1f}")

    # Print score distribution
    scores = [e["final_score"] for e in top_100]
    print(f"\n  Score distribution:")
    if len(scores) > 0:
        print(f"    Rank 1:   {scores[0]:.4f}")
    if len(scores) >= 10:
        print(f"    Rank 10:  {scores[9]:.4f}")
    if len(scores) >= 50:
        print(f"    Rank 50:  {scores[49]:.4f}")
    if len(scores) > 0:
        print(f"    Rank {len(scores)}: {scores[-1]:.4f}")
        print(f"    Range:    {scores[-1]:.4f} - {scores[0]:.4f}")

    if args.verbose:
        print(f"\n  Memory usage: ~{_get_memory_mb():.0f} MB")

    return 0


def _get_memory_mb():
    """Get current process memory usage in MB."""
    try:
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 * 1024)
    except (ImportError, AttributeError):
        return 0


if __name__ == "__main__":
    sys.exit(main())
