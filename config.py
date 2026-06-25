"""
config.py — JD-derived configuration for the Intelligent Candidate Discovery pipeline.

Every constant here is derived from a careful reading of the Senior AI Engineer JD.
The JD explicitly warns: "The right answer is NOT find candidates whose skills section
contains the most AI keywords." So our config encodes what the JD *means*, not just
what it *says*.
"""

from datetime import date

# =============================================================================
# Reference date (for computing recency, tenure, etc.)
# =============================================================================
REFERENCE_DATE = date(2026, 6, 1)

# =============================================================================
# SKILL TAXONOMY — Grouped by relevance to the JD
# =============================================================================

# Core skills the JD says are "absolutely needed"
CORE_SKILLS = {
    # Embeddings & retrieval (JD: "Production experience with embeddings-based retrieval")
    "sentence-transformers", "sentence transformers", "openai embeddings",
    "bge", "e5", "embeddings", "embedding", "word2vec", "doc2vec",
    "text embeddings", "dense retrieval", "semantic search", "semantic retrieval",

    # Vector databases (JD: "Production experience with vector databases or hybrid search")
    "pinecone", "weaviate", "qdrant", "milvus", "faiss", "opensearch",
    "elasticsearch", "vector database", "vector db", "vector search",
    "hybrid search", "ann", "approximate nearest neighbor",

    # Ranking & retrieval systems
    "information retrieval", "ir", "ranking", "learning to rank",
    "search systems", "search engine", "recommendation systems",
    "recommendation engine", "recsys", "bm25", "tf-idf", "tfidf",
    "retrieval", "candidate retrieval", "re-ranking", "reranking",

    # NLP fundamentals (JD: "pre-LLM-era ML production experience")
    "nlp", "natural language processing", "text classification",
    "named entity recognition", "ner", "text mining", "sentiment analysis",
    "tokenization", "language models",

    # Evaluation (JD: "evaluation frameworks for ranking systems — NDCG, MRR, MAP")
    "ndcg", "mrr", "map", "evaluation", "a/b testing", "ab testing",
    "offline evaluation", "online evaluation", "precision", "recall",
}

# Strong secondary skills the JD mentions as desirable
STRONG_SKILLS = {
    # LLM fine-tuning (JD: "LLM fine-tuning experience (LoRA, QLoRA, PEFT)")
    "llm", "large language models", "fine-tuning", "fine tuning",
    "finetuning", "lora", "qlora", "peft", "rlhf", "instruction tuning",
    "prompt engineering", "rag", "retrieval augmented generation",

    # Core ML/DL
    "machine learning", "deep learning", "neural networks",
    "transformers", "attention mechanism", "bert", "gpt",
    "huggingface", "hugging face",

    # Python & ML frameworks (JD: "Strong Python")
    "python", "pytorch", "tensorflow", "keras", "scikit-learn",
    "sklearn", "numpy", "pandas", "scipy",

    # Learning-to-rank (JD: "Experience with learning-to-rank models")
    "xgboost", "lightgbm", "catboost", "gradient boosting",
}

# Supporting/adjacent skills
SUPPORTING_SKILLS = {
    "docker", "kubernetes", "k8s", "aws", "gcp", "azure",
    "mlops", "ml ops", "mlflow", "wandb", "weights & biases",
    "weights and biases", "airflow", "kafka", "spark", "pyspark",
    "redis", "postgresql", "mongodb", "sql", "git", "ci/cd",
    "fastapi", "flask", "django", "rest api", "grpc",
    "distributed systems", "microservices", "data engineering",
    "feature engineering", "model serving", "model deployment",
    "triton", "onnx", "tensorrt", "bentoml", "ray", "dask",
}

