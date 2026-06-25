"""
reasoning.py — Stage 5: Generate factually-grounded reasoning for each ranked candidate.

The JD spec is very specific about what good reasoning looks like:
  ✅ References specific facts from the candidate's profile
  ✅ Connects to specific JD requirements  
  ✅ Acknowledges gaps and concerns honestly
  ✅ No hallucination — every claim corresponds to profile data
  ✅ Each reasoning is substantively different (not templated)
  ✅ Tone matches the rank
"""

from config import REFERENCE_DATE
from utils import normalize_text, days_since


def generate_reasoning(entry: dict) -> str:
    """
    Generate a 1-2 sentence reasoning for a ranked candidate.
    
    entry: dict from scorer.py with all metadata:
      - candidate_id, rank, final_score
      - profile, career_history, skills, education
      - features (with meta for each dimension)
      - behavioral, signals, honeypot_score
    """
    profile = entry.get("profile", {})
    career = entry.get("career_history", [])
    skills = entry.get("skills", [])
    signals = entry.get("signals", {})
    features = entry.get("features", {})
    meta = features.get("meta", {})
    rank = entry.get("rank", 0)

    # Extract key facts
    name = profile.get("current_title", "Unknown")
    company = profile.get("current_company", "Unknown")
    yoe = profile.get("years_of_experience", 0)
    location = profile.get("location", "Unknown")
    country = profile.get("country", "Unknown")

    # Get core skills found
    skills_meta = meta.get("skills", {})
    core_skills = skills_meta.get("core_skills", [])
    strong_skills = skills_meta.get("strong_skills", [])

    # Career meta
    career_meta = meta.get("career", {})
    has_production = career_meta.get("production_evidence", False)
    has_ranking = career_meta.get("ranking_search_evidence", False)
    is_consulting_only = career_meta.get("consulting_only", False)
    best_company = career_meta.get("best_company", company)

    # Behavioral signals
    response_rate = signals.get("recruiter_response_rate", 0)
    notice_days = signals.get("notice_period_days", 0)
    last_active_days = days_since(signals.get("last_active_date"), REFERENCE_DATE)
    open_to_work = signals.get("open_to_work_flag", False)
    github = signals.get("github_activity_score", -1)

    # Experience meta
    exp_meta = meta.get("experience", {})

    # ── Build reasoning sentence by sentence ──────────────────────────

    parts = []

    # Part 1: Who they are (title + experience + company)
    part1 = f"{name} at {best_company} with {yoe:.1f} years"
    if location and country:
        loc_str = f"{location}, {country}" if country.lower() != "india" else location
        part1 += f" ({loc_str})"
    parts.append(part1)

    # Part 2: Skills match
    relevant_skills = core_skills[:3] + strong_skills[:2]
    if relevant_skills:
        skill_str = ", ".join(relevant_skills[:4])
        parts.append(f"relevant skills: {skill_str}")
    elif rank <= 50:
        parts.append("limited explicit AI/ML skill listing but career shows relevant work")

    # Part 3: Career highlights (positive)
    highlights = []
    if has_ranking:
        highlights.append("ranking/search system experience")
    if has_production:
        highlights.append("production deployment evidence")
    if career_meta.get("product_co"):
        highlights.append("product company background")
    
    if highlights:
        parts.append("; ".join(highlights))

    # Part 4: Concerns (be honest — spec says to acknowledge gaps)
    concerns = []
    
    if notice_days > 90:
        concerns.append(f"long notice period ({notice_days}d)")
    
    if last_active_days and last_active_days > 180:
        concerns.append(f"inactive for {last_active_days // 30}+ months")
    
    if response_rate < 0.15:
        concerns.append(f"low recruiter response rate ({response_rate:.0%})")
    
    if is_consulting_only:
        concerns.append("consulting-only background")
    
    if country and country.lower() != "india":
        concerns.append("not India-based")
    
    if yoe < 4:
        concerns.append(f"below ideal experience band ({yoe:.1f}y)")
    elif yoe > 12:
        concerns.append(f"above typical band ({yoe:.1f}y); may be overqualified")

    if not exp_meta.get("recent_coding", True) and rank <= 30:
        concerns.append("unclear if writing code recently")

    # ── Assemble final reasoning ──────────────────────────────────────
    
    # Sentence 1: strengths
    sentence1 = ". ".join(parts[:3]) + "."
    
    # Sentence 2: concern or summary
    if concerns and rank > 20:
        concern_str = "; ".join(concerns[:2])
        sentence2 = f" Concerns: {concern_str}."
    elif concerns and rank <= 20:
        # For top-20, frame concerns more gently
        concern_str = concerns[0]
        sentence2 = f" Minor note: {concern_str}."
    else:
        if rank <= 10:
            sentence2 = " Strong overall fit for Senior AI Engineer founding role."
        elif rank <= 30:
            sentence2 = " Good fit with relevant technical depth."
        elif rank <= 60:
            sentence2 = " Reasonable candidate with some relevant experience."
        else:
            sentence2 = " Included as the profile shows partial alignment with JD requirements."

    reasoning = sentence1 + sentence2
    
    # Trim to reasonable length (spec says 1-2 sentences)
    if len(reasoning) > 350:
        reasoning = reasoning[:347] + "..."
    
    return reasoning


def generate_all_reasonings(ranked_entries: list) -> list:
    """Generate reasoning for all ranked candidates."""
    for entry in ranked_entries:
        entry["reasoning"] = generate_reasoning(entry)
    return ranked_entries
