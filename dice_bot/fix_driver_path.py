# Read the file
with open('dice_job_bot.py', 'r') as f:
    content = f.read()

# Find and replace the ChromeDriverManager line
old_line = '            service = Service(ChromeDriverManager().install())'
new_line = '''            # Get driver path and fix if it points to wrong file
            driver_path = ChromeDriverManager().install()
            # Fix webdriver-manager bug: ensure we point to chromedriver.exe, not THIRD_PARTY_NOTICES
            if 'THIRD_PARTY_NOTICES' in driver_path:
                import os
                driver_dir = os.path.dirname(driver_path)
                driver_path = os.path.join(driver_dir, 'chromedriver.exe')
                self.logger.info(f"Fixed driver path to: {driver_path}")
            service = Service(driver_path)'''

content = content.replace(old_line, new_line)

# Write back
with open('dice_job_bot.py', 'w') as f:
    f.write(content)

print("✓ Fixed driver path issue in dice_job_bot.py")
