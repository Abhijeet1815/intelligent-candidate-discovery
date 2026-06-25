"""
features.py — Stage 2: Multi-dimensional feature extraction and scoring.

Computes six independent feature scores for each candidate:
1. Title & Role Fit (0.25 weight)
2. Skills Match (0.20 weight)  
3. Career Quality (0.20 weight)
4. Experience Depth (0.15 weight)
5. Location Fit (0.05 weight)
6. Education (0.05 weight)

Each score is in [0, 1]. The behavioral signal (0.10 weight) is computed in scorer.py.
"""

from config import (
    CORE_SKILLS, STRONG_SKILLS, SUPPORTING_SKILLS,
    WRONG_DOMAIN_SKILLS, NON_TECH_SKILLS,
    TIER1_TITLES, TIER2_TITLES, TIER3_TITLES, BAD_TITLES,
    CONSULTING_COMPANIES, PRODUCT_COMPANIES,
    PREFERRED_CITIES, TIER1_CITIES, PREFERRED_COUNTRY,
    IDEAL_EXPERIENCE_MIN, IDEAL_EXPERIENCE_MAX,
    ACCEPTABLE_EXPERIENCE_MIN, ACCEPTABLE_EXPERIENCE_MAX,
    PRODUCTION_KEYWORDS, RANKING_SEARCH_KEYWORDS, RESEARCH_ONLY_KEYWORDS,
    REFERENCE_DATE,
)
from utils import (
    normalize_text, clamp, safe_get,
    extract_keywords_from_text, days_since,
)


def compute_all_features(candidate: dict) -> dict:
    """
    Compute all feature scores for a candidate.
    Returns a dict with individual scores and metadata for reasoning.
    """
    profile = candidate.get("profile", {})
    career = candidate.get("career_history", [])
    education = candidate.get("education", [])
    skills = candidate.get("skills", [])
    signals = candidate.get("redrob_signals", {})

    title_score, title_meta = score_title_fit(profile, career)
    skills_score, skills_meta = score_skills_match(skills, career)
    career_score, career_meta = score_career_quality(career, profile)
    experience_score, experience_meta = score_experience_depth(profile, career)
    location_score, location_meta = score_location_fit(profile, signals)
    education_score, education_meta = score_education(education)

    return {
        "title_fit": title_score,
        "skills_match": skills_score,
        "career_quality": career_score,
        "experience_depth": experience_score,
        "location_fit": location_score,
        "education": education_score,
        # Metadata for reasoning generation
        "meta": {
            "title": title_meta,
            "skills": skills_meta,
            "career": career_meta,
            "experience": experience_meta,
            "location": location_meta,
            "education": education_meta,
        },
    }


# ─────────────────────────────────────────────────────────────────────────────
# 1. TITLE & ROLE FIT (weight: 0.25)
# ─────────────────────────────────────────────────────────────────────────────

def score_title_fit(profile: dict, career: list) -> tuple:
    """
    Score based on how well the candidate's title trajectory matches
    "Senior AI Engineer". Checks current title AND career history.
    """
    current_title = normalize_text(profile.get("current_title", ""))
    meta = {"current_title": profile.get("current_title", ""), "best_match": ""}

    # Score current title
    current_score = _title_tier_score(current_title)

    # Also check career history for best role
    best_historical_score = 0.0
    best_historical_title = ""
    for role in career:
        role_title = normalize_text(role.get("title", ""))
        role_score = _title_tier_score(role_title)
        if role_score > best_historical_score:
            best_historical_score = role_score
            best_historical_title = role.get("title", "")

    # Current title matters more (70%), but historical best matters too (30%)
    # This handles career-changers who were once ML engineers
    combined = 0.7 * current_score + 0.3 * best_historical_score
    meta["best_match"] = best_historical_title if best_historical_score > current_score else profile.get("current_title", "")

    # Bonus: title progression showing growth toward AI/ML
    if current_score > best_historical_score and current_score >= 0.7:
        combined = min(1.0, combined + 0.05)  # Growing into the role

    return clamp(combined), meta


def _title_tier_score(title: str) -> float:
    """Score a single title string against our tier system."""
    if not title:
        return 0.0

    # Check Tier 1 (perfect match)
    for t1 in TIER1_TITLES:
        if t1 in title or title in t1:
            return 1.0

    # Check Tier 2 (strong adjacent)
    for t2 in TIER2_TITLES:
        if t2 in title or title in t2:
            return 0.7

    # Check Tier 3 (possible fit)
    for t3 in TIER3_TITLES:
        if t3 in title or title in t3:
            return 0.4

    # Check if it has any tech signal at all
    tech_words = {"engineer", "developer", "scientist", "architect", "technical", "tech"}
    for tw in tech_words:
        if tw in title:
            return 0.3

    # Check bad titles
    for bad in BAD_TITLES:
        if bad in title:
            return 0.0

    return 0.1  # Unknown title, slight benefit of doubt


