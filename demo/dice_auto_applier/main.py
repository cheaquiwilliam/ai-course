#!/usr/bin/env python3
"""
Dice Auto-Applier - Main Entry Point
Automatically applies to jobs on Dice.com matching your criteria
"""

import sys
import time
import argparse
from pathlib import Path

from dice_auto_applier.config import AppConfig
from dice_auto_applier.dice_client import DiceClient
from dice_auto_applier.tracker import ApplicationTracker
from dice_auto_applier.utils import (
    setup_logging, 
    print_banner, 
    print_summary
)


def parse_args():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description="Automatically apply to jobs on Dice.com",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                    Run with settings from .env
  python main.py --headless         Run in headless mode (no browser window)
  python main.py --max 10           Apply to maximum 10 jobs
  python main.py --dry-run          Search only, don't apply
        """
    )
    
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run browser in headless mode (no visible window)"
    )
    
    parser.add_argument(
        "--max",
        type=int,
        default=None,
        help="Maximum number of applications (overrides .env setting)"
    )
    
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Search and list jobs without applying"
    )
    
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose/debug logging"
    )
    
    return parser.parse_args()


def run_dry_run(client: DiceClient, tracker: ApplicationTracker, logger):
    """Run in dry-run mode - search only, no applications"""
    logger.info("DRY RUN MODE - Will search but not apply")
    
    try:
        client.search_jobs()
        
        # Give page time to fully load
        import time
        time.sleep(5)
        
        # Get job listings
        listings = client._extract_job_listings()
        
        if not listings:
            logger.warning("No job listings found. The page may still be loading or selectors may need updating.")
            logger.info("Taking screenshot for debugging...")
            try:
                client.driver.save_screenshot("dry_run_debug.png")
                logger.info("Screenshot saved: dry_run_debug.png")
                logger.info(f"Current URL: {client.driver.current_url}")
                # Also save page source for debugging
                with open("dry_run_page_source.html", "w", encoding="utf-8") as f:
                    f.write(client.driver.page_source)
                logger.info("Page source saved: dry_run_page_source.html")
            except Exception as e:
                logger.warning(f"Could not save debug info: {e}")
            return
        
        logger.info(f"\nFound {len(listings)} jobs:\n")
        
        for i, job in enumerate(listings, 1):
            already_applied = "✓ APPLIED" if tracker.is_already_applied(job.job_id) else ""
            easy_apply = "Easy Apply" if job.is_easy_apply else "Standard"
            
            print(f"{i}. {job.title}")
            print(f"   Company:  {job.company}")
            print(f"   Location: {job.location}")
            print(f"   Salary:   {job.salary or 'Not listed'}")
            print(f"   Type:     {easy_apply} {already_applied}")
            print(f"   URL:      {job.url}")
            print()
            
    except Exception as e:
        logger.error(f"Error during dry run: {e}")
        try:
            client.driver.save_screenshot("dry_run_error.png")
            logger.info("Error screenshot saved: dry_run_error.png")
        except:
            pass
        raise


def main():
    """Main entry point"""
    args = parse_args()
    
    # Print banner
    print_banner()
    
    # Load configuration
    try:
        config = AppConfig.load()
    except ValueError as e:
        print(f"\n❌ Configuration Error: {e}")
        print("\nPlease copy .env.example to .env and fill in your credentials:")
        print("  cp .env.example .env")
        print("  # Then edit .env with your Dice.com email and password")
        sys.exit(1)
    
    # Override settings from command line
    if args.headless:
        config.browser.headless = True
    
    if args.max:
        config.rate_limit.max_applications = args.max
    
    # Setup logging
    import logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logger = setup_logging(config.logs_dir, level=log_level)
    
    logger.info("Configuration loaded successfully")
    logger.info(f"Job Search: {config.search.job_title}")
    logger.info(f"Location: {config.search.location}")
    logger.info(f"Min Salary: ${config.search.min_salary}/hr")
    logger.info(f"Max Applications: {config.rate_limit.max_applications}")
    
    # Initialize tracker
    tracker = ApplicationTracker(config.output_dir)
    logger.info(f"Total previous applications: {tracker.get_total_applications()}")
    
    # Run automation
    start_time = time.time()
    
    try:
        with DiceClient(config, tracker) as client:
            # Login
            logger.info("Logging into Dice.com...")
            if not client.login():
                logger.error("Failed to login to Dice.com")
                logger.error("Please check your credentials in .env file")
                sys.exit(1)
            
            if args.dry_run:
                run_dry_run(client, tracker, logger)
            else:
                # Run application session
                logger.info("Starting application session...")
                stats = client.run_application_session()
                
                # Print summary
                duration = time.time() - start_time
                print_summary(
                    applied=stats["applied"],
                    skipped=stats["skipped"],
                    failed=stats["failed"],
                    duration=duration
                )
                
                # Export session report
                report_path = tracker.export_session_report()
                logger.info(f"Session report saved to: {report_path}")
                
    except KeyboardInterrupt:
        logger.info("\nSession interrupted by user")
        duration = time.time() - start_time
        stats = tracker.get_session_stats()
        print_summary(
            applied=stats["applied"],
            skipped=stats["skipped"],
            failed=stats["failed"],
            duration=duration
        )
        
    except Exception as e:
        logger.exception(f"Unexpected error: {e}")
        sys.exit(1)
    
    logger.info("Session complete!")
    logger.info(f"Application log: {config.output_dir / 'applications.csv'}")


if __name__ == "__main__":
    main()