# Gmail Cleaner

A privacy-first, local-only Gmail inbox management tool. Connects via OAuth2, categorises emails using a local classifier, and enables bulk deletion — without sending any data to external servers.

**Stack:** Python · Gmail API · OAuth2 · Flask · Pandas · scikit-learn

---

## Overview

Gmail accumulates thousands of emails from newsletters, promotions, and automated senders. This tool scans your inbox locally, classifies emails by category, and lets you bulk-delete with a single click — all without any data leaving your machine.

## Features

- OAuth2 authentication — no passwords stored
- Local ML-based email categorisation (promotions, newsletters, notifications, etc.)
- Bulk delete by category or sender
- Visual inbox breakdown with category statistics
- Real-time streaming sync with modern UI
- Fully local — no cloud processing

## Getting Started

```bash
git clone https://github.com/kishore-code-create/gmail_cleaner.git
cd gmail_cleaner
pip install -r requirements.txt
python app.py
```

> **Note:** You will need Google OAuth2 credentials from the [Google API Console](https://console.cloud.google.com/). Place `credentials.json` in the root directory before running.

## Project Structure

```
gmail_cleaner/
├── app.py             # Flask application entry point
├── classifier.py      # Local email categorisation
├── mail_scanner.py    # Gmail API integration
├── database.py        # Local storage layer
├── static/            # Frontend assets
├── templates/         # HTML templates
└── requirements.txt
```

## Privacy

This application runs entirely on your local machine. No email content, metadata, or credentials are transmitted to any external server beyond Google's own API endpoints.

## Author

**Nanda Kishore** — [nandakishoredevarashetti@gmail.com](mailto:nandakishoredevarashetti@gmail.com)  
[GitHub](https://github.com/kishore-code-create) · [LinkedIn](https://linkedin.com/in/nanda-kishore-devarashetti)

---

MIT License
