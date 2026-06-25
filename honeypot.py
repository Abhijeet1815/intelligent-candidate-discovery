"""
honeypot.py — Stage 3: Honeypot detection.

The dataset contains ~80 honeypot candidates with subtly impossible profiles.
Examples from the spec:
  - "8 years of experience at a company founded 3 years ago"
  - "'Expert' proficiency in 10 skills with 0 years used"

Submissions with honeypot rate > 10% in top 100 are DISQUALIFIED.
A good ranking system should naturally avoid them, but we add explicit checks.
"""

from config import REFERENCE_DATE
from utils import normalize_text, parse_date, days_since


def compute_honeypot_score(candidate: dict) -> float:
    """
    Return a honeypot suspicion score in [0, 1].
    0 = definitely clean, 1 = almost certainly a honeypot.
    Candidates with score > 0.5 should be flagged.
    """
    flags = []
    weights = []

    profile = candidate.get("profile", {})
    career = candidate.get("career_history", [])
    skills = candidate.get("skills", [])
    signals = candidate.get("redrob_signals", {})

    # ── Check 1: Expert skill inflation ────────────────────────────────
    # Honeypot: "expert" in 10+ skills with 0 duration_months
    expert_no_duration = 0
    expert_count = 0
    total_skills = len(skills)

    for skill in skills:
        prof = skill.get("proficiency", "")
        duration = skill.get("duration_months", 0)
        endorsements = skill.get("endorsements", 0)

        if prof == "expert":
            expert_count += 1
            if duration == 0:
                expert_no_duration += 1

    if expert_count >= 8 and expert_no_duration >= 5:
        flags.append(("expert_inflation", 0.8))
    elif expert_count >= 10:
        # Having 10+ expert skills is suspicious by itself
        flags.append(("too_many_experts", 0.5))

    # ── Check 2: Experience-tenure impossibility ──────────────────────
    # Check if claimed duration at a company exceeds plausible timeframe
    yoe = profile.get("years_of_experience", 0)
    total_career_months = sum(r.get("duration_months", 0) for r in career)
    yoe_months = yoe * 12

    # If total career months is drastically more than years_of_experience
    if total_career_months > yoe_months * 1.5 + 24:  # Some overlap is normal
        flags.append(("career_duration_mismatch", 0.6))

    # ── Check 3: Timeline impossibility ───────────────────────────────
    # Check for career entries that overlap impossibly or have impossible dates
    for role in career:
        start = parse_date(role.get("start_date"))
        end = parse_date(role.get("end_date"))
        duration = role.get("duration_months", 0)
        is_current = role.get("is_current", False)

        if start and end and not is_current:
            actual_months = max(0, (end - start).days / 30.44)
            # If claimed duration is way off from actual date range
            if duration > 0 and abs(actual_months - duration) > 24:
                flags.append(("duration_date_mismatch", 0.5))
                break

        # Future start dates
        if start and start > REFERENCE_DATE:
            flags.append(("future_start_date", 0.7))
            break

    # ── Check 4: Skill-career mismatch ────────────────────────────────
    # Skills that make no sense with the career history
    # E.g., all career is in marketing but skills list is full of ML terms
    career_text = " ".join(
        normalize_text(r.get("description", "") + " " + r.get("title", ""))
        for r in career
    )

    ml_skills = sum(
        1 for s in skills
        if normalize_text(s.get("name", "")) in {
            "machine learning", "deep learning", "nlp", "pytorch", "tensorflow",
            "transformers", "bert", "gpt", "embeddings", "neural networks",
            "reinforcement learning", "computer vision",
        }
    )

    ml_career_evidence = any(
        kw in career_text
        for kw in ["machine learning", "ml", "ai", "deep learning", "model",
                    "neural", "embedding", "nlp", "data science"]
    )

    if ml_skills >= 5 and not ml_career_evidence:
        flags.append(("skills_career_disconnect", 0.6))

    # ── Check 5: Impossibly perfect profile ──────────────────────────
    # Perfect scores across everything with suspicious consistency
    completeness = signals.get("profile_completeness_score", 0)
    response_rate = signals.get("recruiter_response_rate", 0)
    interview_rate = signals.get("interview_completion_rate", 0)
    offer_rate = signals.get("offer_acceptance_rate", -1)
    github = signals.get("github_activity_score", -1)

    perfect_signals = 0
    if completeness == 100:
        perfect_signals += 1
    if response_rate == 1.0:
        perfect_signals += 1
    if interview_rate == 1.0:
        perfect_signals += 1
    if offer_rate == 1.0:
        perfect_signals += 1
    if github == 100:
        perfect_signals += 1

    if perfect_signals >= 4:
        flags.append(("too_perfect", 0.5))

    # ── Check 6: Assessment score vs skill proficiency mismatch ──────
    # If they claim "expert" but assessment score is very low
    assessments = signals.get("skill_assessment_scores", {})
    assessment_mismatches = 0
    for skill in skills:
        name = skill.get("name", "")
        prof = skill.get("proficiency", "")
        if name in assessments and prof == "expert":
            score = assessments[name]
            if score < 30:  # Claims expert but scored < 30 on assessment
                assessment_mismatches += 1

    if assessment_mismatches >= 3:
        flags.append(("assessment_mismatch", 0.6))

    # ── Compute final honeypot score ─────────────────────────────────
    if not flags:
        return 0.0

    # Take the max flag weight and add diminishing returns for additional flags
    sorted_flags = sorted(flags, key=lambda x: x[1], reverse=True)
    score = sorted_flags[0][1]
    for i, (_, w) in enumerate(sorted_flags[1:], 1):
        score += w * (0.3 ** i)  # Diminishing returns

    return min(1.0, score)


def is_likely_honeypot(candidate: dict, threshold: float = 0.5) -> bool:
    """Simple boolean check for honeypot."""
    return compute_honeypot_score(candidate) >= threshold