# Skills that suggest WRONG domain (CV, speech, robotics only — JD: "no NLP/IR exposure")
WRONG_DOMAIN_SKILLS = {
    "image classification", "object detection", "computer vision", "opencv",
    "yolo", "cnn", "convolutional neural network", "image segmentation",
    "speech recognition", "tts", "text to speech", "speech synthesis",
    "asr", "automatic speech recognition", "robotics", "ros",
    "autonomous driving", "lidar", "slam", "gans", "generative adversarial",
    "stable diffusion", "diffusion models", "image generation",
    "video processing", "3d vision", "point cloud",
}

# Non-tech skills that indicate wrong profession entirely
NON_TECH_SKILLS = {
    "photoshop", "illustrator", "figma", "canva", "indesign",
    "autocad", "solidworks", "catia", "revit", "ansys",
    "sap", "tally", "quickbooks", "salesforce crm",
    "content writing", "copywriting", "seo", "social media marketing",
    "digital marketing", "google ads", "facebook ads",
    "recruitment", "talent acquisition", "hr management",
    "financial analysis", "accounting", "auditing", "taxation",
    "supply chain", "logistics", "procurement",
    "civil engineering", "structural engineering", "mechanical design",
}

# =============================================================================
# TITLE RELEVANCE — What the JD actually wants
# =============================================================================

# Highly relevant titles (direct match to "Senior AI Engineer")
TIER1_TITLES = {
    "ai engineer", "senior ai engineer", "lead ai engineer", "staff ai engineer",
    "ml engineer", "senior ml engineer", "lead ml engineer", "staff ml engineer",
    "machine learning engineer", "senior machine learning engineer",
    "applied ml engineer", "applied ai engineer",
    "nlp engineer", "senior nlp engineer", "search engineer",
    "ranking engineer", "relevance engineer", "retrieval engineer",
    "recommendation engineer", "information retrieval engineer",
}

# Good titles (strong adjacent roles)
TIER2_TITLES = {
    "data scientist", "senior data scientist", "lead data scientist",
    "applied scientist", "research engineer", "ml researcher",
    "software engineer - ml", "software engineer - ai",
    "backend engineer", "senior backend engineer",  # JD says hybrid is OK
    "senior software engineer", "software engineer",
    "full stack engineer", "platform engineer",
    "data engineer", "senior data engineer",
    "tech lead", "engineering manager",  # Only if recent code writing
}

# Titles that are a yellow flag but could still be relevant
TIER3_TITLES = {
    "junior ml engineer", "junior data scientist",
    "data analyst", "senior data analyst",
    "devops engineer", "site reliability engineer", "sre",
    "solutions architect", "cloud engineer",
    "product engineer", "founding engineer",
    "consultant",  # Depends on context
    "freelance developer", "freelancer",
}

# Titles that are red flags (clearly wrong profession)
BAD_TITLES = {
    "hr manager", "human resources", "recruiter", "talent acquisition",
    "marketing manager", "digital marketing", "content writer",
    "graphic designer", "ui designer", "ux designer",
    "sales executive", "business development", "account manager",
    "accountant", "financial analyst", "finance manager",
    "operations manager", "project manager", "program manager",
    "civil engineer", "mechanical engineer", "electrical engineer",
    "chemical engineer", "structural engineer",
    "teacher", "professor", "lecturer",
    "customer support", "customer service", "support engineer",
    "qa engineer", "test engineer", "manual tester",
}

# =============================================================================
# COMPANY CLASSIFICATION
# =============================================================================

# Consulting/services companies the JD explicitly warns about
CONSULTING_COMPANIES = {
    "tcs", "tata consultancy services", "infosys", "wipro",
    "accenture", "cognizant", "capgemini", "hcl", "hcl technologies",
    "tech mahindra", "mindtree", "ltimindtree", "l&t infotech",
    "mphasis", "hexaware", "cyient", "zensar", "persistent systems",
    "birlasoft", "niit technologies", "coforge",
}

