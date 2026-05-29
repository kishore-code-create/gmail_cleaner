import re
import json
import requests
import database

# Common English stop words to filter out when extracting keywords locally
STOP_WORDS = {
    'a', 'about', 'above', 'after', 'again', 'against', 'all', 'am', 'an', 'and', 'any', 'are', 'arent', 'as', 'at',
    'be', 'because', 'been', 'before', 'being', 'below', 'between', 'both', 'but', 'by', 'cant', 'cannot', 'could',
    'couldnt', 'did', 'didnt', 'do', 'does', 'doesnt', 'doing', 'dont', 'down', 'during', 'each', 'few', 'for', 'from',
    'further', 'had', 'hadnt', 'has', 'hasnt', 'have', 'havent', 'having', 'he', 'hed', 'hell', 'hes', 'her', 'here',
    'heres', 'hers', 'herself', 'him', 'himself', 'his', 'how', 'hows', 'i', 'id', 'ill', 'im', 'ive', 'if', 'in',
    'into', 'is', 'isnt', 'it', 'its', 'itself', 'lets', 'me', 'more', 'most', 'mustnt', 'my', 'myself', 'no', 'nor',
    'not', 'of', 'off', 'on', 'once', 'only', 'or', 'other', 'ought', 'our', 'ours', 'ourselves', 'out', 'over', 'own',
    'same', 'shant', 'she', 'shed', 'shell', 'shes', 'should', 'shouldnt', 'so', 'some', 'such', 'than', 'that', 'thats',
    'the', 'their', 'theirs', 'them', 'themselves', 'then', 'there', 'theres', 'these', 'they', 'theyd', 'theyll',
    'theyre', 'theyve', 'this', 'those', 'through', 'to', 'too', 'under', 'until', 'up', 'very', 'was', 'wasnt', 'we',
    'wed', 'well', 'were', 'weve', 'werent', 'what', 'whats', 'when', 'whens', 'where', 'wheres', 'which', 'while',
    'who', 'whos', 'whom', 'why', 'whys', 'with', 'wont', 'would', 'wouldnt', 'you', 'youd', 'youll', 'youre', 'youve',
    'your', 'yours', 'yourself', 'yourselves', 're', 'fwd', 'fw', 'reply', 'update', 'notification'
}

def extract_local_keywords(text):
    """
    Strips punctuation, lowercases, filters stop words, and extracts 
    the top 4 descriptive keywords from an email subject line.
    """
    if not text:
        return []
    
    # Normalize to lowercase and remove non-alphabetic chars
    words = re.findall(r'\b[a-z]{3,15}\b', text.lower())
    
    # Filter out stop words and short terms
    filtered = [w for w in words if w not in STOP_WORDS]
    
    # Count frequencies of unique words and keep order
    seen = {}
    for word in filtered:
        seen[word] = seen.get(word, 0) + 1
        
    # Sort by frequency and return top 4 keywords
    sorted_words = sorted(seen.keys(), key=lambda w: seen[w], reverse=True)
    return sorted_words[:4]

def classify_senders_batch(groq_key, batch_data):
    """
    Calls the Groq API in JSON Mode to categorize a batch of unique senders
    along with their sample subject lines.
    
    batch_data format:
    [
        {"sender_email": "...", "sender_name": "...", "subjects": ["...", "..."]},
        ...
    ]
    """
    if not groq_key:
        # Fallback to local heuristic categorization if API key is not provided
        return local_heuristic_fallback(batch_data)
        
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {groq_key}",
        "Content-Type": "application/json"
    }
    
    system_prompt = (
        "You are an elite email categorization AI. Your task is to categorize corporate and subscription senders "
        "into a structured folder hierarchy (maximum 3 levels, separated by slashes, e.g. 'Promotions/Shopping/Amazon', "
        "'Social/LinkedIn', 'Newsletters/Technology', 'Security/Alerts'). "
        "For each sender, analyze their sender name, email address, and sample subject lines. "
        "Extract 4-5 relevant keywords for this sender. "
        "You MUST respond ONLY with a raw JSON object mapping each sender_email to its category and keywords. "
        "Do not include any chat wrapper, markdown formatting, or HTML. "
        "Follow this exact JSON structure:\n"
        "{\n"
        "  \"sender@domain.com\": {\n"
        "    \"category\": \"Folder/Subfolder/Sub-subfolder\",\n"
        "    \"keywords\": \"keyword1, keyword2, keyword3\"\n"
        "  }\n"
        "}"
    )
    
    user_prompt = f"Categorize the following senders:\n{json.dumps(batch_data, indent=2)}"
    
    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.1,
        "response_format": {"type": "json_object"}
    }
    
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=20)
        response.raise_for_status()
        result_json = response.json()
        raw_content = result_json["choices"][0]["message"]["content"]
        classifications = json.loads(raw_content)
        return classifications
    except Exception as e:
        print(f"Error during Groq API call: {e}")
        # Fallback to heuristics in case of network or API error
        return local_heuristic_fallback(batch_data)

