import smtplib
import ssl
from email.message import EmailMessage
import argparse
import os
import pandas as pd
from dotenv import load_dotenv

CSV_FILE = "contacts.csv"

def load_contacts():
    """Load contacts as a pandas DataFrame, create if missing."""
    if not os.path.exists(CSV_FILE):
        print(f"⚠️ {CSV_FILE} not found. Creating a new one...")
        df = pd.DataFrame(columns=["name", "email", "sent"])
        df.to_csv(CSV_FILE, index=False)
        return df

    df = pd.read_csv(CSV_FILE)
    # Ensure columns exist
    for col in ["name", "email", "sent"]:
        if col not in df.columns:
            df[col] = ""
    return df

def save_contacts(df):
    """Save the DataFrame back to CSV."""
    df.to_csv(CSV_FILE, index=False)

def send_email(sender_email, app_password, recipient_email, recipient_name, company_name, pdf_path=None):
    bcc_list = ["yummychickenktp@gmail.com"]

    subject = f"Interest in Software Engineer Intern Opportunities at {company_name}"
    body = f"""Good morning {recipient_name},

How are you doing? My name is Gokulraj Kumarassamy, and I'm a junior majoring in Computer Science at Rutgers University New Brunswick. I'm reaching out to express my interest in Software Engineer Intern opportunities at {company_name} for this upcoming summer.

I've gained hands-on experience through roles at Motorola Solutions where I created multiple ML/AI automated tools for developers. I've also developed projects such as Stock Swipe, where I utilized data aggregation pipelines and an XGBoost model to develop a recommendation algorithm. 

I've applied to Software Engineer Intern position and would appreciate the opportunity to connect on a call and talk about more about {company_name} and Software Engineering. I've attached my resume for reference.

Best regards,
Gokulraj Kumarassamy
"""

    msg = EmailMessage()
    msg["From"] = sender_email
    msg["To"] = recipient_email
    msg["Subject"] = subject
    msg.set_content(body)

    if pdf_path:
        if os.path.exists(pdf_path):
            with open(pdf_path, "rb") as f:
                msg.add_attachment(
                    f.read(),
                    maintype="application",
                    subtype="pdf",
                    filename=os.path.basename(pdf_path)
                )
            print(f"📎 Attached PDF: {pdf_path}")
        else:
            print(f"⚠️ PDF not found at: {pdf_path}. Sending without attachment.")
    else:
        print("ℹ️ No PDF path provided — sending without attachment.")

    all_recipients = [recipient_email] + bcc_list

    context = ssl.create_default_context()
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as smtp:
        smtp.login(sender_email, app_password)
        smtp.send_message(msg, from_addr=sender_email, to_addrs=all_recipients)

    print(f"✅ Email sent to {recipient_name} <{recipient_email}>")

if __name__ == "__main__":
    load_dotenv()

    parser = argparse.ArgumentParser(
        description="Send automated email to a recipient, skip if already sent."
    )
    parser.add_argument("--company", required=True, help="Company name to include in the message")
    parser.add_argument("--recipient", required=True, help="Recipient email address")
    parser.add_argument("--name", default="", help="Recipient name (optional)")

    args = parser.parse_args()

    sender = os.getenv("SENDER_EMAIL")
    app_password = os.getenv("EMAIL_APP_PASSWORD")
    resume_path = os.getenv("RESUME_PATH")

    if not sender or not app_password:
        raise ValueError("Missing SENDER_EMAIL or EMAIL_APP_PASSWORD in .env file!")

    df = load_contacts()

    recipient_email = args.recipient.strip()
    recipient_name = args.name.strip() or recipient_email

    # Check if the recipient is already in the DataFrame
    existing = df[df["email"].str.lower() == recipient_email.lower()]

    if not existing.empty:
        # Already exists, check if sent
        if str(existing.iloc[0]["sent"]).strip().lower() == "yes":
            print(f"⏩ {recipient_email} has already been emailed, skipping.")
            exit()
        else:
            print(f"ℹ️ {recipient_email} exists in CSV but not sent yet. Sending now...")
            idx = existing.index[0]
    else:
        # Add new recipient to DataFrame
        print(f"ℹ️ {recipient_email} not in CSV, adding and sending email...")
        new_row = {"name": recipient_name, "email": recipient_email, "sent": ""}
        df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
        idx = df.index[-1]

    try:
        send_email(sender, app_password, recipient_email, recipient_name, args.company, pdf_path=resume_path)
        df.at[idx, "sent"] = "yes"
        save_contacts(df)
        print(f"💾 Updated contacts.csv to mark {recipient_email} as sent.")
    except Exception as e:
        print(f"❌ Failed to send to {recipient_email}: {e}")

    print("Number of contacts in CSV:", len(df))

