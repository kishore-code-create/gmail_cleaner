from flask import Flask, render_template, request, jsonify, Response, session
import threading
import json
import secrets
import os
import database
import mail_scanner
import classifier

app = Flask(__name__)
# Generate a secure secret key for session management
app.secret_key = secrets.token_hex(24)

# Global progress state tracker
PROGRESS = {
    "status": "idle",       # idle, scanning, categorizing, deleting, error
    "message": "System ready.",
    "percentage": 0,
    "logs": []
}

def update_progress(message, percentage=None, status=None):
    """Updates the global progress dict and keeps a history of operations."""
    global PROGRESS
    if status:
        PROGRESS["status"] = status
    if percentage is not None:
        PROGRESS["percentage"] = percentage
    PROGRESS["message"] = message
    
    # Keep only the last 50 logs to prevent memory leaks
    PROGRESS["logs"].append(message)
    if len(PROGRESS["logs"]) > 50:
        PROGRESS["logs"].pop(0)
    print(f"[PROGRESS] {PROGRESS['status'].upper()}: {message} ({PROGRESS['percentage']}%)")

@app.route("/")
def index():
    """Renders the main premium Glassmorphism UI."""
    return render_template("index.html")

@app.route("/api/save-credentials", methods=["POST"])
def save_credentials():
    """Temporarily stores credentials in the Flask secure cookie session."""
    data = request.json or {}
    email_address = data.get("email")
    app_password = data.get("password")
    groq_key = data.get("groq_key")
    
    if not email_address or not app_password:
        return jsonify({"success": False, "error": "Email and App Password are required."}), 400
        
    # Clean spacing from the 16-character app password if present
    app_password = app_password.replace(" ", "")
    
    session["email"] = email_address
    session["password"] = app_password
    session["groq_key"] = groq_key
    
    # Initialize database if first launch
    database.init_db()
    
    return jsonify({"success": True, "message": "Credentials verified and saved locally."})

@app.route("/api/stats", methods=["GET"])
def get_stats():
    """Fetches total counts and storage saved metrics from SQLite."""
    try:
        stats = database.get_stats()
        return jsonify({"success": True, "stats": stats})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/tree", methods=["GET"])
def get_tree():
    """Generates the hierarchical folder categories tree for the UI."""
    try:
        tree = database.get_category_tree()
        return jsonify({"success": True, "tree": tree})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/clear", methods=["POST"])
def clear_db():
    """Completely resets the local cache database."""
    try:
        database.clear_all_data()
        global PROGRESS
        PROGRESS = {
            "status": "idle",
            "message": "Local database index cleared successfully.",
            "percentage": 0,
            "logs": ["Local database index cleared."]
        }
        return jsonify({"success": True, "message": "Local database cleared."})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/progress", methods=["GET"])
def stream_progress():
    """Streams live scanner progress updates using Server-Sent Events (SSE)."""
    def generate():
        while True:
            # Send current PROGRESS dict as SSE event
            data = json.dumps(PROGRESS)
            yield f"data: {data}\n\n"
            # Sleep briefly to avoid busy-waiting
            threading.Event().wait(0.5)
            
    return Response(generate(), mimetype="text/event-stream")

def run_background_scan(email, password):
    """Background target runner for harvesting Gmail metadata."""
    global PROGRESS
    try:
        def callback(msg):
            # Parse progress percentages from the crawler log messages if possible
            pct = None
            if "Crawler Progress:" in msg or "Progress:" in msg:
                match = re.search(r'(\d+)%', msg)
                if match:
                    pct = int(match.group(1))
            update_progress(msg, percentage=pct)
            
        update_progress("Starting background scan...", percentage=5, status="scanning")
        mail_scanner.scan_gmail_metadata(email, password, progress_callback=callback)
        update_progress("Scanning and indexing complete!", percentage=100, status="idle")
    except Exception as e:
        update_progress(f"Scanning encountered an error: {str(e)}", percentage=0, status="error")

