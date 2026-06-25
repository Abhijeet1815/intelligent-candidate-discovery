"""
filters.py — Stage 1: Hard filters to quickly eliminate irrelevant candidates.

The sample_submission.csv is a deliberate trap — it ranks HR Managers, Content Writers,
Graphic Designers, and Accountants at the top. Our filter avoids this by checking
title relevance, experience band, and basic country/industry alignment.

This stage reduces 100K candidates to ~2K-5K for detailed scoring.
"""

from config import (
    BAD_TITLES, TIER1_TITLES, TIER2_TITLES, TIER3_TITLES,
    ACCEPTABLE_EXPERIENCE_MIN, ACCEPTABLE_EXPERIENCE_MAX,
    PREFERRED_COUNTRY,
)
from utils import normalize_text, safe_get


def passes_hard_filters(candidate: dict) -> bool:
    """
    Return True if candidate passes all hard filters.
    These are generous filters — we don't want to miss good candidates.
    The detailed scoring in features.py handles fine-grained ranking.
    """
    profile = candidate.get("profile", {})

    # ── Filter 1: Title relevance ──────────────────────────────────────
    # Reject obviously wrong professions.
    # We check both current_title and the most recent career_history title.
    current_title = normalize_text(profile.get("current_title", ""))

    if _is_clearly_wrong_title(current_title):
        # Check if they have *any* relevant role in career history
        # Some people switch careers — give them a chance if they were once an engineer
        career = candidate.get("career_history", [])
        has_any_relevant_role = False
        for role in career:
            role_title = normalize_text(role.get("title", ""))
            if _is_tech_title(role_title):
                has_any_relevant_role = True
                break
        if not has_any_relevant_role:
            return False

    # ── Filter 2: Experience band ──────────────────────────────────────
    # JD says 5-9 but "we'll seriously consider candidates outside the band"
    # Use generous 2-20 range to not miss edge cases
    yoe = profile.get("years_of_experience", 0)
    if yoe < 2 or yoe > 25:
        return False

    # ── Filter 3: Country / willingness to relocate ────────────────────
    # JD: "Outside India: case-by-case, but we don't sponsor work visas"
    # Keep international candidates but they'll be scored lower
    country = normalize_text(profile.get("country", ""))
    signals = candidate.get("redrob_signals", {})
    willing_to_relocate = signals.get("willing_to_relocate", False)

    # Only hard-reject if clearly not India and not willing to relocate
    # Actually, let's be generous here — just let scoring handle it
    # The JD says "case-by-case" so we shouldn't hard-reject

    # ── Filter 4: Must have at least SOME tech signal ──────────────────
    # Check skills list for any tech-adjacent skill
    skills = candidate.get("skills", [])
    skill_names = {normalize_text(s.get("name", "")) for s in skills}

    # Check career descriptions for tech keywords
    career = candidate.get("career_history", [])
    has_tech_career = False
    for role in career:
        desc = normalize_text(role.get("description", ""))
        title = normalize_text(role.get("title", ""))
        if any(kw in desc or kw in title for kw in [
            "engineer", "developer", "data", "ml", "ai", "machine learning",
            "software", "python", "code", "system", "platform", "api",
            "model", "algorithm", "pipeline", "infrastructure", "backend",
            "frontend", "full stack", "devops", "cloud", "deploy",
            "scientist", "analyst", "architect", "tech",
        ]):
            has_tech_career = True
            break

    # Also check if title itself is tech
    if _is_tech_title(current_title):
        has_tech_career = True

    if not has_tech_career:
        return False

    return True


def _is_clearly_wrong_title(title: str) -> bool:
    """Check if title is clearly not relevant to AI/ML engineering."""
    for bad in BAD_TITLES:
        if bad in title:
            return True
    return False


def _is_tech_title(title: str) -> bool:
    """Check if title is in the tech/engineering domain."""
    tech_keywords = {
        "engineer", "developer", "scientist", "architect",
        "ml", "ai", "machine learning", "artificial intelligence",
        "data", "software", "backend", "frontend", "fullstack",
        "full stack", "devops", "sre", "platform", "infrastructure",
        "nlp", "research", "technical", "tech lead", "cto",
        "founding", "principal", "staff",
    }
    for kw in tech_keywords:
        if kw in title:
            return True
    return False
