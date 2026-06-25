# Intelligent Candidate Discovery & Ranking — Implementation Plan

## Problem Summary

**Challenge**: Given a pool of **100,000 synthetic candidates** (`candidates.jsonl`, ~465MB), rank the **top 100** best-fit candidates for a **Senior AI Engineer — Founding Team** role at RedRob AI.

**Output**: A CSV file with columns `candidate_id, rank, score, reasoning` (exactly 100 rows).

**Key Constraints**:
- ⏱️ **≤ 5 minutes** wall-clock runtime (ranking step only)
- 💾 **≤ 16 GB RAM**, CPU only, no GPU
- 🚫 **No network** — no API calls to OpenAI/Anthropic/etc during ranking
- 📦 **≤ 5 GB** intermediate disk state
- 🏆 Scored on: `0.50×NDCG@10 + 0.30×NDCG@50 + 0.15×MAP + 0.05×P@10`

---

## User Review Required

> [!IMPORTANT]
> **Submission Deliverables**: Beyond the ranking CSV, you also need:
> 1. A **public GitHub repo** with reproducible code
> 2. A **PPT/deck in PDF format** (using the INDIA.RUNS template)
> 3. A **ranked output XLSX file**
> 4. A **sandbox/demo link** (HuggingFace Spaces, Streamlit, Colab, etc.)
> 5. A **submission_metadata.yaml** file

> [!WARNING]
> **Honeypot Trap**: ~80 candidates have subtly impossible profiles (e.g., "8 years at a 3-year-old company", "expert" in 10 skills with 0 months used). If honeypot rate > 10% in top 100 → **disqualification**.

> [!WARNING]
> **Keyword Stuffer Trap**: Candidates with all the right AI keywords but irrelevant titles (e.g., "Marketing Manager" with 9 AI skills) are traps. The sample_submission.csv is a *bad example on purpose* — it ranks HR Managers, Content Writers, Graphic Designers, and Accountants highly!

---

## Deep Analysis of the JD

The JD is for a **Senior AI Engineer (Founding Team)** at a Series A AI-native talent intelligence platform. Here's what *actually matters* (reading between the lines as the JD explicitly says to do):

### Must-Have Signals (Hard Filters)
| Signal | How to Detect |
|--------|--------------|
| **5-9 years experience** (flexible band, 4-year prodigies OK) | `profile.years_of_experience` in ~4-12 range |
| **Production ML/AI experience** (not research-only) | Career history at **product companies**, descriptions mentioning production/deployment |
| **Embeddings/retrieval systems** in production | Skills: sentence-transformers, FAISS, Pinecone, Weaviate, Qdrant, Milvus, OpenSearch, vector DB experience |
| **Strong Python** | Skills list + career descriptions |
| **Ranking/search/recommendation system** shipped | Career descriptions mentioning ranking, retrieval, search, recommendations |
| **India-based** (Pune/Noida preferred, Tier-1 cities OK) | `profile.location`, `profile.country` |
| **NOT pure research / NOT pure consulting** | Current title ≠ "Researcher"; company ≠ TCS/Infosys/Wipro/Accenture/Cognizant/Capgemini |

### Strong Positive Signals
| Signal | How to Detect |
|--------|--------------|
| NLP/IR background (pre-LLM era) | Skills with `duration_months` > 24 in NLP, IR, search, ranking |
| LLM fine-tuning (LoRA, QLoRA, PEFT) | Skills list |
| Learning-to-rank experience | Career descriptions |
| Product company experience | Company size, industry, career descriptions |
| Evaluation framework experience (NDCG, MRR, MAP, A/B testing) | Career descriptions, skills |
| Current title alignment: "ML Engineer", "AI Engineer", "Data Scientist", "Senior Engineer" | `profile.current_title`, career `title` |

### Disqualifiers (from JD "What we don't want")
| Signal | Detection |
|--------|-----------|
| Title-chasers (switching every 1.5 years) | Career history with many short stints |
| Purely consulting firms career | All companies are TCS/Infosys/Wipro/Accenture/Cognizant/Capgemini |
| Computer vision / speech / robotics only (no NLP/IR) | Skills concentrated in CV/speech with no NLP |
| Pure research / academic roles only | Titles like "Research Scientist", "Postdoc", no production deployment in descriptions |
| No code in 18+ months | Descriptions of recent roles showing management-only |

### Behavioral Signals (Multipliers)
| Signal | Weight Logic |
|--------|-------------|
| `last_active_date` (recency) | Heavily penalize if >6 months ago |
| `open_to_work_flag` | Boost if true |
| `recruiter_response_rate` | Boost high (>0.5), penalize low (<0.1) |
| `notice_period_days` | Prefer <30, acceptable <90, penalize >90 |
| `willing_to_relocate` | Important for non-Pune/Noida candidates |
| `interview_completion_rate` | Penalize very low (<0.3) |
| `github_activity_score` | Mild boost for >30 |
| `profile_completeness_score` | Mild boost for >70 |
| `verified_email`, `verified_phone`, `linkedin_connected` | Trust signals |

