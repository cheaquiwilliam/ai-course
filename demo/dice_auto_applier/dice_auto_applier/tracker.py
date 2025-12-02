"""
Application Tracker for Dice Auto-Applier
Tracks applied jobs to avoid duplicates and maintains history
"""

import csv
import json
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, asdict, field
from typing import Optional
from enum import Enum


class ApplicationStatus(Enum):
    """Status of a job application"""
    APPLIED = "applied"
    SKIPPED = "skipped"
    FAILED = "failed"
    ALREADY_APPLIED = "already_applied"
    SALARY_TOO_LOW = "salary_too_low"
    NOT_EASY_APPLY = "not_easy_apply"


@dataclass
class JobRecord:
    """Record of a job listing"""
    job_id: str
    title: str
    company: str
    location: str
    salary: str
    url: str
    status: str
    applied_at: str
    error_message: str = ""
    
    def to_dict(self) -> dict:
        return asdict(self)


class ApplicationTracker:
    """
    Tracks job applications to prevent duplicates and maintain history
    """
    
    CSV_HEADERS = [
        "job_id", "title", "company", "location", 
        "salary", "url", "status", "applied_at", "error_message"
    ]
    
    def __init__(self, output_dir: Path):
        """
        Initialize tracker with output directory
        
        Args:
            output_dir: Directory for CSV and tracking files
        """
        self.output_dir = output_dir
        self.output_dir.mkdir(exist_ok=True)
        
        # Main tracking CSV
        self.csv_file = output_dir / "applications.csv"
        
        # Quick lookup file for applied job IDs
        self.applied_ids_file = output_dir / "applied_ids.json"
        
        # Load existing applied IDs
        self.applied_ids: set[str] = self._load_applied_ids()
        
        # Session stats
        self.session_applied = 0
        self.session_skipped = 0
        self.session_failed = 0
        
        # Ensure CSV exists with headers
        self._ensure_csv_exists()
    
    def _load_applied_ids(self) -> set[str]:
        """Load set of already-applied job IDs from file"""
        if self.applied_ids_file.exists():
            try:
                with open(self.applied_ids_file, 'r') as f:
                    data = json.load(f)
                    return set(data.get("applied_ids", []))
            except (json.JSONDecodeError, KeyError):
                return set()
        return set()
    
    def _save_applied_ids(self):
        """Save applied job IDs to file"""
        with open(self.applied_ids_file, 'w') as f:
            json.dump({
                "applied_ids": list(self.applied_ids),
                "last_updated": datetime.now().isoformat()
            }, f, indent=2)
    
    def _ensure_csv_exists(self):
        """Create CSV file with headers if it doesn't exist"""
        if not self.csv_file.exists():
            with open(self.csv_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=self.CSV_HEADERS)
                writer.writeheader()
    
    def is_already_applied(self, job_id: str) -> bool:
        """
        Check if we've already applied to this job
        
        Args:
            job_id: Unique job identifier
            
        Returns:
            True if already applied, False otherwise
        """
        return job_id in self.applied_ids
    
    def record_application(
        self,
        job_id: str,
        title: str,
        company: str,
        location: str,
        salary: str,
        url: str,
        status: ApplicationStatus,
        error_message: str = ""
    ):
        """
        Record a job application attempt
        
        Args:
            job_id: Unique job identifier
            title: Job title
            company: Company name
            location: Job location
            salary: Salary/rate information
            url: Job listing URL
            status: Application status
            error_message: Error message if failed
        """
        record = JobRecord(
            job_id=job_id,
            title=title,
            company=company,
            location=location,
            salary=salary,
            url=url,
            status=status.value,
            applied_at=datetime.now().isoformat(),
            error_message=error_message
        )
        
        # Write to CSV
        with open(self.csv_file, 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=self.CSV_HEADERS)
            writer.writerow(record.to_dict())
        
        # Update applied IDs if successful
        if status == ApplicationStatus.APPLIED:
            self.applied_ids.add(job_id)
            self._save_applied_ids()
            self.session_applied += 1
        elif status == ApplicationStatus.FAILED:
            self.session_failed += 1
        else:
            self.session_skipped += 1
    
    def get_session_stats(self) -> dict:
        """Get statistics for current session"""
        return {
            "applied": self.session_applied,
            "skipped": self.session_skipped,
            "failed": self.session_failed,
            "total": self.session_applied + self.session_skipped + self.session_failed
        }
    
    def get_total_applications(self) -> int:
        """Get total number of successful applications across all sessions"""
        return len(self.applied_ids)
    
    def export_session_report(self) -> Path:
        """
        Export a session-specific report
        
        Returns:
            Path to the session report file
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = self.output_dir / f"session_report_{timestamp}.json"
        
        report = {
            "session_timestamp": datetime.now().isoformat(),
            "stats": self.get_session_stats(),
            "total_applications_all_time": self.get_total_applications()
        }
        
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        return report_file
