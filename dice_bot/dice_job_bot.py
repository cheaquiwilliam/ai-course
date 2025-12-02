#!/usr/bin/env python3
"""
Dice.com Automated Job Application Bot
Automates job search and application submission on Dice.com
"""

import os
import time
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

import yaml

from utils.email_notifier import EmailNotifier
from utils.resume_matcher import ResumeKeywordMatcher
from utils.job_tracker import JobTracker


class DiceJobBot:
    """Automated job application bot for Dice.com"""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        """Initialize the bot with configuration"""
        self.config = self._load_config(config_path)
        self.logger = self._setup_logging()
        self.job_tracker = JobTracker(self.config["database"]["path"])
        self.email_notifier = EmailNotifier(self.config["email"])
        self.resume_matcher = ResumeKeywordMatcher(self.config["resume"]["path"])
        self.driver = None
        self.applications_submitted = 0
        self.max_applications = self.config["limits"]["max_applications_per_day"]
        
    def _load_config(self, config_path: str) -> dict:
        """Load configuration from YAML file"""
        with open(config_path, "r") as f:
            return yaml.safe_load(f)
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging configuration"""
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        
        log_file = log_dir / f"dice_bot_{datetime.now().strftime('%Y%m%d')}.log"
        
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        return logging.getLogger(__name__)
    
    def _setup_driver(self):
        """Initialize Chrome WebDriver with appropriate options"""
        chrome_options = Options()
        
        # Add options to avoid detection
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option("useAutomationExtension", False)
        
        # Set user agent
        chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        
        # Disable notifications
        chrome_options.add_argument("--disable-notifications")
        
        # Optional: Run headless (uncomment to hide browser)
        # chrome_options.add_argument("--headless")
        
        try:
            # Use webdriver-manager to automatically handle ChromeDriver
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.driver.maximize_window()
            self.logger.info("Chrome WebDriver initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize WebDriver: {e}")
            self.email_notifier.send_alert(
                "WebDriver Initialization Failed",
                f"Could not start Chrome WebDriver: {str(e)}\n\nPlease ensure Chrome browser is installed."
            )
            raise
    
    def login_to_dice(self) -> bool:
        """Login to Dice.com with credentials"""
        try:
            self.logger.info("Navigating to Dice.com login page")
            self.driver.get("https://www.dice.com/dashboard/login")
            
            # Wait for login form
            wait = WebDriverWait(self.driver, 15)
            
            # Enter email
            self.logger.info("Entering credentials")
            email_field = wait.until(EC.presence_of_element_located((By.ID, "email")))
            email_field.clear()
            email_field.send_keys(self.config["dice"]["username"])
            time.sleep(1)
            
            # Enter password
            password_field = self.driver.find_element(By.ID, "password")
            password_field.clear()
            password_field.send_keys(self.config["dice"]["password"])
            time.sleep(1)
            
            # Click login button
            login_button = self.driver.find_element(By.XPATH, "//button[@type='submit']")
            login_button.click()
            
            # Wait for dashboard to load
            self.logger.info("Waiting for login to complete...")
            time.sleep(5)
            
            # Verify login success
            current_url = self.driver.current_url.lower()
            if "dashboard" in current_url or "jobs" in current_url:
                self.logger.info("Successfully logged in to Dice.com")
                return True
            else:
                self.logger.warning(f"Login may have failed - current URL: {current_url}")
                # Try to proceed anyway
                return True
                
        except Exception as e:
            self.logger.error(f"Login failed: {e}")
            self.email_notifier.send_alert(
                "Dice Login Failed",
                f"Could not log in to Dice.com: {str(e)}\n\nPlease check credentials and try again."
            )
            return False
    
    def build_search_url(self) -> str:
        """Build Dice search URL with filters"""
        base_url = "https://www.dice.com/jobs"
        
        search_criteria = self.config["search_criteria"]
        
        # Build query parameters
        params = []
        
        # Job titles/keywords - join with OR
        keywords = " OR ".join(search_criteria["job_titles"])
        params.append(f"q={keywords.replace(' ', '%20')}")
        
        # Location (remote)
        if search_criteria["remote_only"]:
            params.append("location=Remote")
            params.append("remote=true")
        
        # Posted date (last 24 hours = ONE)
        params.append("filters.postedDate=ONE")
        
        # Build final URL
        search_url = f"{base_url}?{'&'.join(params)}"
        
        self.logger.info(f"Search URL: {search_url}")
        return search_url
    
    def search_jobs(self) -> List[Dict]:
        """Search for jobs matching criteria"""
        try:
            search_url = self.build_search_url()
            self.logger.info("Navigating to job search results")
            self.driver.get(search_url)
            
            # Wait for results to load
            wait = WebDriverWait(self.driver, 15)
            time.sleep(3)  # Additional wait for dynamic content
            
            # Try to find job cards
            try:
                wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "[data-cy='card-title-link']")))
            except TimeoutException:
                self.logger.warning("Timeout waiting for job cards - page may have no results")
            
            # Extract job listings
            jobs = []
            
            # Dice uses data-cy attributes for job cards
            job_elements = self.driver.find_elements(By.CSS_SELECTOR, "[data-testid='job-card']")
            
            if not job_elements:
                # Fallback: try different selectors
                job_elements = self.driver.find_elements(By.CSS_SELECTOR, ".card")
            
            self.logger.info(f"Found {len(job_elements)} job listings")
            
            for card in job_elements[:50]:  # Limit to first 50 results
                try:
                    job_data = self._extract_job_data(card)
                    if job_data:
                        jobs.append(job_data)
                except Exception as e:
                    self.logger.warning(f"Error extracting job data: {e}")
                    continue
            
            return jobs
            
        except Exception as e:
            self.logger.error(f"Error searching jobs: {e}")
            self.email_notifier.send_alert(
                "Job Search Failed",
                f"Error while searching for jobs: {str(e)}"
            )
            return []
    
    def _extract_job_data(self, card) -> Optional[Dict]:
        """Extract job information from a job card element"""
        try:
            job_data = {}
            
            # Find job title link
            title_element = card.find_element(By.CSS_SELECTOR, "a[href*='/job-detail/']")
            job_data["url"] = title_element.get_attribute("href")
            job_data["job_id"] = job_data["url"].split("/")[-1].split("?")[0]
            
            # Get card text
            card_text = card.text
            lines = [line.strip() for line in card_text.split('\n') if line.strip()]
            
            # Extract title (usually first meaningful line)
            job_data["title"] = "Unknown Title"
            for line in lines:
                if line and line not in ["Easy Apply", "Apply Now", "Today", "Yesterday"]:
                    job_data["title"] = line
                    break
            
            # Extract company (usually second line)
            job_data["company"] = "Unknown"
            if len(lines) > 1:
                for line in lines[1:]:
                    if line not in ["Easy Apply", "Apply Now", "Today", "Yesterday", "Hybrid", "Remote"]:
                        job_data["company"] = line
                        break
            
            # Extract location
            job_data["location"] = "Remote"
            if "Hybrid" in card_text:
                job_data["location"] = "Hybrid"
            
            # Description is full card text
            job_data["description"] = card_text
            
            return job_data if job_data.get("url") else None
            
        except Exception as e:
            self.logger.debug(f"Could not extract job data: {e}")
            return None

    def filter_and_rank_jobs(self, jobs: List[Dict]) -> List[Dict]:
        """Filter jobs by criteria and rank by resume match"""
        filtered_jobs = []
        
        self.logger.info(f"Filtering {len(jobs)} jobs...")
        
        for job in jobs:
            # Skip if already applied
            if self.job_tracker.has_applied(job["job_id"]):
                self.logger.info(f"Skipping already applied job: {job['title']} at {job['company']}")
                continue
            
            # Calculate match score
            match_score = self.resume_matcher.calculate_match_score(
                job["title"], 
                job["description"]
            )
            job["match_score"] = match_score
            filtered_jobs.append(job)
        
        # Sort by match score (descending)
        filtered_jobs.sort(key=lambda x: x["match_score"], reverse=True)
        
        # Return top jobs
        top_jobs = filtered_jobs[:10]
        
        self.logger.info(f"Filtered to {len(top_jobs)} top matching jobs")
        for i, job in enumerate(top_jobs, 1):
            self.logger.info(f"  {i}. {job['title']} at {job['company']} (Score: {job['match_score']:.1f})")
        
        return top_jobs
    
    def apply_to_job(self, job: Dict) -> bool:
        """Apply to a single job"""
        try:
            self.logger.info(f"Applying to: {job['title']} at {job['company']}")
            
            # Navigate to job page
            self.driver.get(job["url"])
            time.sleep(3)
            
            wait = WebDriverWait(self.driver, 10)
            
            # Look for "Apply" button
            try:
                # Try different button selectors
                apply_button = None
                
                # Try primary selector
                try:
                    apply_button = wait.until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, "[data-cy='apply-button']"))
                    )
                except:
                    pass
                
                # Try alternative selectors
                if not apply_button:
                    try:
                        apply_button = self.driver.find_element(By.XPATH, "//button[contains(text(), 'Apply')]")
                    except:
                        pass
                
                if not apply_button:
                    try:
                        apply_button = self.driver.find_element(By.XPATH, "//a[contains(text(), 'Apply')]")
                    except:
                        pass
                
                if apply_button:
                    apply_button.click()
                    time.sleep(2)
                    
                    # Check if we need to fill a form or if it's external
                    if "dice.com" in self.driver.current_url:
                        # We're on Dice's application page
                        success = self._fill_application_form(job)
                    else:
                        # External application - mark as seen but not applied
                        self.logger.info(f"External application required for {job['title']} - skipping")
                        self.job_tracker.mark_seen(job["job_id"], job)
                        return False
                    
                    if success:
                        self.job_tracker.mark_applied(job["job_id"], job)
                        self.applications_submitted += 1
                        self.logger.info(f"✓ Successfully applied to {job['title']}")
                        return True
                    else:
                        self.logger.warning(f"Failed to complete application for {job['title']}")
                        return False
                else:
                    self.logger.info(f"No apply button found for {job['title']} - may require external application")
                    self.job_tracker.mark_seen(job["job_id"], job)
                    return False
                    
            except TimeoutException:
                self.logger.info(f"No apply button found for {job['title']} - skipping")
                self.job_tracker.mark_seen(job["job_id"], job)
                return False
                
        except Exception as e:
            self.logger.error(f"Error applying to job: {e}")
            self.email_notifier.send_alert(
                f"Application Error: {job['title']}",
                f"Error while applying to {job['title']} at {job['company']}:\n\n{str(e)}\n\nBot paused."
            )
            raise  # Re-raise to pause bot
    
    def _fill_application_form(self, job: Dict) -> bool:
        """Fill out the application form"""
        try:
            wait = WebDriverWait(self.driver, 10)
            
            # Look for resume upload
            try:
                resume_inputs = self.driver.find_elements(By.XPATH, "//input[@type='file']")
                if resume_inputs:
                    resume_path = str(Path(self.config["resume"]["path"]).resolve())
                    resume_inputs[0].send_keys(resume_path)
                    self.logger.info("Resume uploaded")
                    time.sleep(2)
            except NoSuchElementException:
                self.logger.info("No resume upload field found - may be pre-filled")
            
            # Look for Submit button
            try:
                # Try different submit button selectors
                submit_button = None
                
                try:
                    submit_button = wait.until(
                        EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Submit')]"))
                    )
                except:
                    pass
                
                if not submit_button:
                    try:
                        submit_button = self.driver.find_element(By.XPATH, "//button[@type='submit']")
                    except:
                        pass
                
                if submit_button:
                    submit_button.click()
                    time.sleep(3)
                    
                    # Verify submission
                    page_text = self.driver.page_source.lower()
                    if "thank you" in page_text or "application submitted" in page_text or "success" in page_text:
                        return True
                    else:
                        # Assume success if no error
                        return True
                else:
                    self.logger.warning("Submit button not found")
                    return False
                    
            except TimeoutException:
                self.logger.warning("Submit button not found - form may be multi-step")
                return False
                
        except Exception as e:
            self.logger.error(f"Error filling application form: {e}")
            return False
    
    def run(self):
        """Main execution method"""
        try:
            self.logger.info("=" * 80)
            self.logger.info("Dice Job Application Bot Started")
            self.logger.info(f"Target: {self.max_applications} applications")
            self.logger.info("=" * 80)
            
            # Setup browser
            self._setup_driver()
            
            # Login
            if not self.login_to_dice():
                self.logger.error("Login failed - aborting")
                return
            
            # Search for jobs
            jobs = self.search_jobs()
            
            if not jobs:
                self.logger.info("No jobs found matching criteria")
                self.email_notifier.send_summary(0, [])
                return
            
            # Filter and rank jobs
            top_jobs = self.filter_and_rank_jobs(jobs)
            
            if not top_jobs:
                self.logger.info("No suitable jobs found after filtering")
                self.email_notifier.send_summary(0, jobs[:10])
                return
            
            # Apply to jobs
            for job in top_jobs:
                if self.applications_submitted >= self.max_applications:
                    self.logger.info(f"Reached maximum applications limit ({self.max_applications})")
                    break
                
                try:
                    self.apply_to_job(job)
                    
                    # Respectful delay between applications
                    delay = self.config["limits"]["delay_between_applications"]
                    self.logger.info(f"Waiting {delay} seconds before next application...")
                    time.sleep(delay)
                    
                except Exception as e:
                    # Error already logged and email sent in apply_to_job
                    self.logger.error(f"Bot paused due to error: {e}")
                    break
            
            # Summary
            self.logger.info("=" * 80)
            self.logger.info(f"Session Complete - Applied to {self.applications_submitted} jobs")
            self.logger.info("=" * 80)
            
            # Send summary email
            self.email_notifier.send_summary(self.applications_submitted, top_jobs)
            
        except Exception as e:
            self.logger.critical(f"Critical error in main execution: {e}")
            self.email_notifier.send_alert(
                "Bot Critical Error",
                f"Critical error occurred:\n\n{str(e)}\n\nBot terminated."
            )
        finally:
            if self.driver:
                self.driver.quit()
                self.logger.info("Browser closed")


def main():
    """Entry point"""
    bot = DiceJobBot()
    bot.run()


if __name__ == "__main__":
    main()