---

## Proposed Architecture

A **multi-stage funnel** approach optimized for the 5-minute CPU constraint:

```mermaid
flowchart TD
    A["100K Candidates<br/>(candidates.jsonl)"] --> B["Stage 1: Hard Filter<br/>~30 seconds"]
    B --> C["~2K-5K candidates<br/>(pass basic criteria)"]
    C --> D["Stage 2: Feature Extraction<br/>& Scoring<br/>~60 seconds"]
    D --> E["~500 scored candidates"]
    E --> F["Stage 3: Honeypot Detection<br/>~10 seconds"]
    F --> G["~480 clean candidates"]
    G --> H["Stage 4: Multi-Signal Ranking<br/>~30 seconds"]
    H --> I["Top 100 with composite scores"]
    I --> J["Stage 5: Reasoning Generation<br/>~60 seconds"]
    J --> K["submission.csv"]
```

---

## Proposed Changes

### Component 1: Core Ranking Pipeline

#### [NEW] [rank.py](file:///Users/abhijeetsharma/Desktop/INDIA_RUNS/rank.py)
Main entry point. CLI: `python rank.py --candidates ./candidates.jsonl --out ./submission.csv`

Orchestrates the full pipeline:
1. Load candidates (streaming JSONL, ~465MB)
2. Run hard filters → shortlist
3. Extract features & compute scores
4. Detect honeypots
5. Multi-signal ranking
6. Generate reasoning
7. Write CSV

---

#### [NEW] [filters.py](file:///Users/abhijeetsharma/Desktop/INDIA_RUNS/filters.py)
**Stage 1 — Hard Filters** (eliminate obviously irrelevant candidates fast):

```python
# Filters applied:
# 1. Title relevance: current_title must be in ML/AI/Data/Software engineering domain
#    (NOT: HR Manager, Marketing Manager, Graphic Designer, Content Writer,
#     Accountant, Civil Engineer, Mechanical Engineer, Sales Executive, etc.)
# 2. Experience band: 3-15 years (generous band)
# 3. Country: India (or willing_to_relocate for others)
# 4. Industry alignment: Tech/Software/AI related industries
```

Key insight: The sample submission is a **deliberate trap** — it ranks HR Managers, Content Writers, and Graphic Designers. Our filter catches this.

---

#### [NEW] [features.py](file:///Users/abhijeetsharma/Desktop/INDIA_RUNS/features.py)
**Stage 2 — Feature Extraction**: Compute multi-dimensional scores for each shortlisted candidate:

| Feature Group | Weight | Signals Used |
|---------------|--------|-------------|
| **Title & Role Fit** | 0.25 | Semantic similarity of title to "Senior AI Engineer", career trajectory |
| **Skills Match** | 0.20 | Overlap with JD required skills, proficiency level, duration_months, endorsements |
| **Career Quality** | 0.20 | Product vs consulting companies, company size, industry relevance, tenure pattern |
| **Experience Depth** | 0.15 | Years of experience, production deployment mentions in descriptions |
| **Location Fit** | 0.05 | India-based, city tier, willingness to relocate |
| **Education** | 0.05 | CS/ML degree, institution tier |
| **Behavioral Signals** | 0.10 | Composite of redrob_signals (engagement multiplier) |

**Skills matching** uses a curated taxonomy, NOT just keyword matching:
- **Core skills** (highest weight): embeddings, vector-db, retrieval, ranking, NLP, IR, sentence-transformers, FAISS, Pinecone, Weaviate, Qdrant, Milvus, OpenSearch, Elasticsearch
- **Strong skills**: Python, PyTorch, TensorFlow, LLM fine-tuning, LoRA, QLoRA, RAG, LangChain, transformers, huggingface
- **Supporting skills**: Docker, Kubernetes, AWS, GCP, distributed systems, A/B testing, MLOps
- **Career description analysis**: regex/keyword extraction from career `description` fields to find production deployment evidence, ranking/search system mentions

**Skill trust multiplier**: A candidate claiming "expert" in 10 skills with 0 `duration_months` and 0 `endorsements` gets heavily penalized (keyword stuffer detection).

---

#### [NEW] [honeypot.py](file:///Users/abhijeetsharma/Desktop/INDIA_RUNS/honeypot.py)
**Stage 3 — Honeypot Detection**: Flag candidates with impossible profiles:

1. **Experience-company mismatch**: claimed years at a company > company's plausible age
2. **Skill inflation**: "expert" proficiency with 0 `duration_months` across many skills
3. **Career timeline impossibility**: overlapping dates, total career duration > years_of_experience
4. **Too-perfect profiles**: unrealistic combination of skills spanning unrelated domains at expert level
5. **Endorsement-skill mismatch**: high endorsements but 0 duration, or vice versa

---

#### [NEW] [scorer.py](file:///Users/abhijeetsharma/Desktop/INDIA_RUNS/scorer.py)
**Stage 4 — Final Ranking**: Combine all feature scores with behavioral modifier:

