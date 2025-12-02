import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import yaml

# Load config
config = yaml.safe_load(open('config/config.yaml'))

# Setup Chrome
chrome_options = Options()
chrome_options.add_argument("--disable-blink-features=AutomationControlled")
chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
chrome_options.add_experimental_option("useAutomationExtension", False)

# Fix driver path
driver_path = ChromeDriverManager().install()
if 'THIRD_PARTY_NOTICES' in driver_path:
    import os
    driver_dir = os.path.dirname(driver_path)
    driver_path = os.path.join(driver_dir, 'chromedriver.exe')

service = Service(driver_path)
driver = webdriver.Chrome(service=service, options=chrome_options)

try:
    # Navigate directly to search (skip login for faster testing)
    search_url = "https://www.dice.com/jobs?q=Data%20Engineer&location=Remote&remote=true&filters.postedDate=ONE"
    print(f"Navigating to: {search_url}")
    driver.get(search_url)
    
    time.sleep(5)  # Wait for page to load
    
    # Take screenshot
    driver.save_screenshot("debug_search_results.png")
    print("Screenshot saved: debug_search_results.png")
    
    # Try to find job cards with different selectors
    print("\n" + "="*80)
    print("Testing different selectors for job cards:")
    print("="*80)
    
    selectors = [
        ("CSS", "[data-cy='search-result-card']"),
        ("CSS", ".card"),
        ("CSS", "div[class*='card']"),
        ("CSS", "div[id^='job']"),
        ("CSS", "article"),
        ("CSS", "[class*='search-result']"),
        ("CSS", "[class*='job-card']"),
        ("CSS", "[data-testid*='job']"),
        ("CSS", "a[id^='position']"),
        ("XPATH", "//div[contains(@class, 'search')]//a"),
    ]
    
    for sel_type, selector in selectors:
        try:
            if sel_type == "CSS":
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
            else:
                elements = driver.find_elements(By.XPATH, selector)
            
            count = len(elements)
            if count > 0:
                print(f"✓ Found {count} elements with {sel_type}: {selector}")
                if count < 10:  # Show details for small matches
                    for i, elem in enumerate(elements[:3], 1):
                        try:
                            text = elem.text[:100] if elem.text else "[no text]"
                            print(f"    {i}. {text}...")
                        except:
                            pass
            else:
                print(f"✗ Found 0 elements with {sel_type}: {selector}")
        except Exception as e:
            print(f"✗ Error with {sel_type}: {selector} - {e}")
    
    print("\n" + "="*80)
    print("Page title:", driver.title)
    print("Current URL:", driver.current_url)
    print("="*80)
    
    # Save page source for analysis
    with open("debug_page_source.html", "w", encoding="utf-8") as f:
        f.write(driver.page_source)
    print("\nPage source saved to: debug_page_source.html")
    
    input("\nPress Enter to close browser...")
    
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
finally:
    driver.quit()
