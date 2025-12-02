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
    
    print("\nTrying different job card selectors:")
    print("="*80)
    
    # Try more specific selectors
    selectors_to_try = [
        ("Job links with /job-detail/", "a[href*='/job-detail/']"),
        ("Data testid search-card", "[data-testid='search-card']"),
        ("Data testid job-card", "[data-testid='job-card']"),
        ("Dhi-card class", "dhi-card"),
        ("Class contains job-listing", "[class*='job-listing']"),
        ("Links with position ID", "a[id^='position']"),
        ("Div with job in class", "div[class*='job-']"),
        ("Section elements", "section"),
    ]
    
    for name, selector in selectors_to_try:
        try:
            elements = driver.find_elements(By.CSS_SELECTOR, selector)
            count = len(elements)
            print(f"{'✓' if count > 0 else '✗'} {name:40} -> {count} elements")
            
            # If found, show first element details
            if count > 0 and count < 100:
                elem = elements[0]
                print(f"    First element tag: {elem.tag_name}")
                try:
                    print(f"    First element text (first 100 chars): {elem.text[:100]}")
                except:
                    pass
                if elem.tag_name == 'a':
                    href = elem.get_attribute('href')
                    print(f"    First element href: {href}")
        except Exception as e:
            print(f"✗ {name:40} -> Error: {e}")
    
    # Try finding all links
    print("\n" + "="*80)
    print("Analyzing all links on the page:")
    all_links = driver.find_elements(By.TAG_NAME, "a")
    job_detail_links = [link for link in all_links if '/job-detail/' in link.get_attribute('href')]
    
    print(f"Total links on page: {len(all_links)}")
    print(f"Job detail links: {len(job_detail_links)}")
    
    if job_detail_links:
        print(f"\nFirst 5 job detail links:")
        for i, link in enumerate(job_detail_links[:5], 1):
            try:
                print(f"\n{i}. Title: {link.text}")
                print(f"   URL: {link.get_attribute('href')}")
                
                # Try to find parent container
                parent = link.find_element(By.XPATH, "./ancestor::div[@data-testid]")
                if parent:
                    print(f"   Parent testid: {parent.get_attribute('data-testid')}")
            except:
                print(f"   URL: {link.get_attribute('href')}")
    
    input("\nPress Enter to close browser...")
    
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
finally:
    driver.quit()