```
final_score = skill_fit_score * career_quality_score * experience_depth_score 
              * title_relevance * location_modifier * education_modifier
              * behavioral_engagement_multiplier * honeypot_penalty
```

Behavioral engagement multiplier formula:
```
engagement = (
    0.25 * recency_score(last_active_date) +
    0.20 * recruiter_response_rate +
    0.15 * normalize(interview_completion_rate) +
    0.10 * open_to_work_bonus +
    0.10 * notice_period_score(notice_period_days) +
    0.10 * profile_completeness_score/100 +
    0.05 * github_activity_normalized +
    0.05 * verification_bonus(email, phone, linkedin)
)
```

---

#### [NEW] [reasoning.py](file:///Users/abhijeetsharma/Desktop/INDIA_RUNS/reasoning.py)
**Stage 5 — Reasoning Generation**: Generate 1-2 sentence justifications per candidate using actual profile data (no hallucination):

Template-free approach: construct reasoning from specific profile facts:
- Years of experience + current title
- Key matching skills (top 3-4 relevant skills with proficiency)
- Career highlight (most relevant company/role)
- Behavioral signal summary (response rate, recency)
- Any concerns (notice period, location, gaps)

Each reasoning must be **factually grounded** in the candidate's profile and **unique** (not templated).

---

### Component 2: Configuration & Utilities

#### [NEW] [config.py](file:///Users/abhijeetsharma/Desktop/INDIA_RUNS/config.py)
JD-derived configuration:
- Skill taxonomies and weights
- Title relevance mappings
- Location preferences
- Company blacklists/whitelists
- Scoring weights

#### [NEW] [utils.py](file:///Users/abhijeetsharma/Desktop/INDIA_RUNS/utils.py)
Shared utilities:
- JSONL streaming loader (memory-efficient)
- CSV writer
- Date parsing helpers
- Text normalization

---

### Component 3: Submission & Reproducibility

#### [NEW] [requirements.txt](file:///Users/abhijeetsharma/Desktop/INDIA_RUNS/requirements.txt)
Minimal dependencies (CPU-only, no heavy ML frameworks needed for this rule-based approach):
```
# No external ML models needed — pure Python + standard libs
# Optional: pandas for data manipulation
```

#### [NEW] [README.md](file:///Users/abhijeetsharma/Desktop/INDIA_RUNS/README.md)
Setup instructions, architecture overview, reproduction commands.

#### [NEW] [submission_metadata.yaml](file:///Users/abhijeetsharma/Desktop/INDIA_RUNS/submission_metadata.yaml)
Filled-in metadata template.

---

### Component 4: Sandbox Demo

#### [NEW] [app.py](file:///Users/abhijeetsharma/Desktop/INDIA_RUNS/app.py)
Streamlit app for the sandbox demo requirement:
- Upload small candidate sample (≤100 candidates)
- Run ranking pipeline end-to-end
- Display ranked results with reasoning
- Download CSV

---

## Open Questions

> [!IMPORTANT]
> **Team Details**: What is your team name, team leader name, and team members' information? This is needed for `submission_metadata.yaml` and the PPT.

> [!IMPORTANT]
> **Approach Preference**: Do you want:
> - **Option A**: A pure rule-based/heuristic ranker (fastest to build, very transparent, easy to defend in interview, runs in <30 seconds)
> - **Option B**: A hybrid approach using pre-computed TF-IDF or BM25 embeddings + rule-based reranking (slightly more sophisticated, still CPU-friendly)
> - **Option C**: Use a small local model (e.g., sentence-transformers/all-MiniLM-L6-v2) for semantic matching during pre-computation, then rule-based ranking at inference (most sophisticated, pre-computation may take longer but ranking step is fast)
> 
> **My recommendation**: Start with **Option A** (rule-based) as the foundation since the JD explicitly warns against keyword matching and values understanding *what the JD means* over surface similarity. The rule-based approach is also easiest to defend in the Stage 5 interview. We can layer on Option B/C as an enhancement.

> [!IMPORTANT]
> **Sandbox Platform**: Which platform do you prefer for the sandbox demo?
> - HuggingFace Spaces (Streamlit)
> - Google Colab notebook
> - Streamlit Cloud
> - Replit

---

## Verification Plan

### Automated Tests
```bash
# 1. Run the full pipeline
python rank.py --candidates ./candidates.jsonl --out ./submission.csv

# 2. Validate submission format
python validate_submission.py submission.csv

# 3. Check runtime (must be < 5 min)
time python rank.py --candidates ./candidates.jsonl --out ./submission.csv

# 4. Verify no honeypots in top 100 (manual inspection)
python -c "import csv; [print(row) for row in csv.reader(open('submission.csv'))]"
```

### Manual Verification
- Inspect top-10 candidates manually to verify they're genuinely relevant AI engineers
- Verify reasonings are factual (cross-reference with candidate profiles)
- Ensure no Graphic Designers, HR Managers, or Content Writers in top 100
- Check that behavioral signals (engagement, recency) are properly weighted
- Memory profiling to ensure < 16GB RAM usage
