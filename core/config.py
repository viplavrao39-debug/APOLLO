"""Configuration for APOLLO. Edit these values to tune matching behavior."""

# Match score weights. They must sum to 1.0.
SCORE_WEIGHTS = {
    "skills": 0.50,      # share of the job's required skills the candidate has
    "similarity": 0.25,  # TF-IDF cosine similarity between resume and job description
    "education": 0.15,   # education level meets the job's requirement
    "experience": 0.10,  # years of experience meet the job's requirement
}

# Level rank and keywords used to detect education in resumes and job descriptions.
EDUCATION_LEVELS = {
    "phd": (3, ["phd", "ph.d", "doctorate", "doctoral"]),
    "master": (2, ["master", "masters", "m.tech", "mtech", "m.sc", "msc", "mba", "m.e.", "m.s."]),
    "bachelor": (1, ["bachelor", "bachelors", "b.tech", "btech", "b.e.", "b.sc", "bsc", "b.s.", "bca", "b.a."]),
}

# Known technical and professional skills. Extend this list for your field.
SKILL_VOCABULARY = [
    "python", "java", "c++", "c#", "javascript", "typescript", "sql", "r", "go", "rust",
    "html", "css", "react", "node.js", "django", "flask", "streamlit", "fastapi",
    "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch", "keras", "nlp",
    "machine learning", "deep learning", "data analysis", "data visualization",
    "statistics", "tableau", "power bi", "excel", "sqlite", "postgresql", "mysql",
    "mongodb", "git", "docker", "kubernetes", "aws", "azure", "gcp", "linux",
    "rest api", "microservices", "selenium", "pytest", "unit testing",
    "agile", "scrum", "jira", "problem solving", "communication", "teamwork",
    "business analysis", "product management", "sales", "crm", "salesforce",
    "data structures", "algorithms", "object oriented programming", "oop",
    "pymupdf", "python-docx", "tf-idf", "llm", "prompt engineering",
]
