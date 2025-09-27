import os
import sys
import imaplib
import email
from email.header import decode_header
import smtplib
from email.mime.text import MIMEText
import time
import logging
import openai
from dotenv import load_dotenv
from huggingface_hub import InferenceClient
from datetime import datetime
import gspread
from oauth2client.service_account import ServiceAccountCredentials

# Load .env
load_dotenv()

# ---------------- CONFIG ----------------
EMAIL = os.getenv("EMAIL_ACCOUNT")
PASSWORD = os.getenv("EMAIL_PASSWORD")
IMAP_SERVER = os.getenv("IMAP_SERVER", "imap.gmail.com")
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL", "30"))

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
HUGGINGFACE_API_KEY = os.getenv("HUGGINGFACE_API_KEY")
HF_MODEL = os.getenv("HF_MODEL", "google/flan-t5-base")

GOOGLE_CREDENTIALS_FILE = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json")
SPREADSHEET_ID = os.getenv("SPREADSHEET_ID")
WORKSHEET_TITLE = os.getenv("WORKSHEET_TITLE", "Sheet1")
# ----------------------------------------

# Init API clients if available
if OPENAI_API_KEY:
    openai.api_key = OPENAI_API_KEY

hf_client = None
if HUGGINGFACE_API_KEY:
    hf_client = InferenceClient(token=HUGGINGFACE_API_KEY)

# ---------------- LOGGING ----------------
logger = logging.getLogger()
logger.setLevel(logging.DEBUG)

ch = logging.StreamHandler(sys.stdout)
ch.setLevel(logging.DEBUG)
ch.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))

fh = logging.FileHandler("bot.log", encoding="utf-8")
fh.setLevel(logging.DEBUG)
fh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))

logger.handlers.clear()
logger.addHandler(ch)
logger.addHandler(fh)
# ----------------------------------------

# Validate required env vars
missing = []
if not EMAIL:
    missing.append("EMAIL_ACCOUNT")
if not PASSWORD:
    missing.append("EMAIL_PASSWORD")

if missing:
    raise RuntimeError(
        "Missing required environment variables: " + ", ".join(missing) +
        ".\nSet them in your shell or in a local .env file (DO NOT commit .env)."
    )

# Category mapping
CATEGORIES = {
    "account": "The user has an account or login related problem.",
    "login": "The user has an account or login related problem.",
    "password": "The user has an account or login related problem.",
    "authentication": "The user has an account or login related problem.",
    "invoice": "The user has a billing or payment related issue.",
    "payment": "The user has a billing or payment related issue.",
    "refund": "The user has a billing or payment related issue.",
    "billing": "The user has a billing or payment related issue.",
    "feature": "The user is asking about product features or requests.",
    "dashboard": "The user is asking about product features or requests.",
    "integration": "The user is asking about integrations with other tools.",
    "api": "The user is asking about API documentation or usage.",
    "bug": "The user is reporting a bug or technical error.",
    "outage": "The user is reporting a service outage.",
    "error": "The user is reporting a technical error.",
    "support": "The user needs general support help.",
    "hello": "The user is making a general inquiry.",
    "pricing": "The user is asking about pricing or plans.",
    "demo": "The user is requesting a demo.",
    "partnership": "The user is asking about partnerships or collaborations.",
    "job": "The user is asking about job opportunities."
}

# ---------------- GOOGLE SHEETS ----------------
def init_sheets():
    try:
        if not SPREADSHEET_ID:
            raise RuntimeError("SPREADSHEET_ID is not set in .env")

        scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
        creds = ServiceAccountCredentials.from_json_keyfile_name(GOOGLE_CREDENTIALS_FILE, scope)
        client = gspread.authorize(creds)

        sh = client.open_by_key(SPREADSHEET_ID)
        try:
            sheet = sh.worksheet(WORKSHEET_TITLE)
        except gspread.WorksheetNotFound:
            sheet = sh.sheet1  # fallback

        logging.info("✅ Connected to Google Sheets")
        return sheet
    except Exception:
        logging.exception("❌ Google Sheets connection failed")
        return None

def log_to_sheet(sheet, from_email, subject, category, message_id):
    try:
        records = sheet.get_all_records()
        for i, row in enumerate(records, start=2):  # prva linija su zaglavlja
            if row.get("Message-ID") == message_id:
                logging.info(f"Already logged in Google Sheets (Message-ID match): {message_id}")
                return i

        sheet.append_row([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            from_email,
            subject,
            category,
            "New",
            message_id
        ])

        new_row = len(records) + 2
        logging.info(f"📝 Logged NEW to Google Sheets: {from_email}, {subject}, {category}, {message_id}")
        return new_row
    except Exception:
        logging.exception("❌ Failed to log to Google Sheets")
        return None

def update_status(sheet, row, status):
    try:
        if row:
            sheet.update_cell(row, 5, status)  # kolona 5 = Status
            logging.info(f"✅ Updated status in Google Sheets row {row} → {status}")
    except Exception:
        logging.exception(f"❌ Failed to update status in row {row}")
# ------------------------------------------------

def connect_imap():
    mail = imaplib.IMAP4_SSL(IMAP_SERVER)
    mail.login(EMAIL, PASSWORD)
    return mail

