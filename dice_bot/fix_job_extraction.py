# Read the current bot code
with open('dice_job_bot.py', 'r') as f:
    content = f.read()

# Find and replace the search_jobs method
old_search = '''            # Dice uses data-cy attributes for job cards
            job_elements = self.driver.find_elements(By.CSS_SELECTOR, "[data-cy='search-result-card']")
            
            if not job_elements:
                # Fallback: try different selectors
                job_elements = self.driver.find_elements(By.CSS_SELECTOR, ".card")'''

new_search = '''            # Dice uses data-testid='job-card' for job cards
            job_elements = self.driver.find_elements(By.CSS_SELECTOR, "[data-testid='job-card']")
            
            if not job_elements:
                # Fallback: try finding job detail links
                job_elements = self.driver.find_elements(By.CSS_SELECTOR, "a[href*='/job-detail/']")'''

content = content.replace(old_search, new_search)

# Fix the _extract_job_data method
old_extract = '''    def _extract_job_data(self, card) -> Optional[Dict]:
        """Extract job information from a job card element"""
        try:
            job_data = {}
            
            # Job title and URL
            try:
                title_element = card.find_element(By.CSS_SELECTOR, "[data-cy='card-title-link']")
                job_data["title"] = title_element.text
                job_data["url"] = title_element.get_attribute("href")
            except:
                # Fallback
                title_element = card.find_element(By.CSS_SELECTOR, "a[id^='position-']")
                job_data["title"] = title_element.text
                job_data["url"] = title_element.get_attribute("href")
            
            # Job ID from URL
            job_data["job_id"] = job_data["url"].split("/")[-1].split("?")[0]
            
            # Company name
            try:
                company_element = card.find_element(By.CSS_SELECTOR, "[data-cy='search-result-company-name']")
                job_data["company"] = company_element.text
            except:
                job_data["company"] = "Unknown"
            
            # Location
            try:
                location_element = card.find_element(By.CSS_SELECTOR, "[data-cy='search-result-location']")
                job_data["location"] = location_element.text
            except:
                job_data["location"] = "Remote"
            
            # Job description snippet
            try:
                description_element = card.find_element(By.CSS_SELECTOR, "[data-cy='card-summary']")
                job_data["description"] = description_element.text
            except:
                job_data["description"] = ""
            
            return job_data
            
        except Exception as e:
            self.logger.debug(f"Could not extract all job data: {e}")
            return None'''

new_extract = '''    def _extract_job_data(self, card) -> Optional[Dict]:
        """Extract job information from a job card element"""
        try:
            job_data = {}
            
            # Job title and URL - find the main job title link
            try:
                # Find link with /job-detail/ in href
                title_element = card.find_element(By.CSS_SELECTOR, "a[href*='/job-detail/']")
                job_data["title"] = title_element.text.strip()
                job_data["url"] = title_element.get_attribute("href")
                
                # If title is empty or just "Apply Now" or "Easy Apply", try to get h2 text
                if not job_data["title"] or job_data["title"] in ["Apply Now", "Easy Apply", ""]:
                    # Try to find the actual job title
                    try:
                        # Look for h2 or h3 tags within the card
                        headers = card.find_elements(By.CSS_SELECTOR, "h2, h3")
                        for header in headers:
                            text = header.text.strip()
                            if text and text not in ["Apply Now", "Easy Apply"]:
                                job_data["title"] = text
                                break
                    except:
                        pass
                
            except Exception as e:
                self.logger.debug(f"Could not find job title/URL: {e}")
                return None
            
            # Job ID from URL
            job_data["job_id"] = job_data["url"].split("/")[-1].split("?")[0]
            
            # Company name - look for company text
            try:
                # Try to find company name in the card text
                card_text = card.text
                lines = [line.strip() for line in card_text.split('\\n') if line.strip()]
                
                # Usually company is near the top, after title
                # Look for capitalized words that aren't the title
                for line in lines:
                    if line and line != job_data["title"] and len(line) > 2:
                        # Skip common words like "Easy Apply", "Apply Now", etc.
                        if line not in ["Easy Apply", "Apply Now", "Today", "Yesterday", "Hybrid", "Remote", "•"]:
                            job_data["company"] = line
                            break
                
                if "company" not in job_data:
                    job_data["company"] = "Unknown"
                    
            except:
                job_data["company"] = "Unknown"
            
            # Location - try to find location info
            try:
                card_text = card.text
                # Look for location keywords
                if "Remote" in card_text:
                    job_data["location"] = "Remote"
                elif "Hybrid" in card_text:
                    # Find the city after "Hybrid in"
                    lines = card_text.split('\\n')
                    for line in lines:
                        if "Hybrid in" in line:
                            job_data["location"] = line
                            break
                    if "location" not in job_data:
                        job_data["location"] = "Hybrid"
                else:
                    job_data["location"] = "Location not specified"
            except:
                job_data["location"] = "Remote"
            
            # Job description - use the full card text as description
            try:
                job_data["description"] = card.text
            except:
                job_data["description"] = ""
            
            # Only return if we got at least title and URL
            if job_data.get("title") and job_data.get("url"):
                return job_data
            else:
                return None
            
        except Exception as e:
            self.logger.debug(f"Could not extract job data: {e}")
            return None'''

content = content.replace(old_extract, new_extract)

# Write back
with open('dice_job_bot.py', 'w') as f:
    f.write(content)

print("✓ Fixed job extraction methods in dice_job_bot.py")
print("  - Updated search selector to [data-testid='job-card']")
print("  - Rewrote _extract_job_data for new HTML structure")
