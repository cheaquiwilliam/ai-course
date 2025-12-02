"""Resume keyword matching utility"""

from pathlib import Path
from typing import Set
import docx
import logging


class ResumeKeywordMatcher:
    """Matches job descriptions against resume keywords"""
    
    def __init__(self, resume_path: str):
        """Initialize matcher with resume file"""
        self.resume_path = Path(resume_path)
        self.logger = logging.getLogger(__name__)  # Initialize logger FIRST
        self.keywords = self._extract_keywords()   # Then extract keywords
    
    def _extract_keywords(self) -> Set[str]:
        """Extract keywords from resume"""
        try:
            doc = docx.Document(self.resume_path)
            text = " ".join([para.text for para in doc.paragraphs])
            
            words = text.lower().split()
            
            important_keywords = {
                "python", "sql", "r", "java", "javascript", "scala",
                "snowflake", "databricks", "spark", "pyspark", "tableau", "power bi",
                "aws", "azure", "gcp", "docker", "kubernetes",
                "etl", "data pipeline", "machine learning", "ai", "analytics",
                "data warehouse", "data lake", "api", "rest", "mlops",
                "postgresql", "mysql", "mongodb", "redis", "hive",
                "agile", "scrum", "git", "jira", "confluence",
                "llm", "genai", "nlp", "deep learning", "tensorflow", "pytorch",
                "scikit-learn", "pandas", "numpy",
                "business intelligence", "data visualization", "reporting",
                "a/b testing", "statistical analysis"
            }
            
            resume_keywords = {word for word in words if word in important_keywords}
            
            text_lower = text.lower()
            multi_word = {
                "data pipeline", "machine learning", "data warehouse",
                "data lake", "business intelligence", "data visualization",
                "a/b testing", "statistical analysis", "cloud computing",
                "data quality", "data engineering", "data analytics"
            }
            
            for phrase in multi_word:
                if phrase in text_lower:
                    resume_keywords.add(phrase)
            
            self.logger.info(f"Extracted {len(resume_keywords)} keywords from resume")
            return resume_keywords
            
        except Exception as e:
            self.logger.error(f"Error extracting keywords from resume: {e}")
            return {
                "python", "sql", "snowflake", "aws", "etl", "data",
                "analytics", "tableau", "machine learning", "api"
            }
    
    def calculate_match_score(self, job_title: str, job_description: str) -> float:
        """Calculate match score between job and resume (0-100)"""
        try:
            job_text = f"{job_title} {job_description}".lower()
            
            matches = sum(1 for keyword in self.keywords if keyword in job_text)
            
            if len(self.keywords) > 0:
                score = (matches / len(self.keywords)) * 100
            else:
                score = 50.0
            
            title_lower = job_title.lower()
            if any(term in title_lower for term in ["data analyst", "data engineer", "ai engineer"]):
                score += 10
            
            score = min(score, 100.0)
            
            return score
            
        except Exception as e:
            self.logger.error(f"Error calculating match score: {e}")
            return 50.0
