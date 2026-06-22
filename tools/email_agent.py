import os
import smtplib
import pandas as pd
from dotenv import load_dotenv
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from settings import settings

load_dotenv()
SMTP2GO_USERNAME = os.getenv("SMTP2GO_USERNAME")
SMTP2GO_PASSWORD = os.getenv("SMTP2GO_PASSWORD")

# SMTP2GO configuration
SMTP_SERVER = "mail.smtp2go.com"
SMTP_PORT = 2525
SMTP_USERNAME = SMTP2GO_USERNAME
SMTP_PASSWORD = SMTP2GO_PASSWORD

EMAIL_SENDER = settings.email.sender
EMAIL_RECIPIENTS = settings.email.recipients

def send_email(articles_df):
    """Sends the summarized articles via SMTP2GO with a CSV attachment."""
    # Create a copy of the DataFrame and shorten URLs for display
    display_df = articles_df.copy()
    display_df["Site Link"] = display_df["Site Link"].apply(
        lambda x: f'<a href="{x}">Link</a>' if len(x) > 30 else f'<a href="{x}">{x}</a>'
    )
    
    subject = "Workflow Result - Recent Articles Summary"
    
    # Convert DataFrame to HTML
    html_table = display_df.to_html(index=False, border=1, justify="center", escape=False)
    
    # Modify table with inline CSS for fixed layout and column widths
    html_table = html_table.replace(
        "<table border=\"1\" class=\"dataframe\">",
        """
        <table border="1" class="dataframe" style="border-collapse: collapse; width: 100%; font-family: Arial, sans-serif; table-layout: fixed;">
            <colgroup>
                <col style="width: 10%;">  <!-- Article Date -->
                <col style="width: 10%;">  <!-- Keyword -->
                <col style="width: 30%;">  <!-- Original Title -->
                <col style="width: 40%;">  <!-- Summarized Content -->
                <col style="width: 10%;">  <!-- Site Link -->
            </colgroup>
        """
    )
    
    # Email body with additional CSS for Site Link column
    body = f"""
    <html>
    <head>
        <style>
            table {{ border-collapse: collapse; width: 100%; }}
            th, td {{ border: 1px solid black; padding: 8px; text-align: left; }}
            th {{ background-color: #f2f2f2; }}
            td:nth-child(5) {{ max-width: 100px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
        </style>
    </head>
    <body>
        <p>Hello,</p>
        <p>Here is the summarized report:</p>
        {html_table}
        <p>Best regards,<br>Article AI Assistant</p>
    </body>
    </html>
    """

    # Create email message
    msg = MIMEMultipart()
    msg["From"] = EMAIL_SENDER
    msg["To"] = ", ".join(EMAIL_RECIPIENTS)
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "html"))

    # Save CSV attachment
    csv_dir = "result_csv"
    os.makedirs(csv_dir, exist_ok=True)
    csv_filename = f"newsflow_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    csv_path = os.path.join(csv_dir, csv_filename)
    articles_df.to_csv(csv_path, index=False)

    # Attach CSV
    with open(csv_path, "rb") as attachment:
        part = MIMEBase("application", "octet-stream")
        part.set_payload(attachment.read())
        encoders.encode_base64(part)
        part.add_header("Content-Disposition", f"attachment; filename={csv_filename}")
        msg.attach(part)

    try:
        # Send email using SMTP2GO
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USERNAME, SMTP_PASSWORD)
            server.sendmail(EMAIL_SENDER, EMAIL_RECIPIENTS, msg.as_string())
        print("Email sent successfully via SMTP2GO!")
    except Exception as e:
        print(f"Failed to send email via SMTP2GO: {e}")
        # Additional debugging information
        print(f"SMTP Server: {SMTP_SERVER}")
        print(f"SMTP Port: {SMTP_PORT}")
        print(f"Username configured: {'Yes' if SMTP_USERNAME else 'No'}")
        print(f"Password configured: {'Yes' if SMTP_PASSWORD else 'No'}")