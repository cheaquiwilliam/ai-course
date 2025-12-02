"""
Utility functions for Dice Auto-Applier
"""

import random
import time
import logging
from datetime import datetime
from pathlib import Path
from functools import wraps
from typing import Callable, Any

from colorama import Fore, Style, init

# Initialize colorama for Windows support
init()


def setup_logging(logs_dir: Path, level: int = logging.INFO) -> logging.Logger:
    """
    Configure logging with both file and console handlers
    
    Args:
        logs_dir: Directory for log files
        level: Logging level
        
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger("dice_auto_applier")
    logger.setLevel(level)
    
    # Clear any existing handlers
    logger.handlers.clear()
    
    # File handler - detailed logs
    log_file = logs_dir / f"dice_applier_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_format = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(file_format)
    logger.addHandler(file_handler)
    
    # Console handler - colored output
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(ColoredFormatter())
    logger.addHandler(console_handler)
    
    return logger


class ColoredFormatter(logging.Formatter):
    """Custom formatter with colored output for console"""
    
    COLORS = {
        logging.DEBUG: Fore.CYAN,
        logging.INFO: Fore.GREEN,
        logging.WARNING: Fore.YELLOW,
        logging.ERROR: Fore.RED,
        logging.CRITICAL: Fore.RED + Style.BRIGHT,
    }
    
    def format(self, record: logging.LogRecord) -> str:
        color = self.COLORS.get(record.levelno, Fore.WHITE)
        reset = Style.RESET_ALL
        
        # Format the message
        timestamp = datetime.now().strftime('%H:%M:%S')
        level = record.levelname[:4]
        message = record.getMessage()
        
        return f"{Fore.BLUE}{timestamp}{reset} | {color}{level}{reset} | {message}"


def random_delay(min_seconds: int, max_seconds: int) -> float:
    """
    Sleep for a random duration to appear human-like
    
    Args:
        min_seconds: Minimum delay
        max_seconds: Maximum delay
        
    Returns:
        Actual delay used
    """
    delay = random.uniform(min_seconds, max_seconds)
    time.sleep(delay)
    return delay


def retry_on_exception(
    max_retries: int = 3,
    delay: float = 2.0,
    exceptions: tuple = (Exception,)
) -> Callable:
    """
    Decorator to retry function on specified exceptions
    
    Args:
        max_retries: Maximum number of retry attempts
        delay: Delay between retries in seconds
        exceptions: Tuple of exception types to catch
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            last_exception = None
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_retries:
                        time.sleep(delay * (attempt + 1))  # Exponential backoff
                    continue
            raise last_exception
        return wrapper
    return decorator


def sanitize_filename(text: str) -> str:
    """
    Remove/replace characters that are invalid in filenames
    
    Args:
        text: Original text
        
    Returns:
        Sanitized filename-safe string
    """
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        text = text.replace(char, '_')
    return text.strip()


def parse_salary(salary_text: str) -> tuple[float | None, float | None]:
    """
    Parse salary text from job posting to extract min/max hourly rate
    
    Args:
        salary_text: Raw salary string (e.g., "$55 - $75 /hr")
        
    Returns:
        Tuple of (min_salary, max_salary) or (None, None) if unparseable
    """
    import re
    
    if not salary_text:
        return None, None
    
    # Clean the text
    text = salary_text.lower().replace(',', '').replace('$', '')
    
    # Check if it's hourly
    is_hourly = '/hr' in text or 'hour' in text or '/h' in text
    
    # Extract numbers
    numbers = re.findall(r'(\d+(?:\.\d+)?)', text)
    
    if not numbers:
        return None, None
    
    numbers = [float(n) for n in numbers]
    
    # If yearly, convert to hourly (assuming 2080 hours/year)
    if not is_hourly and numbers[0] > 1000:
        numbers = [n / 2080 for n in numbers]
    
    if len(numbers) >= 2:
        return min(numbers[:2]), max(numbers[:2])
    elif len(numbers) == 1:
        return numbers[0], numbers[0]
    
    return None, None


def format_duration(seconds: float) -> str:
    """Format seconds into human-readable duration"""
    if seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = seconds / 60
        return f"{minutes:.1f}m"
    else:
        hours = seconds / 3600
        return f"{hours:.1f}h"


def print_banner():
    """Print application banner"""
    banner = f"""
{Fore.CYAN}╔══════════════════════════════════════════════════════════╗
║                  DICE AUTO-APPLIER v1.0                  ║
║              Automated Job Application Tool              ║
╚══════════════════════════════════════════════════════════╝{Style.RESET_ALL}
"""
    print(banner)


def print_summary(applied: int, skipped: int, failed: int, duration: float):
    """Print session summary"""
    total = applied + skipped + failed
    print(f"""
{Fore.CYAN}╔══════════════════════════════════════════════════════════╗
║                    SESSION SUMMARY                       ║
╠══════════════════════════════════════════════════════════╣
║  {Fore.GREEN}✓ Applied:  {applied:>4}{Fore.CYAN}                                        ║
║  {Fore.YELLOW}○ Skipped:  {skipped:>4}{Fore.CYAN}                                        ║
║  {Fore.RED}✗ Failed:   {failed:>4}{Fore.CYAN}                                        ║
║  ─────────────────                                       ║
║  Total:     {total:>4}                                        ║
║  Duration:  {format_duration(duration):<6}                                      ║
╚══════════════════════════════════════════════════════════╝{Style.RESET_ALL}
""")