def get_unseen_emails(mail):
    fetch_mode = os.getenv("FETCH_MODE", "UNSEEN").upper()
    if fetch_mode not in ["ALL", "UNSEEN"]:
        fetch_mode = "UNSEEN"

    status, messages = mail.search(None, fetch_mode)
    if status != "OK":
        logging.warning("⚠️ IMAP search returned no results")
        return []
    
    ids = messages[0].split()
    logging.info(f"📬 Found {len(ids)} messages with mode={fetch_mode}")
    return ids

def get_subject(msg):
    subj = msg.get("Subject", "")
    if not subj:
        return ""
    subject, encoding = decode_header(subj)[0]
    if isinstance(subject, bytes):
        subject = subject.decode(encoding if encoding else "utf-8", errors="ignore")
    return subject.strip()

def detect_category(subject):
    subject_lower = subject.lower()
    for keyword, category in CATEGORIES.items():
        if keyword in subject_lower:
            return category
    return "Other / Uncategorized"

def generate_ai_response(prompt, category):
    logging.debug(f"🤖 Generating AI response...")
    logging.debug(f"Prompt:\n{prompt}\n---\nCategory: {category}")

    if OPENAI_API_KEY:
        try:
            completion = openai.ChatCompletion.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a support agent at TechFlow Inc."},
                    {"role": "system", "content": f"Context: {category}"},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=250
            )
            response = completion.choices[0].message["content"].strip() + "\n\nBest regards,\nTechFlow Support Team"
            logging.debug(f"AI Response (OpenAI):\n{response}")
            return response
        except Exception as e:
            logging.error(f"OpenAI API failed: {e}")

    if hf_client:
        try:
            prompt_hf = (
                f"You are a support agent at TechFlow Inc.\n"
                f"Context: {category}\n"
                f"Customer message:\n{prompt}\n\n"
                f"Draft a polite, professional reply email."
            )
            text = hf_client.text_generation(
                prompt_hf,
                model=HF_MODEL,
                max_new_tokens=220,
                temperature=0.3,
                do_sample=True,
                repetition_penalty=1.05,
                return_full_text=False
            )
            response = text.strip() + "\n\nBest regards,\nTechFlow Support Team"
            logging.debug(f"AI Response (HF):\n{response}")
            return response
        except Exception:
            logging.exception("HuggingFace client failed with exception")

    response = (
        f"Hello,\n\nThank you for contacting TechFlow Inc. "
        f"Our support team has received your request regarding: {category}. "
        f"We will get back to you shortly.\n\nBest regards,\nTechFlow Support Team"
    )
    logging.debug(f"Fallback Response:\n{response}")
    return response

def send_reply(to_email, subject, body):
    msg = MIMEText(body)
    msg["From"] = EMAIL
    msg["To"] = to_email
    msg["Subject"] = f"Re: {subject}"

    with smtplib.SMTP_SSL(SMTP_SERVER, 465) as server:
        server.login(EMAIL, PASSWORD)
        server.sendmail(EMAIL, to_email, msg.as_string())
        logging.info(f"✅ Reply sent to {to_email} with subject: Re: {subject}")
        logging.debug(f"Reply body:\n{body}")
    return True

def extract_body(msg):
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            disp = str(part.get("Content-Disposition"))
            if ctype == "text/plain" and "attachment" not in disp:
                payload = part.get_payload(decode=True)
                if payload:
                    body = payload.decode(errors="ignore")
                    break
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            body = payload.decode(errors="ignore")
    logging.debug(f"📩 Extracted email body:\n{body}")
    return body

if __name__ == "__main__":
    sheet = init_sheets()
    while True:
        try:
            mail = connect_imap()
            mail.select("inbox")

            logging.info("IMAP connected, checking inbox...")

            unseen_emails = get_unseen_emails(mail)

            for eid in unseen_emails:
                _, data = mail.fetch(eid, "(BODY.PEEK[])")
                raw_email = data[0][1]
                msg = email.message_from_bytes(raw_email)

                subject = get_subject(msg)
                from_email = email.utils.parseaddr(msg.get("From", ""))[1]

                # Get Message-ID safely
                message_id = msg.get("Message-ID")
                if not message_id:
                    message_id = f"<no-id-{eid.decode()}>"
                message_id = message_id.strip()
                logging.info(f"New email from {from_email} with subject: {subject}")
                logging.debug(f"📌 Message-ID: {message_id}")

                category = detect_category(subject)
                logging.info(f"Category detected: {category}")

                body = extract_body(msg)
                reply_text = generate_ai_response(body, category)

                reply_ok = False
                sheet_ok = False
                row_logged = None

                try:
                    send_reply(from_email, subject, reply_text)
                    reply_ok = True
                except Exception:
                    logging.exception(f"❌ Failed to send reply to {from_email}")

                if sheet:
                    row_logged = log_to_sheet(sheet, from_email, subject, category, message_id)
                    if row_logged:
                        sheet_ok = True

                if reply_ok and (not sheet or sheet_ok):
                    if sheet and row_logged:
                        update_status(sheet, row_logged, "Processed")
                    mail.store(eid, '+FLAGS', '\\Seen')
                    logging.debug(f"Marked email {eid.decode()} as Seen")
                else:
                    logging.warning(f"⚠️ Email {eid.decode()} left UNSEEN (reply_ok={reply_ok}, sheet_ok={sheet_ok})")

            time.sleep(CHECK_INTERVAL)

        except Exception as e:
            logging.error(f"IMAP connection failed: {e}")
            time.sleep(10)






































