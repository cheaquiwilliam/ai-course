# Read with proper encoding
with open('dice_job_bot.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Find the search_jobs method and fix the selector
new_lines = []
for i, line in enumerate(lines):
    # Fix the job card selector
    if '"[data-cy=\'search-result-card\']"' in line:
        new_lines.append(line.replace(
            '"[data-cy=\'search-result-card\']"',
            '"[data-testid=\'job-card\']"'
        ))
    elif '".card"' in line and i > 0 and 'Fallback' in lines[i-2]:
        new_lines.append(line.replace(
            '".card"',
            '"a[href*=\'/job-detail/\']"'
        ))
    else:
        new_lines.append(line)

# Write back with UTF-8 encoding
with open('dice_job_bot.py', 'w', encoding='utf-8') as f:
    f.writelines(new_lines)

print("✓ Step 1: Fixed job card selector")

# Now fix _extract_job_data method
with open('dice_job_bot.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Find and replace _extract_job_data
start_marker = '    def _extract_job_data(self, card) -> Optional[Dict]:'
end_marker = '    def filter_and_rank_jobs(self, jobs: List[Dict]) -> List[Dict]:'

start_idx = content.find(start_marker)
end_idx = content.find(end_marker)

if start_idx != -1 and end_idx != -1:
    new_method = '''    def _extract_job_data(self, card) -> Optional[Dict]:
        """Extract job information from a job card element"""
        try:
            job_data = {}
            
            # Find job title link
            title_element = card.find_element(By.CSS_SELECTOR, "a[href*='/job-detail/']")
            job_data["url"] = title_element.get_attribute("href")
            job_data["job_id"] = job_data["url"].split("/")[-1].split("?")[0]
            
            # Get card text
            card_text = card.text
            lines = [line.strip() for line in card_text.split('\\n') if line.strip()]
            
            # Extract title (usually first meaningful line)
            job_data["title"] = "Unknown Title"
            for line in lines:
                if line and line not in ["Easy Apply", "Apply Now", "Today", "Yesterday"]:
                    job_data["title"] = line
                    break
            
            # Extract company (usually second line)
            job_data["company"] = "Unknown"
            if len(lines) > 1:
                for line in lines[1:]:
                    if line not in ["Easy Apply", "Apply Now", "Today", "Yesterday", "Hybrid", "Remote"]:
                        job_data["company"] = line
                        break
            
            # Extract location
            job_data["location"] = "Remote"
            if "Hybrid" in card_text:
                job_data["location"] = "Hybrid"
            
            # Description is full card text
            job_data["description"] = card_text
            
            return job_data if job_data.get("url") else None
            
        except Exception as e:
            self.logger.debug(f"Could not extract job data: {e}")
            return None

'''
    
    content = content[:start_idx] + new_method + content[end_idx:]
    
    with open('dice_job_bot.py', 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("✓ Step 2: Fixed _extract_job_data method")
else:
    print("✗ Could not find method boundaries")

