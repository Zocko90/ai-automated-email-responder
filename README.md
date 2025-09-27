📧 AI Automated Email Responder

An AI-powered email support bot that automatically:

Reads new emails from your inbox (IMAP).

Detects the category of the request (billing, login issue, bug, etc.).

Generates a polite reply using HuggingFace (free) or OpenAI (optional).

Sends the reply back via SMTP.

Logs the conversation into Google Sheets with a status (New, In Progress, Done).

Perfect for learning Automation, AI integrations, and workflow automation with Python.

✨ Features

✅ Works with Gmail (or any IMAP/SMTP email provider).

✅ Categorizes emails based on subject keywords.

✅ AI-powered reply generation (HuggingFace / OpenAI).

✅ Google Sheets integration for team tracking.

✅ Prevents duplicate logs in Sheets.

✅ Easy configuration via .env file.

📂 Project Structure
ai-automated-email-responder/
│
├── phase_final.py        # Main bot script
├── test_sheets.py        # Test Google Sheets integration
├── .env.example          # Example environment variables
├── .gitignore            # Ignore sensitive files (.env, credentials.json, etc.)
└── README.md             # Project documentation

⚙️ Setup & Installation
1️⃣ Clone the repo
git clone https://github.com/yourusername/ai-automated-email-responder.git
cd ai-automated-email-responder

2️⃣ Install dependencies
pip install -r requirements.txt


Typical dependencies:

python-dotenv
openai
huggingface_hub
gspread
oauth2client

3️⃣ Create .env file

Copy .env.example → .env and fill in your credentials:

EMAIL_ACCOUNT=your_email@example.com
EMAIL_PASSWORD=your_app_password_here
HUGGINGFACE_API_KEY=your_huggingface_api_key_here
GOOGLE_CREDENTIALS_FILE=credentials.json
SPREADSHEET_ID=your_google_spreadsheet_id_here
WORKSHEET_TITLE=Sheet1


⚠️ For Gmail, create an App Password (not your real login password).

4️⃣ Google Sheets Setup

Create a new Google Spreadsheet (e.g. Support inbox).

Copy the Spreadsheet ID from the URL:

https://docs.google.com/spreadsheets/d/SPREADSHEET_ID/edit#gid=0


Enable Google Sheets API and Google Drive API in Google Cloud Console.

Create a Service Account → download the JSON → save as credentials.json.

Share your Google Sheet with the service account email (from credentials.json) as Editor.

Add headers in row 1 of the sheet:

Timestamp | From | Subject | Category | Status

▶️ Usage
Run the bot
py phase_final.py


The bot will:

Check your inbox every 30s (default).

Reply to new emails.

Log them in Google Sheets with status New.

Test Google Sheets only
py test_sheets.py


This will insert a dummy row into your sheet to verify setup.

📝 Example Workflow

📧 User email:

Subject: Invoice request

Body: "Hello, I need a copy of my last invoice."

🤖 Bot reply:

Hello,

Thank you for contacting TechFlow Inc. We’ve received your request regarding billing. Our support team will get back to you shortly.

Best regards,
TechFlow Support Team


📊 Google Sheets log:

2025-09-25 12:34:56 | user@example.com | Invoice request | The user has a billing or payment related issue. | New

🚀 Roadmap / Ideas

Add priority detection (urgent vs normal).

Send Slack/Teams notifications when new emails arrive.

Auto-update Sheet status when reply is sent.

Multi-language support.

🛡 Security

.env contains secrets → never commit .env or credentials.json.

Use .env.example for documentation only.

Add sensitive files to .gitignore.

📜 License

MIT – feel free to use, modify, and share.