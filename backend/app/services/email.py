import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os

class EmailService:
    def __init__(self):
        self.smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
        self.smtp_user = os.getenv("SMTP_USER", "")
        self.smtp_password = os.getenv("SMTP_PASSWORD", "")
        self.mode = os.getenv("EMAIL_MODE", "console") # console or smtp

    def send_campaign(self, to_email: str, subject: str, body: str):
        if self.mode == "console":
            # PII Sanitized log
            print(f"📧 [MOCK EMAIL] Sending subject: {subject}")
            print(f"   Body: {body[:50]}...")
            return True
        
        try:
            msg = MIMEMultipart()
            msg['From'] = self.smtp_user
            msg['To'] = to_email
            msg['Subject'] = subject
            msg.attach(MIMEText(body, 'plain'))

            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.smtp_user, self.smtp_password)
            server.sendmail(self.smtp_user, to_email, msg.as_string())
            server.quit()
            print(f"✅ Email sent successfully")
            return True
        except Exception as e:
            print(f"❌ Failed to send email: {e}")
            return False

# Singleton
email_service = EmailService()
