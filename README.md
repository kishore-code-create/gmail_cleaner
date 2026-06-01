# 📧 Gmail Cleaner

> Privacy-first Gmail inbox organiser and bulk cleanup tool built with Python and Gmail API

![Python](https://img.shields.io/badge/Python-3.10-blue?logo=python) ![Gmail API](https://img.shields.io/badge/Gmail-API-red?logo=gmail) ![OAuth2](https://img.shields.io/badge/Auth-OAuth2-orange) ![Local](https://img.shields.io/badge/Runs-Locally-green)

## 📬 Overview

A secure, privacy-first local web application to scan, categorise, and bulk-delete clutter from your Gmail inbox. Built using the Gmail API and OAuth2, with a modern Glassmorphism UI. All processing happens on your machine — no data ever leaves your device.

## ✨ Features

- 🔐 **OAuth2 Authentication** — Secure Google login, no password stored
- 🧠 **Smart Categorisation** — Automatically classifies emails (promotions, newsletters, etc.)
- 🗑️ **Bulk Delete** — Remove thousands of emails in one click
- 📊 **Inbox Analysis** — Visual breakdown of your email categories
- 💻 **100% Local** — Runs on your machine, complete privacy
- 🎨 **Modern UI** — Glassmorphism design with real-time streaming

## 🛠️ Tech Stack

| Component | Technology |
|-----------|-----------|
| Language | Python |
| Email API | Gmail API (Google) |
| Authentication | OAuth2 |
| Data Processing | Pandas |
| Web Interface | Flask + HTML/CSS |
| Local ML | scikit-learn classifier |

## 🚀 Quick Start

```bash
# Clone the repo
git clone https://github.com/kishore-code-create/gmail_cleaner.git
cd gmail_cleaner

# Install dependencies
pip install -r requirements.txt

# Run the app
python app.py
```

> ⚠️ You will need to set up Google OAuth2 credentials. See [Google API Console](https://console.cloud.google.com/).

## 📁 Project Structure

```
gmail_cleaner/
├── app.py           # Flask web application
├── classifier.py    # Email categorisation logic
├── mail_scanner.py  # Gmail API integration
├── database.py      # Local data storage
├── static/          # CSS and JS assets
├── templates/       # HTML templates
└── requirements.txt
```

## 🔒 Privacy

This app runs entirely on your local machine. No emails or personal data are sent to any external server.

## 👨‍💻 Author

**Nanda Kishore** — AI/ML Engineer  
📧 nandakishoredevarashetti@gmail.com  
🔗 [GitHub](https://github.com/kishore-code-create) | [LinkedIn](https://linkedin.com/in/nanda-kishore-devarashetti)

## 📄 License

MIT License

