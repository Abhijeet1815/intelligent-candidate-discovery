# Intelligent Candidate Discovery & Ranking

**RedRob INDIA.RUNS — Data & AI Challenge**

A rule-based, multi-signal candidate ranking system that intelligently matches candidates to a Senior AI Engineer job description. Built to understand *what the JD means*, not just match keywords.

## Quick Start

```bash
# No dependencies to install — pure Python 3.8+
python rank.py --candidates ./candidates.jsonl --out ./submission.csv
```

## Architecture

The pipeline uses a 5-stage funnel approach:

```
100K candidates → Hard Filter → Feature Scoring → Honeypot Detection → Ranking → Reasoning → Top 100 CSV
```

### Stage 1: Hard Filtering (~30s)
Eliminates clearly irrelevant candidates (HR Managers, Content Writers, Graphic Designers, etc.) while being generous enough to not miss career-changers. Reduces 100K → ~2K-5K.

### Stage 2: Multi-Dimensional Feature Scoring (~60s)
Computes 6 independent feature scores (each in [0,1]):

| Feature | Weight | What it captures |
|---------|--------|-----------------|
| Title & Role Fit | 0.25 | Title alignment with "Senior AI Engineer" |
| Skills Match | 0.20 | Trust-weighted skill overlap with JD requirements |
| Career Quality | 0.20 | Product vs consulting companies, production evidence, tenure stability |
| Experience Depth | 0.15 | Years in band, recent coding evidence |
| Behavioral Signals | 0.10 | Engagement, responsiveness, availability |
| Location Fit | 0.05 | India-based, preferred cities |
| Education | 0.05 | CS/ML degree, institution tier |

### Stage 3: Honeypot Detection
Flags ~80 candidates with impossible profiles:
- Expert in 10+ skills with 0 months duration
- Career duration exceeding years of experience
- Timeline impossibilities
- Skill-career disconnects

### Stage 4: Composite Ranking
Combines all scores with honeypot penalty. Top 100 selected with deterministic tiebreaking.

### Stage 5: Reasoning Generation
Generates fact-grounded, non-templated 1-2 sentence justifications referencing specific profile data.

## Key Design Decisions

1. **Rule-based over keyword embedding**: The JD explicitly warns that keyword matching is a trap. Our system reasons about title trajectory, career descriptions, and skill trust scores.

2. **Trust-weighted skills**: A skill claimed at "expert" with 0 months duration and 0 endorsements gets heavily penalized vs one with 36 months and 40 endorsements.

3. **Career description analysis**: We parse career descriptions for evidence of production deployment, ranking/search systems, and research-only roles.

4. **Behavioral multiplier**: Follows the JD's advice to down-weight candidates who haven't logged in for 6+ months or have low recruiter response rates.

5. **No external API calls**: Pure Python, no ML model dependencies, runs on CPU in <5 minutes.

## Compute Environment

- **Runtime**: < 2 minutes on modern CPU
- **Memory**: < 4 GB RAM
- **Compute**: CPU only, no GPU
- **Network**: None during ranking
- **Dependencies**: Python 3.8+ standard library only

## File Structure

```
├── rank.py              # Main entry point / CLI
├── config.py            # JD-derived skill taxonomies, weights, parameters
├── filters.py           # Stage 1: Hard filters
├── features.py          # Stage 2: Multi-dimensional feature extraction
├── honeypot.py          # Stage 3: Honeypot detection
├── scorer.py            # Stage 4: Composite scoring & ranking
├── reasoning.py         # Stage 5: Reasoning generation
├── utils.py             # Shared utilities (JSONL loader, CSV writer, etc.)
├── requirements.txt     # Dependencies (none beyond stdlib)
├── submission_metadata.yaml
└── README.md
```

## Reproduction

```bash
# Single command to reproduce the submission
python rank.py --candidates ./candidates.jsonl --out ./submission.csv

# Validate the output
python validate_submission.py submission.csv
```

## AI Tools Declaration

AI tools (Claude, GitHub Copilot) were used for code review, architectural discussion, and autocomplete. The ranking logic, scoring weights, and design decisions are original engineering work. No candidate data was processed through any external LLM.
