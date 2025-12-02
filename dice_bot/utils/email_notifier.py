"""Email notification utility for Dice Job Bot"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import List, Dict
import logging


class EmailNotifier:
    """Handles email notifications for bot alerts and summaries"""
    
    def __init__(self, email_config: dict):
        """Initialize email notifier with configuration"""
        self.smtp_server = email_config["smtp_server"]
        self.smtp_port = email_config["smtp_port"]
        self.sender_email = email_config["sender_email"]
        self.sender_password = email_config["sender_password"]
        self.recipient_email = email_config["recipient_email"]
        self.logger = logging.getLogger(__name__)
    
    def send_email(self, subject: str, body: str, is_html: bool = False):
        """Send an email"""
        try:
            msg = MIMEMultipart("alternative")
            msg["From"] = self.sender_email
            msg["To"] = self.recipient_email
            msg["Subject"] = f"[Dice Bot] {subject}"
            
            if is_html:
                msg.attach(MIMEText(body, "html"))
            else:
                msg.attach(MIMEText(body, "plain"))
            
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.sender_email, self.sender_password)
                server.send_message(msg)
            
            self.logger.info(f"Email sent: {subject}")
            
        except Exception as e:
            self.logger.error(f"Failed to send email: {e}")
    
    def send_alert(self, subject: str, message: str):
        """Send an alert email for errors or issues"""
        body = f"""
Dice Job Bot Alert
==================

Time: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

{message}

Please review the bot logs for more details.

---
This is an automated message from your Dice Job Bot.
        """
        self.send_email(f"ALERT: {subject}", body)
    
    def send_summary(self, applications_submitted: int, jobs: List[Dict]):
        """Send a summary email of the bot session"""
        job_list = "\n".join([
            f"  {i+1}. {job['title']} at {job['company']} (Score: {job.get('match_score', 0):.2f})"
            for i, job in enumerate(jobs[:applications_submitted])
        ])
        
        body = f"""
Dice Job Bot Session Summary
============================

Time: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

Applications Submitted: {applications_submitted}

Jobs Applied To:
{job_list if job_list else "  None"}

Total Jobs Reviewed: {len(jobs)}

---
This is an automated message from your Dice Job Bot.
        """
        self.send_email("Session Summary", body)
