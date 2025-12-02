import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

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
    search_url = "https://www.dice.com/jobs?q=Data%20Engineer&location=Remote&remote=true&filters.postedDate=ONE"
    print(f"Navigating to: {search_url}")
    driver.get(search_url)
    time.sleep(5)
    
    # Find all job elements
    job_elements = driver.find_elements(By.CSS_SELECTOR, "[data-testid*='job']")
    print(f"\nFound {len(job_elements)} job elements\n")
    
    # Look at first 3 jobs in detail
    for i, elem in enumerate(job_elements[:3], 1):
        print("="*80)
        print(f"JOB #{i}")
        print("="*80)
        
        # Try to extract job data
        print("\nTrying to find job title...")
        title_selectors = [
            "a[data-cy='card-title-link']",
            "a[id^='position']",
            "a[href*='/job']",
            "h2 a",
            "h3 a",
        ]
        
        for selector in title_selectors:
            try:
                title_elem = elem.find_element(By.CSS_SELECTOR, selector)
                title = title_elem.text
                url = title_elem.get_attribute("href")
                print(f"✓ Title: {title}")
                print(f"✓ URL: {url}")
                break
            except:
                pass
        
        print("\nTrying to find company...")
        company_selectors = [
            "[data-cy='search-result-company-name']",
            "span[class*='company']",
            "div[class*='company']",
        ]
        
        for selector in company_selectors:
            try:
                company_elem = elem.find_element(By.CSS_SELECTOR, selector)
                company = company_elem.text
                print(f"✓ Company: {company}")
                break
            except:
                pass
        
        print("\nTrying to find location...")
        location_selectors = [
            "[data-cy='search-result-location']",
            "span[class*='location']",
            "div[class*='location']",
        ]
        
        for selector in location_selectors:
            try:
                location_elem = elem.find_element(By.CSS_SELECTOR, selector)
                location = location_elem.text
                print(f"✓ Location: {location}")
                break
            except:
                pass
        
        # Show raw HTML for first job
        if i == 1:
            print("\n--- RAW HTML (first 500 chars) ---")
            print(elem.get_attribute('outerHTML')[:500])
        
        print("\n")
    
    input("Press Enter to close browser...")
    
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
finally:
    driver.quit()