# ─────────────────────────────────────────────────────────────────────────────
# 2. SKILLS MATCH (weight: 0.20)
# ─────────────────────────────────────────────────────────────────────────────

def score_skills_match(skills: list, career: list) -> tuple:
    """
    Score based on skill overlap with JD requirements.
    Uses a trust-weighted approach: skills with longer duration and more
    endorsements count more. Skills claimed at "expert" with 0 months
    duration are penalized (keyword stuffer signal).
    """
    core_found = []
    strong_found = []
    supporting_found = []
    wrong_domain_count = 0
    non_tech_count = 0
    total_trust_weighted_score = 0.0
    keyword_stuffer_signals = 0

    for skill in skills:
        name = normalize_text(skill.get("name", ""))
        proficiency = skill.get("proficiency", "beginner")
        endorsements = skill.get("endorsements", 0)
        duration = skill.get("duration_months", 0)

        # Proficiency weight
        prof_weight = {"expert": 1.0, "advanced": 0.8, "intermediate": 0.5, "beginner": 0.2}.get(proficiency, 0.2)

        # Trust multiplier: penalize skills with high proficiency but no evidence
        trust = 1.0
        if proficiency in ("expert", "advanced") and duration == 0 and endorsements == 0:
            trust = 0.1  # Highly suspicious
            keyword_stuffer_signals += 1
        elif duration > 0:
            # More duration = more trust (normalized: 24+ months = full trust)
            trust = min(1.0, duration / 24.0)
            if endorsements > 5:
                trust = min(1.0, trust + 0.2)

        weighted_value = prof_weight * trust

        if name in CORE_SKILLS or any(cs in name for cs in CORE_SKILLS):
            core_found.append((name, weighted_value))
            total_trust_weighted_score += weighted_value * 3.0  # 3x weight for core
        elif name in STRONG_SKILLS or any(ss in name for ss in STRONG_SKILLS):
            strong_found.append((name, weighted_value))
            total_trust_weighted_score += weighted_value * 2.0  # 2x weight for strong
        elif name in SUPPORTING_SKILLS or any(sp in name for sp in SUPPORTING_SKILLS):
            supporting_found.append((name, weighted_value))
            total_trust_weighted_score += weighted_value * 1.0
        elif name in WRONG_DOMAIN_SKILLS or any(wd in name for wd in WRONG_DOMAIN_SKILLS):
            wrong_domain_count += 1
        elif name in NON_TECH_SKILLS or any(nt in name for nt in NON_TECH_SKILLS):
            non_tech_count += 1

    # Also extract skills evidence from career descriptions
    career_skills_evidence = 0.0
    for role in career:
        desc = normalize_text(role.get("description", ""))
        ranking_kws = extract_keywords_from_text(desc, RANKING_SEARCH_KEYWORDS)
        production_kws = extract_keywords_from_text(desc, PRODUCTION_KEYWORDS)
        if ranking_kws:
            career_skills_evidence += len(ranking_kws) * 0.15
        if production_kws:
            career_skills_evidence += len(production_kws) * 0.05

    career_skills_evidence = min(1.0, career_skills_evidence)

    # Compute final score
    # Normalize the trust-weighted score (max realistic: ~15 for someone with 5 core + 5 strong)
    normalized_skill_score = min(1.0, total_trust_weighted_score / 12.0)

    # Combine explicit skills + career evidence
    combined = 0.6 * normalized_skill_score + 0.4 * career_skills_evidence

    # Penalties
    if wrong_domain_count > 3 and len(core_found) == 0:
        combined *= 0.3  # Mostly CV/speech person with no NLP/retrieval skills
    if non_tech_count > 3:
        combined *= 0.5  # Has lots of non-tech skills
    if keyword_stuffer_signals > 5:
        combined *= 0.4  # Likely a keyword stuffer

    meta = {
        "core_skills": [s[0] for s in core_found[:5]],
        "strong_skills": [s[0] for s in strong_found[:5]],
        "career_evidence": career_skills_evidence > 0.3,
        "keyword_stuffer_signals": keyword_stuffer_signals,
    }

    return clamp(combined), meta


# ─────────────────────────────────────────────────────────────────────────────
# 3. CAREER QUALITY (weight: 0.20)
# ─────────────────────────────────────────────────────────────────────────────

