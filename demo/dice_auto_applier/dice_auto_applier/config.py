"""
Configuration management for Dice Auto-Applier
Loads settings from environment variables and .env file
"""

import os
from pathlib import Path
from dataclasses import dataclass
from dotenv import load_dotenv


# Load .env file from project root
PROJECT_ROOT = Path(__file__).parent.parent
load_dotenv(PROJECT_ROOT / ".env")


@dataclass
class DiceCredentials:
    """Dice.com login credentials"""
    email: str
    password: str
    
    @classmethod
    def from_env(cls) -> "DiceCredentials":
        email = os.getenv("DICE_EMAIL")
        password = os.getenv("DICE_PASSWORD")
        
        if not email or not password:
            raise ValueError(
                "DICE_EMAIL and DICE_PASSWORD must be set in .env file. "
                "Copy .env.example to .env and fill in your credentials."
            )
        
        return cls(email=email, password=password)


@dataclass
class SearchConfig:
    """Job search parameters"""
    job_title: str
    location: str
    min_salary: int
    posted_within_days: int
    
    @classmethod
    def from_env(cls) -> "SearchConfig":
        return cls(
            job_title=os.getenv("JOB_TITLE", "Data Engineer"),
            location=os.getenv("LOCATION", "Remote"),
            min_salary=int(os.getenv("MIN_SALARY", "55")),
            posted_within_days=int(os.getenv("POSTED_WITHIN", "1")),
        )


@dataclass
class RateLimitConfig:
    """Rate limiting settings to avoid detection"""
    max_applications: int
    min_delay: int
    max_delay: int
    break_after: int
    break_duration_minutes: int
    
    @classmethod
    def from_env(cls) -> "RateLimitConfig":
        return cls(
            max_applications=int(os.getenv("MAX_APPLICATIONS_PER_SESSION", "25")),
            min_delay=int(os.getenv("MIN_DELAY_SECONDS", "5")),
            max_delay=int(os.getenv("MAX_DELAY_SECONDS", "15")),
            break_after=int(os.getenv("BREAK_AFTER_APPLICATIONS", "10")),
            break_duration_minutes=int(os.getenv("BREAK_DURATION_MINUTES", "5")),
        )


@dataclass
class BrowserConfig:
    """Browser/Selenium settings"""
    headless: bool
    
    @classmethod
    def from_env(cls) -> "BrowserConfig":
        headless_str = os.getenv("HEADLESS_MODE", "false").lower()
        return cls(headless=headless_str in ("true", "1", "yes"))


@dataclass
class AppConfig:
    """Main application configuration"""
    credentials: DiceCredentials
    search: SearchConfig
    rate_limit: RateLimitConfig
    browser: BrowserConfig
    output_dir: Path
    logs_dir: Path
    
    @classmethod
    def load(cls) -> "AppConfig":
        """Load complete configuration from environment"""
        output_dir = PROJECT_ROOT / "output"
        logs_dir = PROJECT_ROOT / "logs"
        
        # Ensure directories exist
        output_dir.mkdir(exist_ok=True)
        logs_dir.mkdir(exist_ok=True)
        
        return cls(
            credentials=DiceCredentials.from_env(),
            search=SearchConfig.from_env(),
            rate_limit=RateLimitConfig.from_env(),
            browser=BrowserConfig.from_env(),
            output_dir=output_dir,
            logs_dir=logs_dir,
        )


# Dice URL constants
class DiceURLs:
    """Dice.com URL endpoints"""
    BASE = "https://www.dice.com"
    LOGIN = "https://www.dice.com/dashboard/login"
    JOBS = "https://www.dice.com/jobs"
    
    @classmethod
    def search_url(cls, config: SearchConfig) -> str:
        """Build search URL with parameters"""
        # Dice uses query parameters for search
        params = [
            f"q={config.job_title.replace(' ', '%20')}",
            f"location={config.location.replace(' ', '%20')}",
            "filters.postedDate=ONE",  # Last 24 hours
            "filters.employmentType=CONTRACTS",  # Contract positions often list hourly rate
            "filters.easyApply=true",  # Only Easy Apply jobs
        ]
        return f"{cls.JOBS}?{'&'.join(params)}"
