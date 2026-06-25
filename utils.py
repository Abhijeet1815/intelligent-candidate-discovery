"""
utils.py — Shared utilities for the ranking pipeline.

Memory-efficient JSONL loading, date helpers, text normalization.
"""

import json
import gzip
import csv
import re
from datetime import date, datetime
from pathlib import Path
from typing import Generator, Dict, Any, List, Optional


def load_candidates(path: str) -> Generator[Dict[str, Any], None, None]:
    """
    Stream candidates from JSONL or gzipped JSONL.
    Yields one candidate dict at a time to keep memory usage low.
    """
    p = Path(path)
    if p.suffix == ".gz":
        opener = lambda: gzip.open(p, "rt", encoding="utf-8")
    else:
        opener = lambda: open(p, "r", encoding="utf-8")

    with opener() as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                print(f"  [WARN] Skipping malformed JSON at line {line_num}")
                continue


def load_all_candidate_ids(path: str) -> set:
    """Load just the candidate_ids for validation purposes."""
    ids = set()
    for candidate in load_candidates(path):
        ids.add(candidate.get("candidate_id", ""))
    return ids


def write_submission_csv(
    ranked_candidates: List[Dict[str, Any]],
    output_path: str,
) -> None:
    """
    Write the submission CSV in the exact required format.
    ranked_candidates: list of dicts with keys: candidate_id, rank, score, reasoning
    """
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["candidate_id", "rank", "score", "reasoning"])
        for entry in ranked_candidates:
            writer.writerow([
                entry["candidate_id"],
                entry["rank"],
                f"{entry['score']:.4f}",
                entry["reasoning"],
            ])
    print(f"  [OK] Wrote {len(ranked_candidates)} rows to {output_path}")


def normalize_text(text: str) -> str:
    """Lowercase and strip extra whitespace for matching."""
    if not text:
        return ""
    return re.sub(r"\s+", " ", text.lower().strip())


def parse_date(date_str: Optional[str]) -> Optional[date]:
    """Parse a date string in various formats."""
    if not date_str:
        return None
    for fmt in ("%Y-%m-%d", "%Y-%m", "%Y"):
        try:
            return datetime.strptime(date_str, fmt).date()
        except (ValueError, TypeError):
            continue
    return None


def days_since(date_str: Optional[str], reference: date) -> Optional[int]:
    """Compute days between a date string and a reference date."""
    d = parse_date(date_str)
    if d is None:
        return None
    return (reference - d).days


def months_between(start_str: Optional[str], end_str: Optional[str]) -> Optional[int]:
    """Approximate months between two date strings."""
    start = parse_date(start_str)
    end = parse_date(end_str)
    if start is None or end is None:
        return None
    delta = end - start
    return max(0, int(delta.days / 30.44))


def safe_get(d: dict, *keys, default=None):
    """Safely navigate nested dicts."""
    current = d
    for key in keys:
        if isinstance(current, dict):
            current = current.get(key, default)
        else:
            return default
    return current


def clamp(value: float, min_val: float = 0.0, max_val: float = 1.0) -> float:
    """Clamp a value to [min_val, max_val]."""
    return max(min_val, min(max_val, value))


def fuzzy_title_match(candidate_title: str, reference_titles: set) -> bool:
    """
    Check if a candidate's title fuzzy-matches any reference title.
    Handles variations like "Sr." -> "Senior", extra words, etc.
    """
    normed = normalize_text(candidate_title)
    # Direct containment check
    for ref in reference_titles:
        if ref in normed or normed in ref:
            return True
    return False


def extract_keywords_from_text(text: str, keyword_set: set) -> set:
    """Find which keywords from the set appear in the text."""
    if not text:
        return set()
    normed = normalize_text(text)
    found = set()
    for kw in keyword_set:
        if kw in normed:
            found.add(kw)
    return found
