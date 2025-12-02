"""Job tracking database utility"""

import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Optional
import logging


class JobTracker:
    """Tracks jobs that have been seen and applied to"""
    
    def __init__(self, database_path: str):
        """Initialize job tracker with database file"""
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.logger = logging.getLogger(__name__)
        self.data = self._load_database()
    
    def _load_database(self) -> dict:
        """Load database from JSON file"""
        if self.database_path.exists():
            try:
                with open(self.database_path, "r") as f:
                    return json.load(f)
            except Exception as e:
                self.logger.error(f"Error loading database: {e}")
                return {"jobs": {}}
        else:
            return {"jobs": {}}
    
    def _save_database(self):
        """Save database to JSON file"""
        try:
            with open(self.database_path, "w") as f:
                json.dump(self.data, f, indent=2)
        except Exception as e:
            self.logger.error(f"Error saving database: {e}")
    
    def has_applied(self, job_id: str) -> bool:
        """Check if we have already applied to this job"""
        return job_id in self.data["jobs"] and self.data["jobs"][job_id].get("applied", False)
    
    def mark_applied(self, job_id: str, job_data: Dict):
        """Mark a job as applied"""
        self.data["jobs"][job_id] = {
            "job_id": job_id,
            "title": job_data.get("title"),
            "company": job_data.get("company"),
            "url": job_data.get("url"),
            "applied": True,
            "applied_date": datetime.now().isoformat(),
            "match_score": job_data.get("match_score")
        }
        self._save_database()
        self.logger.info(f"Marked job as applied: {job_id}")
    
    def mark_seen(self, job_id: str, job_data: Dict):
        """Mark a job as seen but not applied"""
        if job_id not in self.data["jobs"]:
            self.data["jobs"][job_id] = {
                "job_id": job_id,
                "title": job_data.get("title"),
                "company": job_data.get("company"),
                "url": job_data.get("url"),
                "applied": False,
                "seen_date": datetime.now().isoformat()
            }
            self._save_database()
            self.logger.info(f"Marked job as seen: {job_id}")
    
    def get_stats(self) -> Dict:
        """Get statistics about tracked jobs"""
        total_jobs = len(self.data["jobs"])
        applied_jobs = sum(1 for job in self.data["jobs"].values() if job.get("applied", False))
        
        return {
            "total_tracked": total_jobs,
            "total_applied": applied_jobs,
            "total_seen": total_jobs - applied_jobs
        }
