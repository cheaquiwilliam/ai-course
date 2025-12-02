"""
Dice Client - Browser automation for Dice.com job applications
"""

import time
import logging
from dataclasses import dataclass
from typing import Generator, Optional

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException, 
    NoSuchElementException,
    ElementClickInterceptedException,
    StaleElementReferenceException
)
from webdriver_manager.chrome import ChromeDriverManager

from .config import AppConfig, DiceURLs, SearchConfig
from .tracker import ApplicationTracker, ApplicationStatus
from .utils import random_delay, parse_salary, retry_on_exception


logger = logging.getLogger("dice_auto_applier")


@dataclass
class JobListing:
    """Represents a job listing from Dice"""
    job_id: str
    title: str
    company: str
    location: str
    salary: str
    url: str
    is_easy_apply: bool
    element: any  # Selenium WebElement reference


class DiceClient:
    """
    Handles all Dice.com browser automation
    """
    
    # Selectors (may need updates if Dice changes their site)
    SELECTORS = {
        # Login page - Dice uses a two-step login process
        # Step 1: Email entry
        "email_input": "//input[@type='email' or @name='email' or @id='email' or contains(@placeholder,'email') or contains(@placeholder,'Email')]",
        "email_continue_button": "//button[@type='submit' or contains(text(),'Sign In') or contains(text(),'Continue') or contains(text(),'Next')]",
        # Step 2: Password entry (appears after email submission)
        "password_input": "//input[@type='password' or @name='password' or @id='password']",
        "login_button": "//button[@type='submit' or contains(text(),'Sign In') or contains(text(),'Log In') or contains(text(),'Login')]",
        "login_form": "//form",
        
        # Search results - Dice uses various class names, try multiple
        "job_card": "//div[contains(@class,'card') and contains(@class,'search')]|//dhi-search-card|//div[contains(@class,'job-card')]|//a[contains(@class,'card-title')]/..",
        "job_title": ".//a[contains(@class,'card-title') or contains(@data-cy,'card-title')]|.//h5//a|.//a[contains(@href,'/job-detail/')]",
        "company_name": ".//*[contains(@class,'company') or contains(@data-cy,'company')]|.//span[contains(@class,'company')]",
        "job_location": ".//*[contains(@class,'location') or contains(@data-cy,'location')]|.//span[contains(@class,'location')]",
        "job_salary": ".//*[contains(@class,'compensation') or contains(@data-cy,'compensation') or contains(@class,'salary')]",
        "easy_apply_badge": ".//*[contains(@class,'easy-apply') or contains(text(),'Easy Apply')]",
        
        # Job detail page
        "apply_button": "//button[contains(@class, 'apply-button')]",
        "easy_apply_button": "//apply-button-wc",
        "submit_application": "//button[contains(text(), 'Submit') or contains(text(), 'Apply')]",
        "application_success": "//*[contains(text(), 'Application submitted') or contains(text(), 'applied')]",
        
        # Pagination
        "next_page": "//button[@aria-label='Next']",
        "page_numbers": "//nav[@aria-label='pagination']//button",
        
        # Modals/popups
        "close_modal": "//button[@aria-label='Close' or @aria-label='close']",
    }
    
    def __init__(self, config: AppConfig, tracker: ApplicationTracker):
        """
        Initialize Dice client
        
        Args:
            config: Application configuration
            tracker: Application tracker instance
        """
        self.config = config
        self.tracker = tracker
        self.driver: Optional[webdriver.Chrome] = None
        self.wait: Optional[WebDriverWait] = None
        self._is_logged_in = False
    
    def _setup_driver(self) -> webdriver.Chrome:
        """Configure and create Chrome WebDriver"""
        options = Options()
        
        # Basic options
        options.add_argument("--start-maximized")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)
        
        # Headless mode if configured
        if self.config.browser.headless:
            options.add_argument("--headless=new")
            options.add_argument("--window-size=1920,1080")
        
        # Anti-detection measures
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-extensions")
        
        # User agent to appear more human-like
        options.add_argument(
            "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
        
        # Use webdriver-manager to auto-download correct ChromeDriver
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
        
        # Additional anti-detection
        driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
            "source": """
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                })
            """
        })
        
        return driver
    
    def start(self):
        """Start browser session"""
        logger.info("Starting Chrome browser...")
        self.driver = self._setup_driver()
        self.wait = WebDriverWait(self.driver, 15)
        logger.info("Browser started successfully")
    
    def stop(self):
        """Close browser session"""
        if self.driver:
            logger.info("Closing browser...")
            self.driver.quit()
            self.driver = None
            self.wait = None
            self._is_logged_in = False
    
    def __enter__(self):
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop()
        return False
    
    @retry_on_exception(max_retries=2, exceptions=(TimeoutException,))
    def login(self) -> bool:
        """
        Log into Dice.com (handles two-step login flow)
        
        Returns:
            True if login successful, False otherwise
        """
        logger.info("Navigating to Dice login page...")
        self.driver.get(DiceURLs.LOGIN)
        
        random_delay(3, 5)  # Wait for page load
        
        try:
            # STEP 1: Enter email
            logger.info("Step 1: Entering email...")
            
            # Try multiple selectors for email input
            email_input = None
            email_selectors = [
                "//input[@type='email']",
                "//input[@name='email']",
                "//input[@id='email']",
                "//input[contains(@placeholder,'mail')]",
                "//input[contains(@class,'email')]",
                "//input[@autocomplete='email']",
                "//input[@autocomplete='username']",
            ]
            
            for selector in email_selectors:
                try:
                    email_input = self.wait.until(
                        EC.presence_of_element_located((By.XPATH, selector))
                    )
                    logger.debug(f"Found email input with selector: {selector}")
                    break
                except TimeoutException:
                    continue
            
            if not email_input:
                logger.error("Could not find email input field")
                # Take screenshot for debugging
                self.driver.save_screenshot("login_debug_email.png")
                logger.info("Screenshot saved: login_debug_email.png")
                return False
            
            email_input.clear()
            email_input.send_keys(self.config.credentials.email)
            
            random_delay(1, 2)
            
            # Click continue/sign-in button after email
            continue_selectors = [
                "//button[@type='submit']",
                "//button[contains(text(),'Sign In')]",
                "//button[contains(text(),'Continue')]", 
                "//button[contains(text(),'Next')]",
                "//input[@type='submit']",
                "//button[contains(@class,'submit')]",
            ]
            
            continue_clicked = False
            for selector in continue_selectors:
                try:
                    continue_btn = self.driver.find_element(By.XPATH, selector)
                    if continue_btn.is_displayed() and continue_btn.is_enabled():
                        continue_btn.click()
                        continue_clicked = True
                        logger.debug(f"Clicked continue with selector: {selector}")
                        break
                except NoSuchElementException:
                    continue
            
            if not continue_clicked:
                # Try pressing Enter instead
                email_input.send_keys(Keys.RETURN)
                logger.debug("Pressed Enter to submit email")
            
            random_delay(2, 4)  # Wait for password field to appear
            
            # STEP 2: Enter password
            logger.info("Step 2: Entering password...")
            
            password_input = None
            password_selectors = [
                "//input[@type='password']",
                "//input[@name='password']",
                "//input[@id='password']",
                "//input[contains(@placeholder,'assword')]",
                "//input[@autocomplete='current-password']",
            ]
            
            # Wait a bit longer for password field since it loads dynamically
            for attempt in range(3):
                for selector in password_selectors:
                    try:
                        password_input = WebDriverWait(self.driver, 5).until(
                            EC.presence_of_element_located((By.XPATH, selector))
                        )
                        logger.debug(f"Found password input with selector: {selector}")
                        break
                    except TimeoutException:
                        continue
                
                if password_input:
                    break
                    
                logger.debug(f"Password field not found, attempt {attempt + 1}/3, waiting...")
                random_delay(2, 3)
            
            if not password_input:
                logger.error("Could not find password input field")
                # Take screenshot for debugging
                self.driver.save_screenshot("login_debug_password.png")
                logger.info("Screenshot saved: login_debug_password.png")
                logger.info(f"Current URL: {self.driver.current_url}")
                return False
            
            password_input.clear()
            password_input.send_keys(self.config.credentials.password)
            
            random_delay(1, 2)
            
            # Click final login button
            login_selectors = [
                "//button[@type='submit']",
                "//button[contains(text(),'Sign In')]",
                "//button[contains(text(),'Log In')]",
                "//button[contains(text(),'Login')]",
                "//input[@type='submit']",
            ]
            
            login_clicked = False
            for selector in login_selectors:
                try:
                    login_btn = self.driver.find_element(By.XPATH, selector)
                    if login_btn.is_displayed() and login_btn.is_enabled():
                        login_btn.click()
                        login_clicked = True
                        logger.debug(f"Clicked login with selector: {selector}")
                        break
                except NoSuchElementException:
                    continue
            
            if not login_clicked:
                # Try pressing Enter
                password_input.send_keys(Keys.RETURN)
                logger.debug("Pressed Enter to submit login")
            
            # Wait for login to complete
            random_delay(4, 6)
            
            # Check if we're logged in
            current_url = self.driver.current_url.lower()
            page_source = self.driver.page_source.lower()
            
            # Success indicators
            if any(indicator in current_url for indicator in ["dashboard", "home", "jobs", "profile"]):
                logger.info("Login successful! (URL indicates dashboard)")
                self._is_logged_in = True
                return True
            
            if any(indicator in page_source for indicator in ["sign out", "log out", "my profile", "my jobs"]):
                logger.info("Login successful! (Page contains logged-in elements)")
                self._is_logged_in = True
                return True
            
            # Failure indicators
            if "login" in current_url and "error" in page_source:
                logger.error("Login failed - invalid credentials or account issue")
                return False
            
            if "login" not in current_url:
                # Redirected away from login, probably successful
                logger.info("Login appears successful (redirected from login page)")
                self._is_logged_in = True
                return True
            
            logger.warning("Login status uncertain - may need manual verification")
            logger.info(f"Current URL: {self.driver.current_url}")
            self.driver.save_screenshot("login_debug_status.png")
            return False
                
        except TimeoutException as e:
            logger.error(f"Timeout waiting for login page elements: {e}")
            self.driver.save_screenshot("login_debug_timeout.png")
            return False
        except Exception as e:
            logger.error(f"Login failed: {str(e)}")
            self.driver.save_screenshot("login_debug_error.png")
            return False
    
    def search_jobs(self) -> str:
        """
        Navigate to job search with configured parameters
        
        Returns:
            Search URL used
        """
        search_url = DiceURLs.search_url(self.config.search)
        logger.info(f"Searching for jobs: {self.config.search.job_title}")
        logger.info(f"Location: {self.config.search.location}")
        logger.info(f"URL: {search_url}")
        
        self.driver.get(search_url)
        random_delay(3, 5)  # Wait for results to load
        
        return search_url
    
    def _extract_job_listings(self) -> list[JobListing]:
        """Extract job listings from current search results page"""
        listings = []
        
        # Multiple selector strategies for finding job cards
        job_card_selectors = [
            "//div[contains(@class,'card') and contains(@class,'search')]",
            "//dhi-search-card",
            "//div[contains(@class,'job-card')]",
            "//div[@data-cy='search-result-job-card']",
            "//div[contains(@class,'search-result')]",
            "//article[contains(@class,'job')]",
            # Find all links to job details and get their parent containers
            "//a[contains(@href,'/job-detail/')]//ancestor::div[contains(@class,'card')]",
        ]
        
        job_cards = []
        
        # Try each selector until we find job cards
        for selector in job_card_selectors:
            try:
                # Wait briefly for each selector
                cards = WebDriverWait(self.driver, 3).until(
                    EC.presence_of_all_elements_located((By.XPATH, selector))
                )
                if cards:
                    job_cards = cards
                    logger.debug(f"Found {len(cards)} job cards with selector: {selector}")
                    break
            except TimeoutException:
                continue
            except Exception as e:
                logger.debug(f"Selector {selector} failed: {e}")
                continue
        
        # Alternative: Find all job detail links and work backwards
        if not job_cards:
            logger.debug("No job cards found with standard selectors, trying link-based approach")
            try:
                job_links = self.driver.find_elements(By.XPATH, "//a[contains(@href,'/job-detail/')]")
                logger.debug(f"Found {len(job_links)} job links")
                
                for link in job_links:
                    try:
                        url = link.get_attribute("href")
                        title = link.text.strip()
                        
                        if not title or not url:
                            continue
                        
                        job_id = self._extract_job_id(url)
                        
                        # Try to get parent element for more context
                        try:
                            parent = link.find_element(By.XPATH, "./..")
                            parent_text = parent.text
                        except:
                            parent_text = ""
                        
                        # The search results page URL filter=easyApply means all are Easy Apply
                        is_easy_apply = "easyApply=true" in self.driver.current_url
                        
                        listing = JobListing(
                            job_id=job_id,
                            title=title if title else "Unknown Title",
                            company="See listing",  # Will be visible on click
                            location="See listing",
                            salary="",
                            url=url,
                            is_easy_apply=is_easy_apply,
                            element=link
                        )
                        
                        # Avoid duplicates
                        if not any(l.job_id == job_id for l in listings):
                            listings.append(listing)
                            
                    except (StaleElementReferenceException, NoSuchElementException) as e:
                        logger.debug(f"Could not process link: {e}")
                        continue
                        
                if listings:
                    logger.info(f"Extracted {len(listings)} jobs using link-based approach")
                    return listings
                    
            except Exception as e:
                logger.debug(f"Link-based approach failed: {e}")
        
        # Process job cards if found with standard approach
        if job_cards:
            logger.debug(f"Processing {len(job_cards)} job cards")
            
            for card in job_cards:
                try:
                    # Extract job details - try multiple selectors for each field
                    title = ""
                    url = ""
                    
                    # Title selectors
                    title_selectors = [
                        ".//a[contains(@class,'card-title')]",
                        ".//a[contains(@data-cy,'card-title')]",
                        ".//h5//a",
                        ".//a[contains(@href,'/job-detail/')]",
                        ".//a[@class='card-title-link']",
                    ]
                    
                    for sel in title_selectors:
                        try:
                            title_elem = card.find_element(By.XPATH, sel)
                            title = title_elem.text.strip()
                            url = title_elem.get_attribute("href")
                            if title and url:
                                break
                        except NoSuchElementException:
                            continue
                    
                    if not url:
                        logger.debug("Could not find job URL, skipping card")
                        continue
                    
                    job_id = self._extract_job_id(url)
                    
                    # Company
                    company = "Unknown"
                    company_selectors = [
                        ".//*[contains(@class,'company')]",
                        ".//*[contains(@data-cy,'company')]",
                        ".//span[contains(@class,'company')]",
                        ".//a[contains(@href,'/company/')]",
                    ]
                    for sel in company_selectors:
                        try:
                            company = card.find_element(By.XPATH, sel).text.strip()
                            if company:
                                break
                        except NoSuchElementException:
                            continue
                    
                    # Location
                    location = "Not specified"
                    location_selectors = [
                        ".//*[contains(@class,'location')]",
                        ".//*[contains(@data-cy,'location')]",
                        ".//span[contains(@class,'location')]",
                    ]
                    for sel in location_selectors:
                        try:
                            location = card.find_element(By.XPATH, sel).text.strip()
                            if location:
                                break
                        except NoSuchElementException:
                            continue
                    
                    # Salary
                    salary = ""
                    salary_selectors = [
                        ".//*[contains(@class,'compensation')]",
                        ".//*[contains(@data-cy,'compensation')]",
                        ".//*[contains(@class,'salary')]",
                        ".//*[contains(text(),'$')]",
                    ]
                    for sel in salary_selectors:
                        try:
                            salary = card.find_element(By.XPATH, sel).text.strip()
                            if salary and "$" in salary:
                                break
                        except NoSuchElementException:
                            continue
                    
                    # Check for Easy Apply badge
                    is_easy_apply = "easyApply=true" in self.driver.current_url
                    if not is_easy_apply:
                        easy_apply_selectors = [
                            ".//*[contains(@class,'easy-apply')]",
                            ".//*[contains(text(),'Easy Apply')]",
                            ".//*[contains(text(),'easy apply')]",
                        ]
                        for sel in easy_apply_selectors:
                            try:
                                card.find_element(By.XPATH, sel)
                                is_easy_apply = True
                                break
                            except NoSuchElementException:
                                continue
                    
                    listing = JobListing(
                        job_id=job_id,
                        title=title if title else "Unknown Title",
                        company=company,
                        location=location,
                        salary=salary,
                        url=url,
                        is_easy_apply=is_easy_apply,
                        element=card
                    )
                    listings.append(listing)
                    
                except (NoSuchElementException, StaleElementReferenceException) as e:
                    logger.debug(f"Could not extract job card: {e}")
                    continue
        
        if not listings:
            logger.warning("No job listings could be extracted from page")
            logger.debug(f"Current URL: {self.driver.current_url}")
            
        return listings
    
    def _extract_job_id(self, url: str) -> str:
        """Extract job ID from Dice job URL"""
        # Dice URLs typically contain job ID in path or query params
        # e.g., /job-detail/abc123 or ?id=abc123
        if "/job-detail/" in url:
            return url.split("/job-detail/")[-1].split("?")[0]
        elif "id=" in url:
            return url.split("id=")[-1].split("&")[0]
        else:
            # Fallback: use URL hash
            return str(hash(url))
    
    def _check_salary_requirement(self, salary_text: str) -> bool:
        """Check if job meets minimum salary requirement"""
        if not salary_text:
            # If no salary listed, let it through (user can decide)
            return True
        
        min_rate, _ = parse_salary(salary_text)
        
        if min_rate is None:
            return True  # Can't determine, let it through
        
        return min_rate >= self.config.search.min_salary
    
    def _apply_to_job(self, job: JobListing) -> tuple[bool, str]:
        """
        Apply to a specific job listing
        
        Args:
            job: Job listing to apply to
            
        Returns:
            Tuple of (success, error_message)
        """
        try:
            # Navigate to job page
            self.driver.get(job.url)
            random_delay(2, 4)
            
            # Look for Easy Apply button
            try:
                # Dice uses a web component for apply button
                apply_button = self.wait.until(
                    EC.element_to_be_clickable((By.XPATH, self.SELECTORS["easy_apply_button"]))
                )
            except TimeoutException:
                # Try alternative selector
                try:
                    apply_button = self.wait.until(
                        EC.element_to_be_clickable((By.XPATH, self.SELECTORS["apply_button"]))
                    )
                except TimeoutException:
                    return False, "Apply button not found"
            
            # Click apply
            apply_button.click()
            random_delay(2, 3)
            
            # Handle any confirmation dialogs
            try:
                submit_button = self.wait.until(
                    EC.element_to_be_clickable((By.XPATH, self.SELECTORS["submit_application"]))
                )
                submit_button.click()
                random_delay(2, 3)
            except TimeoutException:
                # Some Easy Apply jobs submit immediately
                pass
            
            # Check for success indication
            try:
                self.wait.until(
                    EC.presence_of_element_located((By.XPATH, self.SELECTORS["application_success"]))
                )
                return True, ""
            except TimeoutException:
                # Check if page changed or has applied indicator
                if "applied" in self.driver.page_source.lower():
                    return True, ""
                return False, "Could not confirm application submission"
                
        except ElementClickInterceptedException:
            return False, "Button click intercepted (possible popup)"
        except Exception as e:
            return False, str(e)
    
    def _close_popups(self):
        """Close any modal popups that might interfere"""
        try:
            close_buttons = self.driver.find_elements(
                By.XPATH, self.SELECTORS["close_modal"]
            )
            for button in close_buttons:
                try:
                    button.click()
                    random_delay(0.5, 1)
                except:
                    pass
        except:
            pass
    
    def _go_to_next_page(self) -> bool:
        """
        Navigate to next page of search results
        
        Returns:
            True if successfully navigated, False if no more pages
        """
        try:
            next_button = self.driver.find_element(By.XPATH, self.SELECTORS["next_page"])
            if next_button.is_enabled():
                next_button.click()
                random_delay(2, 4)
                return True
            return False
        except NoSuchElementException:
            return False
    
    def run_application_session(self) -> dict:
        """
        Run a complete application session
        
        Returns:
            Session statistics dictionary
        """
        if not self._is_logged_in:
            raise RuntimeError("Must login before running application session")
        
        # Navigate to search
        self.search_jobs()
        
        applications_this_session = 0
        pages_processed = 0
        max_pages = 5  # Limit pages to process
        
        rate_limit = self.config.rate_limit
        
        while applications_this_session < rate_limit.max_applications and pages_processed < max_pages:
            pages_processed += 1
            logger.info(f"Processing page {pages_processed}...")
            
            # Close any popups
            self._close_popups()
            
            # Get job listings on current page
            listings = self._extract_job_listings()
            logger.info(f"Found {len(listings)} jobs on page {pages_processed}")
            
            for job in listings:
                # Check if we've hit our limit
                if applications_this_session >= rate_limit.max_applications:
                    logger.info("Reached maximum applications for session")
                    break
                
                # Take a break if needed
                if applications_this_session > 0 and applications_this_session % rate_limit.break_after == 0:
                    logger.info(f"Taking a {rate_limit.break_duration_minutes} minute break...")
                    time.sleep(rate_limit.break_duration_minutes * 60)
                
                logger.info(f"Processing: {job.title} at {job.company}")
                
                # Skip if already applied
                if self.tracker.is_already_applied(job.job_id):
                    logger.info(f"  → Skipping (already applied)")
                    self.tracker.record_application(
                        job_id=job.job_id,
                        title=job.title,
                        company=job.company,
                        location=job.location,
                        salary=job.salary,
                        url=job.url,
                        status=ApplicationStatus.ALREADY_APPLIED
                    )
                    continue
                
                # Check Easy Apply
                if not job.is_easy_apply:
                    logger.info(f"  → Skipping (not Easy Apply)")
                    self.tracker.record_application(
                        job_id=job.job_id,
                        title=job.title,
                        company=job.company,
                        location=job.location,
                        salary=job.salary,
                        url=job.url,
                        status=ApplicationStatus.NOT_EASY_APPLY
                    )
                    continue
                
                # Check salary requirement
                if not self._check_salary_requirement(job.salary):
                    logger.info(f"  → Skipping (salary below ${self.config.search.min_salary}/hr)")
                    self.tracker.record_application(
                        job_id=job.job_id,
                        title=job.title,
                        company=job.company,
                        location=job.location,
                        salary=job.salary,
                        url=job.url,
                        status=ApplicationStatus.SALARY_TOO_LOW
                    )
                    continue
                
                # Apply to job
                success, error = self._apply_to_job(job)
                
                if success:
                    logger.info(f"  → ✓ Applied successfully!")
                    self.tracker.record_application(
                        job_id=job.job_id,
                        title=job.title,
                        company=job.company,
                        location=job.location,
                        salary=job.salary,
                        url=job.url,
                        status=ApplicationStatus.APPLIED
                    )
                    applications_this_session += 1
                else:
                    logger.warning(f"  → ✗ Failed: {error}")
                    self.tracker.record_application(
                        job_id=job.job_id,
                        title=job.title,
                        company=job.company,
                        location=job.location,
                        salary=job.salary,
                        url=job.url,
                        status=ApplicationStatus.FAILED,
                        error_message=error
                    )
                
                # Random delay between applications
                delay = random_delay(rate_limit.min_delay, rate_limit.max_delay)
                logger.debug(f"  Waiting {delay:.1f}s before next job...")
                
                # Return to search results
                self.driver.back()
                random_delay(2, 3)
            
            # Try to go to next page
            if not self._go_to_next_page():
                logger.info("No more pages available")
                break
        
        return self.tracker.get_session_stats()