def score_career_quality(career: list, profile: dict) -> tuple:
    """
    Score based on career trajectory:
    - Product vs consulting companies
    - Tenure stability (not title-chasing)
    - Industry relevance
    - Production deployment evidence in descriptions
    """
    if not career:
        return 0.1, {"product_co": False, "consulting_only": True, "production_evidence": False}

    product_company_count = 0
    consulting_company_count = 0
    relevant_industry_count = 0
    production_evidence_count = 0
    ranking_search_evidence = 0
    total_roles = len(career)
    short_stints = 0  # < 18 months (title-chaser signal)
    research_only_signals = 0

    best_role_desc = ""
    best_role_title = ""

    for role in career:
        company = normalize_text(role.get("company", ""))
        title = normalize_text(role.get("title", ""))
        industry = normalize_text(role.get("industry", ""))
        desc = normalize_text(role.get("description", ""))
        duration = role.get("duration_months", 0)
        is_current = role.get("is_current", False)

        # Company type
        if any(pc in company for pc in PRODUCT_COMPANIES):
            product_company_count += 1
        if any(cc in company for cc in CONSULTING_COMPANIES):
            consulting_company_count += 1

        # Industry relevance
        relevant_industries = {
            "technology", "software", "internet", "ai", "machine learning",
            "saas", "fintech", "e-commerce", "ecommerce",
        }
        if any(ri in industry for ri in relevant_industries):
            relevant_industry_count += 1

        # Tenure (skip current role for tenure check)
        if not is_current and duration > 0 and duration < 18:
            short_stints += 1

        # Production evidence in descriptions
        prod_kws = extract_keywords_from_text(desc, PRODUCTION_KEYWORDS)
        if prod_kws:
            production_evidence_count += 1

        rank_kws = extract_keywords_from_text(desc, RANKING_SEARCH_KEYWORDS)
        if rank_kws:
            ranking_search_evidence += 1
            if not best_role_desc:
                best_role_desc = role.get("description", "")
                best_role_title = role.get("title", "")

        # Research-only signals
        research_kws = extract_keywords_from_text(desc, RESEARCH_ONLY_KEYWORDS)
        if research_kws and not prod_kws:
            research_only_signals += 1

    # Compute sub-scores
    # Product company experience
    product_score = min(1.0, product_company_count / 2.0)  # 2+ product companies = full score
    if consulting_company_count == total_roles and total_roles > 0:
        product_score = 0.15  # All consulting = big penalty but not zero

    # Industry relevance
    industry_score = min(1.0, relevant_industry_count / max(1, total_roles))

    # Tenure stability (JD: "Title-chasers... we're not a fit")
    if total_roles > 1:
        short_ratio = short_stints / (total_roles - 1)  # Exclude current
        tenure_score = 1.0 - (short_ratio * 0.8)
    else:
        tenure_score = 0.7  # Single role, moderate score

    # Production evidence
    prod_score = min(1.0, production_evidence_count / 2.0)

    # Ranking/search evidence (BIG bonus — this is exactly what the JD wants)
    ranking_bonus = min(0.3, ranking_search_evidence * 0.15)

    # Research-only penalty
    research_penalty = 0.0
    if research_only_signals > 0 and production_evidence_count == 0:
        research_penalty = 0.4  # JD: "purely research without production = won't move forward"

    combined = (
        0.25 * product_score +
        0.20 * industry_score +
        0.20 * tenure_score +
        0.25 * prod_score +
        ranking_bonus -
        research_penalty
    )

    meta = {
        "product_co": product_company_count > 0,
        "consulting_only": consulting_company_count == total_roles and total_roles > 0,
        "production_evidence": production_evidence_count > 0,
        "ranking_search_evidence": ranking_search_evidence > 0,
        "best_role": best_role_title or profile.get("current_title", ""),
        "best_company": career[0].get("company", "") if career else "",
        "short_stints": short_stints,
    }

    return clamp(combined + 0.1), meta  # +0.1 baseline so nobody gets zero


# ─────────────────────────────────────────────────────────────────────────────
# 4. EXPERIENCE DEPTH (weight: 0.15)
# ─────────────────────────────────────────────────────────────────────────────

