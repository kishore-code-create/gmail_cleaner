import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gmail_organizer.db")

def get_db_connection():
    """Returns a connection to the SQLite database with row factory enabled."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes the SQLite database schema if it doesn't exist."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Table for storing individual email metadata
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS emails (
            uid INTEGER PRIMARY KEY,
            sender_name TEXT,
            sender_email TEXT,
            sender_domain TEXT,
            subject TEXT,
            date_sent TEXT,
            size INTEGER DEFAULT 0,
            category TEXT,
            keywords TEXT
        )
    """)
    
    # Table for storing the Groq Smart Cache (domain/sender to category mapping)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sender_cache (
            sender_email TEXT PRIMARY KEY,
            category TEXT,
            keywords TEXT,
            confidence REAL DEFAULT 1.0
        )
    """)
    
    # Create indexes for fast searches
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_emails_sender ON emails(sender_email)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_emails_category ON emails(category)")
    
    conn.commit()
    conn.close()

def save_email(uid, sender_name, sender_email, sender_domain, subject, date_sent, size, category=None, keywords=None):
    """Saves or updates email metadata in the database."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT OR REPLACE INTO emails 
        (uid, sender_name, sender_email, sender_domain, subject, date_sent, size, category, keywords)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (uid, sender_name, sender_email, sender_domain, subject, date_sent, size, category, keywords))
    conn.commit()
    conn.close()

def get_all_emails():
    """Retrieves all indexed emails."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM emails")
    rows = cursor.execute("SELECT * FROM emails").fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_cached_sender(sender_email):
    """Retrieves cached categorization details for a given sender email."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM sender_cache WHERE sender_email = ?", (sender_email,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def save_sender_cache(sender_email, category, keywords, confidence=1.0):
    """Saves a categorization entry to the Groq smart cache."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT OR REPLACE INTO sender_cache (sender_email, category, keywords, confidence)
        VALUES (?, ?, ?, ?)
    """, (sender_email, category, keywords, confidence))
    conn.commit()
    conn.close()

def update_email_category(uid, category, keywords):
    """Updates the category and keywords for a specific email."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE emails 
        SET category = ?, keywords = ?
        WHERE uid = ?
    """, (category, keywords, uid))
    conn.commit()
    conn.close()

def delete_emails_from_db(uids):
    """Removes a list of email UIDs from the local database after successful server deletion."""
    if not uids:
        return
    conn = get_db_connection()
    cursor = conn.cursor()
    # Batch execute in chunks of 500 to avoid SQLite limits on parameters
    chunk_size = 500
    for i in range(0, len(uids), chunk_size):
        chunk = uids[i:i+chunk_size]
        placeholders = ",".join("?" for _ in chunk)
        cursor.execute(f"DELETE FROM emails WHERE uid IN ({placeholders})", chunk)
    conn.commit()
    conn.close()

def get_stats():
    """Computes total counts, storage size, and uncategorized email statistics."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    total_emails = cursor.execute("SELECT COUNT(*) FROM emails").fetchone()[0] or 0
    total_size = cursor.execute("SELECT SUM(size) FROM emails").fetchone()[0] or 0
    uncategorized = cursor.execute("SELECT COUNT(*) FROM emails WHERE category IS NULL OR category = ''").fetchone()[0] or 0
    cached_senders = cursor.execute("SELECT COUNT(*) FROM sender_cache").fetchone()[0] or 0
    
    conn.close()
    return {
        "total_emails": total_emails,
        "total_size_mb": round(total_size / (1024 * 1024), 2),
        "uncategorized": uncategorized,
        "cached_senders": cached_senders
    }

def get_category_tree():
    """
    Builds a nested dictionary representation of the category tree.
    Format:
    {
        "Promotions": {
            "size": 1024000,
            "count": 10,
            "subcategories": {
                "Shopping": {
                    "size": 512000,
                    "count": 5,
                    "senders": [
                        {"email": "amazon.com", "count": 3, "size": 300000, "uids": [1, 2, 3]}
                    ]
                }
            }
        }
    }
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT uid, sender_name, sender_email, sender_domain, subject, size, category 
        FROM emails
    """)
    rows = cursor.fetchall()
    conn.close()
    
    tree = {}
    
    for row in rows:
        uid = row["uid"]
        sender_name = row["sender_name"] or "Unknown"
        sender_email = row["sender_email"] or "Unknown"
        sender_domain = row["sender_domain"] or "Unknown"
        size = row["size"] or 0
        cat_path = row["category"] or "Uncategorized"
        
        # Split categories by "/" for multi-level folder support
        parts = [p.strip() for p in cat_path.split("/") if p.strip()]
        if not parts:
            parts = ["Uncategorized"]
            
        current = tree
        for i, part in enumerate(parts):
            if part not in current:
                current[part] = {
                    "size": 0,
                    "count": 0,
                    "subcategories": {},
                    "senders": {}
                }
            
            # Aggregate stats at every level
            current[part]["size"] += size
            current[part]["count"] += 1
            
            if i == len(parts) - 1:
                # Leaf category level: aggregate senders
                senders_dict = current[part]["senders"]
                if sender_email not in senders_dict:
                    senders_dict[sender_email] = {
                        "name": sender_name,
                        "email": sender_email,
                        "domain": sender_domain,
                        "count": 0,
                        "size": 0,
                        "uids": []
                    }
                senders_dict[sender_email]["count"] += 1
                senders_dict[sender_email]["size"] += size
                senders_dict[sender_email]["uids"].append(uid)
            else:
                current = current[part]["subcategories"]
                
    # Helper to convert dictionaries to sorted lists for the UI
    def format_node(node):
        formatted = {}
        for name, data in node.items():
            formatted[name] = {
                "size_mb": round(data["size"] / (1024 * 1024), 2),
                "count": data["count"],
                "subcategories": format_node(data["subcategories"]),
                "senders": sorted(list(data["senders"].values()), key=lambda x: x["count"], reverse=True)
            }
        return formatted

    return format_node(tree)

def clear_all_data():
    """Resets the entire local state, clearing database tables."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM emails")
    cursor.execute("DELETE FROM sender_cache")
    conn.commit()
    conn.close()