# Product companies (positive signal)
PRODUCT_COMPANIES = {
    "google", "microsoft", "amazon", "meta", "facebook", "apple",
    "netflix", "uber", "airbnb", "twitter", "x corp",
    "flipkart", "swiggy", "zomato", "razorpay", "cred",
    "phonepe", "paytm", "ola", "meesho", "myntra", "sharechat",
    "dream11", "unacademy", "upgrad", "byju", "byjus",
    "walmart", "walmart labs", "salesforce", "linkedin",
    "stripe", "databricks", "snowflake", "confluent",
    "huggingface", "hugging face", "openai", "anthropic",
    "cohere", "pinecone", "weaviate",
}

# =============================================================================
# LOCATION PREFERENCES (from JD)
# =============================================================================

PREFERRED_CITIES = {"pune", "noida"}
TIER1_CITIES = {
    "pune", "noida", "delhi", "new delhi", "delhi ncr", "ncr",
    "gurgaon", "gurugram", "bangalore", "bengaluru",
    "hyderabad", "mumbai", "chennai", "kolkata",
}
PREFERRED_COUNTRY = "india"

# =============================================================================
# SCORING WEIGHTS
# =============================================================================

# Feature group weights (must sum to 1.0)
WEIGHTS = {
    "title_fit": 0.25,         # Is their role AI/ML engineering?
    "skills_match": 0.20,      # Do they have the right technical skills?
    "career_quality": 0.20,    # Product companies, relevant work, tenure stability
    "experience_depth": 0.15,  # Years + production deployment evidence
    "behavioral": 0.10,        # Redrob engagement signals
    "location_fit": 0.05,      # India, preferably Pune/Noida
    "education": 0.05,         # CS/ML degree from good institution
}

# Experience band scoring
IDEAL_EXPERIENCE_MIN = 5
IDEAL_EXPERIENCE_MAX = 9
ACCEPTABLE_EXPERIENCE_MIN = 3
ACCEPTABLE_EXPERIENCE_MAX = 15

# Behavioral signal weights (within the behavioral component)
BEHAVIORAL_WEIGHTS = {
    "recency": 0.25,              # last_active_date freshness
    "response_rate": 0.20,        # recruiter_response_rate
    "interview_completion": 0.15, # interview_completion_rate
    "open_to_work": 0.10,         # open_to_work_flag
    "notice_period": 0.10,        # notice_period_days
    "profile_completeness": 0.10, # profile_completeness_score
    "github_activity": 0.05,      # github_activity_score
    "verification": 0.05,         # verified_email + verified_phone + linkedin
}

# =============================================================================
# CAREER DESCRIPTION KEYWORDS — Evidence of production deployment
# =============================================================================

PRODUCTION_KEYWORDS = {
    "production", "deployed", "deployment", "shipped", "launched",
    "scaled", "scaling", "real users", "real-world", "live system",
    "production system", "production environment", "serving",
    "latency", "throughput", "availability", "sla",
    "million users", "millions of", "thousands of",
    "a/b test", "ab test", "experiment", "experimentation",
    "monitoring", "alerting", "on-call", "oncall",
    "pipeline", "data pipeline", "ml pipeline",
    "api", "endpoint", "microservice",
}

RANKING_SEARCH_KEYWORDS = {
    "ranking", "search", "retrieval", "recommendation",
    "matching", "relevance", "candidate ranking",
    "search engine", "search system", "search infrastructure",
    "ranking system", "ranking model", "ranker",
    "retrieval system", "recommendation system", "recommender",
    "embedding", "vector search", "similarity search",
    "hybrid search", "bm25", "tf-idf",
    "ndcg", "mrr", "map", "precision", "recall",
    "click-through", "ctr", "engagement",
}

RESEARCH_ONLY_KEYWORDS = {
    "published paper", "research paper", "arxiv", "conference paper",
    "phd thesis", "dissertation", "academic research",
    "theoretical", "proof of concept only", "poc only",
    "no production", "not deployed",
}