def score_experience_depth(profile: dict, career: list) -> tuple:
    """
    Score based on years of experience and depth of ML/AI work.
    JD says 5-9 years ideal, but flexible.
    """
    yoe = profile.get("years_of_experience", 0)
    meta = {"years": yoe}

    # Experience band score
    if IDEAL_EXPERIENCE_MIN <= yoe <= IDEAL_EXPERIENCE_MAX:
        band_score = 1.0
    elif ACCEPTABLE_EXPERIENCE_MIN <= yoe < IDEAL_EXPERIENCE_MIN:
        # 3-4 years: linear ramp up
        band_score = 0.5 + 0.5 * (yoe - ACCEPTABLE_EXPERIENCE_MIN) / (IDEAL_EXPERIENCE_MIN - ACCEPTABLE_EXPERIENCE_MIN)
    elif IDEAL_EXPERIENCE_MAX < yoe <= ACCEPTABLE_EXPERIENCE_MAX:
        # 10-15 years: slight decay (they might be too senior/management)
        band_score = 1.0 - 0.3 * (yoe - IDEAL_EXPERIENCE_MAX) / (ACCEPTABLE_EXPERIENCE_MAX - IDEAL_EXPERIENCE_MAX)
    else:
        band_score = 0.2

    # Check if recent roles involve actual coding (JD: "hasn't written production code in 18 months")
    recent_coding = False
    if career:
        current_role = career[0]  # Assuming sorted most-recent first
        desc = normalize_text(current_role.get("description", ""))
        coding_keywords = {
            "code", "coding", "implement", "built", "developed", "wrote",
            "python", "system", "pipeline", "model", "algorithm",
            "deployed", "shipped", "architecture",
        }
        if any(kw in desc for kw in coding_keywords):
            recent_coding = True

    coding_score = 0.8 if recent_coding else 0.4

    combined = 0.6 * band_score + 0.4 * coding_score
    meta["recent_coding"] = recent_coding

    return clamp(combined), meta


# ─────────────────────────────────────────────────────────────────────────────
# 5. LOCATION FIT (weight: 0.05)
# ─────────────────────────────────────────────────────────────────────────────

def score_location_fit(profile: dict, signals: dict) -> tuple:
    """
    Score based on location and willingness to relocate.
    JD: Pune/Noida preferred, Tier-1 Indian cities welcome, outside India case-by-case.
    """
    location = normalize_text(profile.get("location", ""))
    country = normalize_text(profile.get("country", ""))
    willing_to_relocate = signals.get("willing_to_relocate", False)

    meta = {"location": profile.get("location", ""), "country": profile.get("country", "")}

    # Check preferred cities
    if any(city in location for city in PREFERRED_CITIES):
        return 1.0, meta

    # Check Tier-1 Indian cities
    if any(city in location for city in TIER1_CITIES):
        return 0.85, meta

    # India, other city
    if country == PREFERRED_COUNTRY or "india" in country:
        if willing_to_relocate:
            return 0.7, meta
        return 0.5, meta

    # Outside India but willing to relocate
    if willing_to_relocate:
        return 0.3, meta

    # Outside India, not willing to relocate
    return 0.15, meta


# ─────────────────────────────────────────────────────────────────────────────
# 6. EDUCATION (weight: 0.05)
# ─────────────────────────────────────────────────────────────────────────────

def score_education(education: list) -> tuple:
    """
    Score based on education relevance.
    CS/ML degree from tier-1 institution is a plus, but not required.
    The JD doesn't emphasize education heavily.
    """
    if not education:
        return 0.4, {"degree": "N/A", "institution": "N/A", "tier": "unknown"}

    best_score = 0.0
    best_meta = {}

    for edu in education:
        field = normalize_text(edu.get("field_of_study", ""))
        degree = normalize_text(edu.get("degree", ""))
        tier = edu.get("tier", "unknown")
        institution = edu.get("institution", "")

        # Field relevance
        cs_ml_fields = {
            "computer science", "cs", "computer engineering",
            "artificial intelligence", "machine learning",
            "data science", "information technology", "it",
            "software engineering", "electronics",
            "electrical engineering", "mathematics", "statistics",
            "computational", "informatics",
        }
        field_relevant = any(f in field for f in cs_ml_fields)

        # Degree level
        degree_weight = 0.5
        if any(d in degree for d in ["m.tech", "mtech", "m.s.", "ms", "master", "msc"]):
            degree_weight = 0.8
        elif any(d in degree for d in ["ph.d", "phd", "doctorate"]):
            degree_weight = 0.9
        elif any(d in degree for d in ["b.tech", "btech", "b.e.", "be", "bachelor", "bsc"]):
            degree_weight = 0.6

        # Tier bonus
        tier_weight = {
            "tier_1": 1.0, "tier_2": 0.8, "tier_3": 0.6,
            "tier_4": 0.4, "unknown": 0.5,
        }.get(tier, 0.5)

        score = 0.4 * (1.0 if field_relevant else 0.3) + 0.3 * degree_weight + 0.3 * tier_weight

        if score > best_score:
            best_score = score
            best_meta = {
                "degree": edu.get("degree", ""),
                "field": edu.get("field_of_study", ""),
                "institution": institution,
                "tier": tier,
            }

    return clamp(best_score), best_meta