def local_heuristic_fallback(batch_data):
    """
    Robust local rule-based fallback categorization system.
    Runs when the Groq key is missing, invalid, or rate-limited.
    """
    fallback_results = {}
    
    for item in batch_data:
        email = item["sender_email"].lower()
        name = item["sender_name"].lower()
        subjects_str = " ".join(item["subjects"]).lower()
        
        # Local keyword checking logic
        category = "Other/Unsorted"
        keywords = ["email"]
        
        # 1. Social Category
        if any(x in email or x in name for x in ["linkedin", "facebook", "twitter", "instagram", "pinterest", "reddit", "social"]):
            category = "Social/Media"
            keywords = ["network", "profile", "updates", "social"]
            if "linkedin" in email:
                category = "Social/LinkedIn"
                
        # 2. Finance Category
        elif any(x in email or x in name or x in subjects_str for x in ["bank", "payment", "billing", "invoice", "receipt", "paypal", "stripe", "visa", "card", "finance"]):
            category = "Finance/Transactions"
            keywords = ["invoice", "receipt", "payment", "finance"]
            
        # 3. Promotions & Shopping
        elif any(x in email or x in name or x in subjects_str for x in ["promo", "offer", "discount", "deal", "coupon", "shop", "sale", "order", "buy", "store", "amazon", "ebay", "flipkart", "marketing"]):
            category = "Promotions/Shopping"
            keywords = ["deals", "discount", "sale", "offers"]
            if "amazon" in email:
                category = "Promotions/Shopping/Amazon"
            elif "ebay" in email:
                category = "Promotions/Shopping/eBay"
                
        # 4. Newsletters
        elif any(x in email or x in name or x in subjects_str for x in ["newsletter", "digest", "medium", "substack", "daily", "weekly", "article", "blog"]):
            category = "Newsletters/Updates"
            keywords = ["digest", "articles", "news", "weekly"]
            if "medium" in email:
                category = "Newsletters/Medium"
                
        # 5. Security & Alerts
        elif any(x in email or x in name or x in subjects_str for x in ["alert", "security", "warning", "verify", "otp", "code", "login", "password"]):
            category = "Security/Alerts"
            keywords = ["otp", "login", "security", "code"]
            
        fallback_results[item["sender_email"]] = {
            "category": category,
            "keywords": ", ".join(keywords)
        }
        
    return fallback_results

def process_uncategorized_emails(groq_key, progress_callback=None):
    """
    Finds all emails in the database that lack a category, groups them by sender,
    classifies the senders (using cached data first, falling back to Groq API in batches),
    and updates the database.
    
    progress_callback: A function taking a string message to report progress in real-time.
    """
    conn = database.get_db_connection()
    cursor = conn.cursor()
    
    # Get all emails without categorization
    cursor.execute("""
        SELECT uid, sender_name, sender_email, sender_domain, subject 
        FROM emails 
        WHERE category IS NULL OR category = ''
    """)
    uncategorized_emails = cursor.fetchall()
    conn.close()
    
    if not uncategorized_emails:
        if progress_callback:
            progress_callback("All emails are already organized!")
        return
        
    total_emails = len(uncategorized_emails)
    if progress_callback:
        progress_callback(f"Found {total_emails} uncategorized emails. Initiating smart categorization...")
        
    # Group email records by sender email
    sender_groups = {}
    for email in uncategorized_emails:
        s_email = email["sender_email"]
        if s_email not in sender_groups:
            sender_groups[s_email] = {
                "name": email["sender_name"],
                "domain": email["sender_domain"],
                "subjects": [],
                "uids": []
            }
        # Keep up to 3 subject lines as category clues
        if len(sender_groups[s_email]["subjects"]) < 3:
            sender_groups[s_email]["subjects"].append(email["subject"])
        sender_groups[s_email]["uids"].append(email["uid"])
        
    # Phase A: Check the local cache first
    uncategorized_senders = []
    processed_count = 0
    
    if progress_callback:
        progress_callback(f"Analyzing {len(sender_groups)} unique senders across all emails...")
        
    for s_email, info in sender_groups.items():
        cached = database.get_cached_sender(s_email)
        if cached:
            # Hit! Update all matching emails in the database using the cached category
            category = cached["category"]
            keywords = cached["keywords"]
            for uid in info["uids"]:
                database.update_email_category(uid, category, keywords)
            processed_count += len(info["uids"])
        else:
            # Miss! Add to list for batch Groq API request
            uncategorized_senders.append({
                "sender_email": s_email,
                "sender_name": info["name"],
                "subjects": info["subjects"]
            })
            
    if progress_callback and processed_count > 0:
        progress_callback(f"Smart Cache Hit: Categorized {processed_count}/{total_emails} emails instantly from cache.")
        
    # Phase B: Batch categorize the remaining senders via Groq API
    if uncategorized_senders:
        batch_size = 50  # Groq handles 50 senders comfortably in a single call
        total_senders = len(uncategorized_senders)
        
        for i in range(0, total_senders, batch_size):
            chunk = uncategorized_senders[i:i+batch_size]
            if progress_callback:
                progress_callback(f"Sending batch {i//batch_size + 1} ({len(chunk)} senders) to Groq AI engine...")
                
            # Classify this chunk of senders
            results = classify_senders_batch(groq_key, chunk)
            
            # Save results to cache and update matching emails
            for sender_info in chunk:
                email_addr = sender_info["sender_email"]
                classification = results.get(email_addr, {
                    "category": "Other/Unsorted",
                    "keywords": "general"
                })
                
                cat = classification["category"]
                kws = classification["keywords"]
                
                # Write to database sender cache
                database.save_sender_cache(email_addr, cat, kws)
                
                # Update all emails matching this sender
                uids = sender_groups[email_addr]["uids"]
                for uid in uids:
                    database.update_email_category(uid, cat, kws)
                    
            processed_count += sum(len(sender_groups[s["sender_email"]]["uids"]) for s in chunk)
            if progress_callback:
                progress_callback(f"Progress: Categorized {processed_count}/{total_emails} emails...")
                
    if progress_callback:
        progress_callback("Categorization complete! SQLite index fully synchronized.")
