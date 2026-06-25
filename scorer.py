"""
scorer.py — Stage 4: Composite scoring and final ranking.

Combines feature scores with behavioral engagement multiplier
and honeypot penalty to produce a final ranked list.
"""

from config import WEIGHTS, BEHAVIORAL_WEIGHTS, REFERENCE_DATE
from utils import clamp, days_since, safe_get
from features import compute_all_features
from honeypot import compute_honeypot_score


def compute_behavioral_score(signals: dict) -> float:
    """
    Compute the behavioral engagement multiplier from redrob_signals.
    This captures whether a candidate is actually reachable and responsive.
    
    JD says: "A perfect-on-paper candidate who hasn't logged in for 6 months
    and has a 5% recruiter response rate is, for hiring purposes, not actually
    available. Down-weight them appropriately."
    """
    # 1. Recency (last_active_date)
    last_active_days = days_since(signals.get("last_active_date"), REFERENCE_DATE)
    if last_active_days is None:
        recency = 0.3
    elif last_active_days <= 7:
        recency = 1.0
    elif last_active_days <= 30:
        recency = 0.9
    elif last_active_days <= 90:
        recency = 0.7
    elif last_active_days <= 180:
        recency = 0.4
    else:
        recency = 0.1  # 6+ months inactive — JD explicitly flags this

    # 2. Recruiter response rate
    response_rate = signals.get("recruiter_response_rate", 0.0)

    # 3. Interview completion rate
    interview_rate = signals.get("interview_completion_rate", 0.5)

    # 4. Open to work
    open_to_work = 1.0 if signals.get("open_to_work_flag", False) else 0.3

    # 5. Notice period
    notice_days = signals.get("notice_period_days", 90)
    if notice_days <= 15:
        notice_score = 1.0
    elif notice_days <= 30:
        notice_score = 0.9  # JD: "We'd love sub-30-day notice"
    elif notice_days <= 60:
        notice_score = 0.7
    elif notice_days <= 90:
        notice_score = 0.5
    else:
        notice_score = 0.3  # JD: "30+ day notice candidates... bar gets higher"

    # 6. Profile completeness
    completeness = signals.get("profile_completeness_score", 50) / 100.0

    # 7. GitHub activity
    github = signals.get("github_activity_score", -1)
    if github < 0:
        github_score = 0.4  # No GitHub linked — not terrible
    else:
        github_score = min(1.0, github / 60.0)  # 60+ = full score

    # 8. Verification signals
    verified = 0
    if signals.get("verified_email", False):
        verified += 0.4
    if signals.get("verified_phone", False):
        verified += 0.3
    if signals.get("linkedin_connected", False):
        verified += 0.3

    # Weighted combination
    behavioral = (
        BEHAVIORAL_WEIGHTS["recency"] * recency +
        BEHAVIORAL_WEIGHTS["response_rate"] * response_rate +
        BEHAVIORAL_WEIGHTS["interview_completion"] * interview_rate +
        BEHAVIORAL_WEIGHTS["open_to_work"] * open_to_work +
        BEHAVIORAL_WEIGHTS["notice_period"] * notice_score +
        BEHAVIORAL_WEIGHTS["profile_completeness"] * completeness +
        BEHAVIORAL_WEIGHTS["github_activity"] * github_score +
        BEHAVIORAL_WEIGHTS["verification"] * verified
    )

    return clamp(behavioral)


def compute_final_score(candidate: dict) -> dict:
    """
    Compute the final composite score for a candidate.
    Returns a dict with the score and all metadata needed for reasoning.
    """
    # Feature scores
    features = compute_all_features(candidate)
    
    # Behavioral score
    signals = candidate.get("redrob_signals", {})
    behavioral = compute_behavioral_score(signals)
    
    # Honeypot penalty
    honeypot_score = compute_honeypot_score(candidate)
    honeypot_penalty = 1.0 - (honeypot_score * 0.9)  # Max 90% penalty
    
    # Weighted composite
    composite = (
        WEIGHTS["title_fit"] * features["title_fit"] +
        WEIGHTS["skills_match"] * features["skills_match"] +
        WEIGHTS["career_quality"] * features["career_quality"] +
        WEIGHTS["experience_depth"] * features["experience_depth"] +
        WEIGHTS["behavioral"] * behavioral +
        WEIGHTS["location_fit"] * features["location_fit"] +
        WEIGHTS["education"] * features["education"]
    )
    
    # Apply honeypot penalty multiplicatively
    final = composite * honeypot_penalty
    
    return {
        "candidate_id": candidate.get("candidate_id", ""),
        "final_score": clamp(final),
        "features": features,
        "behavioral": behavioral,
        "honeypot_score": honeypot_score,
        "honeypot_penalty": honeypot_penalty,
        "signals": signals,
        "profile": candidate.get("profile", {}),
        "career_history": candidate.get("career_history", []),
        "skills": candidate.get("skills", []),
        "education": candidate.get("education", []),
    }


def rank_candidates(scored_candidates: list) -> list:
    """
    Sort candidates by final_score descending, take top 100,
    assign ranks 1-100, handle ties with candidate_id ascending.
    """
    # Round final scores to 4 decimals BEFORE sorting to ensure tie-breaks
    # happen identically to how the CSV validator sees them.
    for entry in scored_candidates:
        entry["final_score"] = round(entry["final_score"], 4)
        
    # Sort by score desc, then by candidate_id asc for tiebreaking
    scored_candidates.sort(
        key=lambda x: (-x["final_score"], x["candidate_id"])
    )
    
    # Take top 100
    top_100 = scored_candidates[:100]
    
    # Assign ranks
    for i, entry in enumerate(top_100):
        entry["rank"] = i + 1
    
    return top_100
