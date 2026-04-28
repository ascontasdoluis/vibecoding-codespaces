import os
import smtplib
from email.message import EmailMessage

from dotenv import load_dotenv

# Load environment variables from a .env file in the workspace root.
load_dotenv()

EMAIL = os.getenv("EMAIL")
GOOGLE_APP_PASSWORD = os.getenv("GOOGLE_APP_PASSWORD")

if not EMAIL or not GOOGLE_APP_PASSWORD:
    raise SystemExit(
        "Missing EMAIL or GOOGLE_APP_PASSWORD in .env.\n"
        "Create a .env file with:\n"
        "EMAIL=your_email@gmail.com\n"
        "GOOGLE_APP_PASSWORD=your_app_password"
    )

message = EmailMessage()
message["Subject"] = "Test"
message["From"] = EMAIL
message["To"] = EMAIL
message.set_content("This is a test email sent with Google SMTP using an app password.")

print("Connecting to smtp.gmail.com...")
with smtplib.SMTP("smtp.gmail.com", 587) as smtp:
    smtp.ehlo()
    smtp.starttls()
    smtp.ehlo()
    smtp.login(EMAIL, GOOGLE_APP_PASSWORD)
    smtp.send_message(message)

print("Email sent successfully to", EMAIL)
