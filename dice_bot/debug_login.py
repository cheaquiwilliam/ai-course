import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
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
    print("Navigating to Dice login page...")
    driver.get("https://www.dice.com/dashboard/login")
    
    # Take screenshot
    driver.save_screenshot("debug_1_login_page.png")
    print("Screenshot saved: debug_1_login_page.png")
    
    time.sleep(3)
    
    # Print page source to see what elements exist
    print("\nLooking for email field...")
    try:
        # Try different selectors
        selectors_to_try = [
            ("ID", "email"),
            ("NAME", "email"),
            ("CSS", "input[type='email']"),
            ("CSS", "input[name='email']"),
            ("XPATH", "//input[@type='email']")
        ]
        
        for sel_type, selector in selectors_to_try:
            try:
                if sel_type == "ID":
                    elem = driver.find_element(By.ID, selector)
                elif sel_type == "NAME":
                    elem = driver.find_element(By.NAME, selector)
                elif sel_type == "CSS":
                    elem = driver.find_element(By.CSS_SELECTOR, selector)
                elif sel_type == "XPATH":
                    elem = driver.find_element(By.XPATH, selector)
                print(f"✓ Found email field with {sel_type}: {selector}")
                break
            except:
                print(f"✗ Not found with {sel_type}: {selector}")
                
    except Exception as e:
        print(f"Error finding email field: {e}")
    
    print("\nLooking for password field...")
    try:
        selectors_to_try = [
            ("ID", "password"),
            ("NAME", "password"),
            ("CSS", "input[type='password']"),
            ("CSS", "input[name='password']"),
            ("XPATH", "//input[@type='password']")
        ]
        
        for sel_type, selector in selectors_to_try:
            try:
                if sel_type == "ID":
                    elem = driver.find_element(By.ID, selector)
                elif sel_type == "NAME":
                    elem = driver.find_element(By.NAME, selector)
                elif sel_type == "CSS":
                    elem = driver.find_element(By.CSS_SELECTOR, selector)
                elif sel_type == "XPATH":
                    elem = driver.find_element(By.XPATH, selector)
                print(f"✓ Found password field with {sel_type}: {selector}")
                break
            except:
                print(f"✗ Not found with {sel_type}: {selector}")
                
    except Exception as e:
        print(f"Error finding password field: {e}")
    
    print("\nPage title:", driver.title)
    print("Current URL:", driver.current_url)
    
    input("\nPress Enter to close browser...")
    
except Exception as e:
    print(f"Error: {e}")
finally:
    driver.quit()
