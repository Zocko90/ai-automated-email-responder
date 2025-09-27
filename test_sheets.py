import os
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from dotenv import load_dotenv
from datetime import datetime

# Load environment variables
load_dotenv()

SPREADSHEET_ID = os.getenv("SPREADSHEET_ID")
WORKSHEET_TITLE = os.getenv("WORKSHEET_TITLE", "Sheet1")
GOOGLE_CREDENTIALS_FILE = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json")

if not SPREADSHEET_ID:
    raise RuntimeError("⚠️ SPREADSHEET_ID is not set in .env")

# Setup Google Sheets connection
scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
creds = ServiceAccountCredentials.from_json_keyfile_name(GOOGLE_CREDENTIALS_FILE, scope)
client = gspread.authorize(creds)

# Open by ID and worksheet
sh = client.open_by_key(SPREADSHEET_ID)
try:
    sheet = sh.worksheet(WORKSHEET_TITLE)
except gspread.WorksheetNotFound:
    sheet = sh.sheet1  # fallback to first sheet

# Append a test row
sheet.append_row([
    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    "test@example.com",
    "Test Subject",
    "Other / Uncategorized",
    "New"
])

print("✅ Test row added to Google Sheets!")