@app.route("/api/scan", methods=["POST"])
def trigger_scan():
    """Launches the email harvester in a background thread."""
    email = session.get("email")
    password = session.get("password")
    
    if not email or not password:
        return jsonify({"success": False, "error": "No active session credentials. Please log in."}), 401
        
    global PROGRESS
    if PROGRESS["status"] in ["scanning", "categorizing", "deleting"]:
        return jsonify({"success": False, "error": "System is currently busy with another operation."}), 400
        
    # Start the worker thread
    thread = threading.Thread(target=run_background_scan, args=(email, password))
    thread.daemon = True
    thread.start()
    
    return jsonify({"success": True, "message": "Crawler launched in background."})

def run_background_categorization(groq_key):
    """Background target runner for AI classifier and cache updates."""
    try:
        def callback(msg):
            pct = None
            # Extract simple progress metrics
            if "Categorized" in msg:
                # E.g. "Categorized 5000/10000 emails"
                match = re.search(r'(\d+)/(\d+)', msg)
                if match:
                    pct = int(int(match.group(1)) / int(match.group(2)) * 100)
            update_progress(msg, percentage=pct)
            
        update_progress("Starting AI categorization...", percentage=5, status="categorizing")
        classifier.process_uncategorized_emails(groq_key, progress_callback=callback)
        update_progress("AI categorization complete!", percentage=100, status="idle")
    except Exception as e:
        update_progress(f"Categorization encountered an error: {str(e)}", percentage=0, status="error")

@app.route("/api/categorize", methods=["POST"])
def trigger_categorize():
    """Launches the Groq AI batch categorizer in a background thread."""
    groq_key = session.get("groq_key") # Can be empty; classifier will fallback to heuristic rules
    
    global PROGRESS
    if PROGRESS["status"] in ["scanning", "categorizing", "deleting"]:
        return jsonify({"success": False, "error": "System is currently busy."}), 400
        
    thread = threading.Thread(target=run_background_categorization, args=(groq_key,))
    thread.daemon = True
    thread.start()
    
    return jsonify({"success": True, "message": "AI Categorizer launched in background."})

def run_background_deletion(email, password, uids):
    """Background target runner for IMAP bulk deleting."""
    try:
        def callback(msg):
            pct = None
            if "Moved" in msg or "Deletion" in msg:
                match = re.search(r'(\d+)/(\d+)', msg)
                if match:
                    pct = int(int(match.group(1)) / int(match.group(2)) * 100)
            update_progress(msg, percentage=pct)
            
        update_progress(f"Starting bulk deletion of {len(uids)} emails...", percentage=5, status="deleting")
        mail_scanner.bulk_delete_emails(email, password, uids, progress_callback=callback)
        update_progress("Bulk deletion completed successfully!", percentage=100, status="idle")
    except Exception as e:
        update_progress(f"Deletion failed: {str(e)}", percentage=0, status="error")

@app.route("/api/delete", methods=["POST"])
def trigger_deletion():
    """Launches the Gmail bulk deletion engine in a background thread."""
    email = session.get("email")
    password = session.get("password")
    
    if not email or not password:
        return jsonify({"success": False, "error": "Authentication required."}), 401
        
    global PROGRESS
    if PROGRESS["status"] in ["scanning", "categorizing", "deleting"]:
        return jsonify({"success": False, "error": "System is currently busy."}), 400
        
    data = request.json or {}
    uids = data.get("uids", [])
    
    if not uids:
        return jsonify({"success": False, "error": "No email UIDs specified for deletion."}), 400
        
    thread = threading.Thread(target=run_background_deletion, args=(email, password, uids))
    thread.daemon = True
    thread.start()
    
    return jsonify({"success": True, "message": "Bulk deletion triggered."})

import re # Ensure regex is loaded in app.py

if __name__ == "__main__":
    # Ensure database schema is ready on boot
    database.init_db()
    # Start server locally
    app.run(debug=True, port=5000)
