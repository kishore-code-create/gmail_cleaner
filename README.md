# 📧 Gmail Organizer & Storage Cleanup Tool

A premium, privacy-first, local web application designed to help you scan, categorize, and bulk-delete clutter from your Gmail inbox securely. Featuring a modern, interactive Glassmorphism UI, real-time sync streaming, and dual categorization (smart local heuristics + Groq AI).

---

## 📽️ Video Tutorial & Demonstration

Below is a live, step-by-step recording of the tool in action, demonstrating:
1. Connecting securely using Gmail App Passwords.
2. Fast metadata retrieval and SQLite indexing.
3. Auto-generating a hierarchical folder tree structure.
4. Previewing categories, sender-level email counts, and size allocations.
5. Tracking dynamic storage metrics and preparing for bulk deletion safely.

<video src="tutorial.mp4" width="100%" controls></video>

---

## ✨ Features

- **🔒 Absolute Privacy**: Fully local architecture. Your Gmail app credentials, metadata index, and database storage never leave your machine.
- **⚡ Incremental Local Scanner**: Uses a multi-threaded Python IMAP client to fetch header metadata (Subject, Sender, Date, Size) in fast batches, caching everything locally in SQLite.
- **📂 Hierarchical Category Tree**: Automatically builds a nested, interactive file-explorer-like structure of your inbox:
  - Top level category folders (e.g., *Newsletters*, *Social*, *Updates*, *Shopping*, *Uncategorized*).
  - Subfolders grouping domains and individual senders.
  - Granular mail counts and physical storage size (MB) for every folder and sender.
- **🧠 Hybrid Smart Classification**:
  - **Local Heuristics**: Immediate classification using regex and pattern rules.
  - **Groq Llama-3 AI Engine**: Intelligent, high-fidelity classification using advanced LLMs to identify high-volume spam, receipts, notifications, and newsletter sources.
- **📊 Glassmorphism Dashboard**: Fully responsive web interface with a dark-mode theme, smooth micro-animations, real-time storage metrics, and live server logs streamed using Server-Sent Events (SSE).
- **🗑️ Granular Bulk Deletion**: Select entire categories, specific domains, or individual senders to permanently purge from Gmail servers and reclaim your storage instantly.

---

## 🛠️ Tech Stack

- **Backend**: Python (Flask, `imaplib`, SQLite)
- **Frontend**: Vanilla HTML5, CSS3 (Glassmorphism & premium dark design), JavaScript (ES6+, SSE client)
- **AI Engine**: Groq Cloud API (Optional fallback to local rule-based heuristics)

---

## 🚀 Setup & Installation

### Prerequisites
- Python 3.8+ installed.
- A **Gmail Account** with:
  1. **IMAP Enabled**: Go to Gmail Settings -> Forwarding and POP/IMAP -> Enable IMAP.
  2. **App Password**: Generate a 16-character App Password via [Google App Passwords](https://myaccount.google.com/apppasswords) (requires 2-Factor Authentication enabled).

### 1. Clone the Repository
```bash
git clone https://github.com/your-username/gmail-organizer.git
cd gmail-organizer
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the Application
```bash
python app.py
```

### 4. Access the Dashboard
Open your browser and navigate to:
```
http://127.0.0.1:5000
```

---

## 💡 How to Use

1. **Log In Securely**: Enter your Gmail address and the 16-character App Password. (Optionally provide a Groq API Key for advanced AI classification).
2. **Scan**: Click **Scan Inbox Metadata**. The scanner will crawl your inbox in read-only mode and build the local SQLite database.
3. **AI Organize**: Click **Run AI Classifier** to sort emails into appropriate folders.
4. **Browse & Select**: Expand folder trees to see which senders occupy the most storage. Select the senders or categories you wish to clear.
5. **Reclaim Storage**: Click **Permanently Delete** at the top right to safely purge selected items from Gmail's servers.

---

## 🛡️ Security & Privacy Notice
This project is built to protect your private credentials:
- **No Remote Database**: All data is saved inside `gmail_organizer.db` on your local computer.
- **Session Security**: Your app password is stored in secure, encrypted Flask session cookies and cleared when you close the session.
- **Safe Scanning**: The inbox scan uses IMAP read-only mode, guaranteeing that no emails are marked as read or modified during synchronization.
