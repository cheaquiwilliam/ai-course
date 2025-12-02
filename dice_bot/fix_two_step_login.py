# Read the current bot code
with open('dice_job_bot.py', 'r') as f:
    content = f.read()

# Find and replace the login_to_dice method
old_login = '''    def login_to_dice(self) -> bool:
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
                f"Could not log in to Dice.com: {str(e)}\\n\\nPlease check credentials and try again."
            )
            return False'''

new_login = '''    def login_to_dice(self) -> bool:
        """Login to Dice.com with credentials (two-step login)"""
        try:
            self.logger.info("Navigating to Dice.com login page")
            self.driver.get("https://www.dice.com/dashboard/login")
            
            wait = WebDriverWait(self.driver, 15)
            
            # STEP 1: Enter email
            self.logger.info("Step 1: Entering email")
            email_field = wait.until(EC.presence_of_element_located((By.NAME, "email")))
            email_field.clear()
            email_field.send_keys(self.config["dice"]["username"])
            time.sleep(1)
            
            # Click "Sign In" or "Continue" button to go to password page
            self.logger.info("Clicking continue/sign-in button")
            try:
                # Try different button selectors
                continue_button = None
                try:
                    continue_button = self.driver.find_element(By.XPATH, "//button[@type='submit']")
                except:
                    pass
                
                if not continue_button:
                    try:
                        continue_button = self.driver.find_element(By.XPATH, "//button[contains(text(), 'Sign In')]")
                    except:
                        pass
                
                if not continue_button:
                    try:
                        continue_button = self.driver.find_element(By.CSS_SELECTOR, "button[type='submit']")
                    except:
                        pass
                
                if continue_button:
                    continue_button.click()
                    time.sleep(2)
                else:
                    self.logger.error("Could not find continue button")
                    return False
                    
            except Exception as e:
                self.logger.error(f"Error clicking continue button: {e}")
                return False
            
            # STEP 2: Enter password (on second page)
            self.logger.info("Step 2: Entering password")
            try:
                # Wait for password field to appear
                password_field = wait.until(EC.presence_of_element_located((By.NAME, "password")))
                password_field.clear()
                password_field.send_keys(self.config["dice"]["password"])
                time.sleep(1)
                
                # Click final "Sign In" button
                self.logger.info("Clicking final sign-in button")
                signin_button = self.driver.find_element(By.XPATH, "//button[@type='submit']")
                signin_button.click()
                
            except Exception as e:
                self.logger.warning(f"Password field not found - may be single-step login: {e}")
                # If password field doesn't exist, might be already logged in or different flow
                pass
            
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
                # Check if we're still on login page
                if "login" in current_url:
                    return False
                # Try to proceed anyway if we're somewhere else
                return True
                
        except Exception as e:
            self.logger.error(f"Login failed: {e}")
            self.email_notifier.send_alert(
                "Dice Login Failed",
                f"Could not log in to Dice.com: {str(e)}\\n\\nPlease check credentials and try again."
            )
            return False'''

content = content.replace(old_login, new_login)

# Write back
with open('dice_job_bot.py', 'w') as f:
    f.write(content)

print("✓ Fixed two-step login in dice_job_bot.py")
