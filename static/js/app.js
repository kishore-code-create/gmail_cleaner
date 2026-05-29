// Core Global State
let selectedUIDs = new Set();
let allTreeData = {};
let currentStatus = "idle";

// Document Ready Handler
document.addEventListener("DOMContentLoaded", () => {
    initSSE();
    fetchStats();
    fetchTree();

    // Event Bindings
    document.getElementById("credentials-form").addEventListener("submit", handleConnect);
    document.getElementById("categorize-btn").addEventListener("click", triggerCategorization);
    document.getElementById("delete-btn").addEventListener("click", triggerBulkDeletion);
    document.getElementById("clear-btn").addEventListener("click", triggerDBClear);
});

// 1. Live SSE Connection Manager
function initSSE() {
    const eventSource = new EventSource("/api/progress");

    eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data);
        
        // Update Progress UI
        document.getElementById("progress-message").textContent = data.message;
        document.getElementById("progress-pct").textContent = `${data.percentage}%`;
        document.getElementById("progress-bar-fill").style.width = `${data.percentage}%`;

        // Update Global Status Dot
        const statusDot = document.getElementById("status-dot");
        const statusText = document.getElementById("status-text");
        
        // Track state transitions to update tree and stats automatically
        if (data.status !== currentStatus) {
            const oldStatus = currentStatus;
            currentStatus = data.status;
            
            if (currentStatus === "idle") {
                statusDot.className = "status-dot";
                statusText.textContent = "System Idle";
                enableControls(true);
                
                // If we just finished a background operation, refresh database metrics and folder structures
                if (oldStatus === "scanning" || oldStatus === "categorizing" || oldStatus === "deleting") {
                    fetchStats();
                    fetchTree();
                    hideOverlay();
                }
            } else if (currentStatus === "error") {
                statusDot.className = "status-dot error";
                statusText.textContent = "Operation Error";
                enableControls(true);
                hideOverlay();
            } else {
                statusDot.className = "status-dot busy";
                statusText.textContent = `System Busy: ${currentStatus}`;
                enableControls(false);
            }
        }

        // Update Deletion Overlay Text if actively deleting
        if (currentStatus === "deleting") {
            showOverlay("Bulk Deleting Emails", data.message);
        }

        // Render Terminal Log Output
        const logWindow = document.getElementById("log-window");
        logWindow.innerHTML = ""; // Clear for re-draw of recent logs
        data.logs.slice(-15).forEach(log => {
            const entry = document.createElement("div");
            entry.className = "log-entry";
            if (log.toLowerCase().includes("error") || log.toLowerCase().includes("fail")) {
                entry.className += " error";
            }
            entry.textContent = log;
            logWindow.appendChild(entry);
        });
    };

    eventSource.onerror = (err) => {
        console.error("SSE connection closed or lost. Retrying...", err);
    };
}

// Enable/Disable Controls during crawling operations
function enableControls(enable) {
    document.getElementById("connect-btn").disabled = !enable;
    document.getElementById("clear-btn").disabled = !enable;
    
    // Manage AI Categorizer state based on count
    const totalCount = parseInt(document.getElementById("stat-total").textContent) || 0;
    const uncatCount = parseInt(document.getElementById("stat-uncat").textContent) || 0;
    
    document.getElementById("categorize-btn").disabled = !enable || totalCount === 0 || uncatCount === 0;
}

// 2. Fetch Stats & Totals API
async function fetchStats() {
    try {
        const res = await fetch("/api/stats");
        const data = await res.json();
        if (data.success) {
            document.getElementById("stat-total").textContent = data.stats.total_emails;
            document.getElementById("stat-size").textContent = data.stats.total_size_mb.toFixed(2);
            document.getElementById("stat-uncat").textContent = data.stats.uncategorized;
            document.getElementById("stat-cache").textContent = data.stats.cached_senders;

            // Trigger categorizer enable/disable
            const isIdle = currentStatus === "idle";
            document.getElementById("categorize-btn").disabled = !isIdle || data.stats.total_emails === 0 || data.stats.uncategorized === 0;
        }
    } catch (e) {
        console.error("Error loading stats:", e);
    }
}

// 3. Connect & Trigger Crawler
async function handleConnect(e) {
    e.preventDefault();
    
    const email = document.getElementById("email").value;
    const password = document.getElementById("password").value;
    const groqKey = document.getElementById("groq_key").value;

    updateProgressUI("Logging into secure server...", 0);

    try {
        // Save to session
        const saveRes = await fetch("/api/save-credentials", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ email, password, groq_key: groqKey })
        });
        
        const saveData = await saveRes.json();
        if (!saveRes.ok) throw new Error(saveData.error);

        // Run Background Scan
        const scanRes = await fetch("/api/scan", { method: "POST" });
        const scanData = await scanRes.json();
        if (!scanRes.ok) throw new Error(scanData.error);
        
        console.log("Sync crawl kicked off successfully.");
    } catch (err) {
        alert(`Authentication/Scan Launch Error: ${err.message}`);
        updateProgressUI(`Error: ${err.message}`, 0, "error");
    }
}

// 4. Trigger Categorizer API
async function triggerCategorization() {
    try {
        const res = await fetch("/api/categorize", { method: "POST" });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error);
        console.log("AI Classifier process successfully triggered.");
    } catch (err) {
        alert(`AI Classifier Launch Error: ${err.message}`);
    }
}

// 5. Fetch and Render Hierarchical Category Tree
async function fetchTree() {
    try {
        const res = await fetch("/api/tree");
        const data = await res.json();
        if (data.success) {
            allTreeData = data.tree;
            renderTree(data.tree);
            updateSelectionMetrics();
        }
    } catch (e) {
        console.error("Error loading tree structure:", e);
    }
}

function renderTree(tree) {
    const container = document.getElementById("tree-container");
    container.innerHTML = "";
    selectedUIDs.clear();

    const rootKeys = Object.keys(tree);
    if (rootKeys.length === 0) {
        container.innerHTML = `
            <div class="empty-tree">
                <i class="fa-solid fa-inbox"></i>
                <h3>No Emails Scanned Yet</h3>
                <p style="font-size: 0.85rem; color: var(--text-secondary); margin-top: 0.5rem; max-width: 400px; margin-left: auto; margin-right: auto;">
                    Connect your account and run the inbox scan first. Our system will extract the tree hierarchy here, allowing you to delete folder structures.
                </p>
            </div>`;
        return;
    }

    // Build the dynamic hierarchy recursively
    rootKeys.forEach(catName => {
        container.appendChild(createTreeNode(catName, tree[catName], catName));
    });
}

function createTreeNode(name, node, path) {
    const div = document.createElement("div");
    div.className = "tree-node";

    const hasSubcats = Object.keys(node.subcategories).length > 0;
    const hasSenders = node.senders && node.senders.length > 0;
    const expandable = hasSubcats || hasSenders;

    // Build HTML for Header
    const header = document.createElement("div");
    header.className = "tree-header";
    
    // Chevron Icon for expand
    let chevronHtml = expandable ? `<i class="fa-solid fa-chevron-right node-chevron"></i>` : `<span style="width:18px; display:inline-block;"></span>`;
    
    // Folder Icon
    let folderIcon = path.includes("/") ? "fa-regular fa-folder-open" : "fa-solid fa-folder";
    if (name === "Uncategorized") folderIcon = "fa-solid fa-question-circle";

    header.innerHTML = `
        <input type="checkbox" class="node-checkbox" data-path="${path}">
        ${chevronHtml}
        <i class="${folderIcon} node-icon"></i>
        <span class="node-name">${name}</span>
        <span class="node-meta">${node.count} mails | ${node.size_mb.toFixed(1)} MB</span>
    `;

    // Children Wrapper Container
    const childrenContainer = document.createElement("div");
    childrenContainer.className = "node-children";

    // Append Node Subcategories
    if (hasSubcats) {
        Object.keys(node.subcategories).forEach(subcatName => {
            const subNode = node.subcategories[subcatName];
            childrenContainer.appendChild(createTreeNode(subcatName, subNode, `${path}/${subcatName}`));
        });
    }

    // Append Leaf Senders
    if (hasSenders) {
        node.senders.forEach(sender => {
            const senderDiv = document.createElement("div");
            senderDiv.className = "sender-item";
            
            // Format sender display name
            const cleanName = sender.name !== sender.email ? sender.name : sender.domain;

            senderDiv.innerHTML = `
                <input type="checkbox" class="sender-checkbox" data-uids="${JSON.stringify(sender.uids)}" data-size="${sender.size}">
                <i class="fa-regular fa-envelope sender-icon"></i>
                <span class="sender-name">${cleanName} <span class="sender-email">&lt;${sender.email}&gt;</span></span>
                <span class="sender-meta">${sender.count} mails | ${(sender.size / (1024*1024)).toFixed(2)} MB</span>
            `;

            // Sender checkbox click listener
            const chk = senderDiv.querySelector(".sender-checkbox");
            chk.addEventListener("change", handleSenderSelection);
            
            childrenContainer.appendChild(senderDiv);
        });
    }

    // Bind Expand Collapse Actions to Chevron / Header text
    if (expandable) {
        const chev = header.querySelector(".node-chevron");
        const toggleExpand = (e) => {
            // Avoid triggering toggle if clicking checkbox directly
            if (e.target.className === "node-checkbox") return;
            chev.classList.toggle("expanded");
            childrenContainer.classList.toggle("visible");
        };
        header.addEventListener("click", toggleExpand);
    }

    // Bind Parent Checkbox Cascades
    const parentCheckbox = header.querySelector(".node-checkbox");
    parentCheckbox.addEventListener("change", (e) => {
        const isChecked = e.target.checked;
        
        // Check/Uncheck all child checkboxes recursively
        childrenContainer.querySelectorAll("input[type='checkbox']").forEach(childChk => {
            childChk.checked = isChecked;
            // Manually dispatch change events to update selected UIDs appropriately
            childChk.dispatchEvent(new Event("change"));
        });
        
        updateSelectionMetrics();
    });

    div.appendChild(header);
    div.appendChild(childrenContainer);
    return div;
}

// 6. Cascading Checkbox UID Accumulation Engine
function handleSenderSelection(e) {
    const chk = e.target;
    const uids = JSON.parse(chk.dataset.uids);
    
    if (chk.checked) {
        uids.forEach(uid => selectedUIDs.add(uid));
    } else {
        uids.forEach(uid => selectedUIDs.delete(uid));
    }
    
    updateSelectionMetrics();
}

function updateSelectionMetrics() {
    let totalUidsCount = selectedUIDs.size;
    let totalSizeMB = 0;

    // Scan all checked sender leaf nodes in the DOM to tally total selected file size
    document.querySelectorAll(".sender-checkbox:checked").forEach(chk => {
        totalSizeMB += parseInt(chk.dataset.size || 0);
    });

    totalSizeMB = totalSizeMB / (1024 * 1024); // Convert Bytes to Megabytes

    // Update Counter Display
    document.getElementById("selected-count").textContent = totalUidsCount.toLocaleString();
    document.getElementById("selected-size").textContent = totalSizeMB.toFixed(2);

    // Toggle Action Button State
    const deleteBtn = document.getElementById("delete-btn");
    const isIdle = currentStatus === "idle";
    deleteBtn.disabled = !isIdle || totalUidsCount === 0;
}

// 7. Trigger Bulk Deletion Workflow
async function triggerBulkDeletion() {
    const totalCount = selectedUIDs.size;
    if (totalCount === 0) return;

    const confirmMsg = `WARNING: You are about to permanently delete ${totalCount.toLocaleString()} selected emails from your Gmail account!\n\nThis operation is irreversible and will purge them from Gmail's servers.\n\nDo you wish to proceed?`;
    if (!confirm(confirmMsg)) return;

    const uidsArray = Array.from(selectedUIDs);
    
    showOverlay("Bulk Deleting Emails", "Connecting to Gmail secure servers...");
    
    try {
        const res = await fetch("/api/delete", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ uids: uidsArray })
        });
        
        const data = await res.json();
        if (!res.ok) throw new Error(data.error);
        
        console.log("Delete request accepted. Deletions executing in background thread.");
    } catch (err) {
        alert(`Deletion Launch Error: ${err.message}`);
        hideOverlay();
    }
}

// 8. DB Resets & Data Clearing
async function triggerDBClear() {
    if (!confirm("Are you sure you want to clear your local database index?\n\nThis resets the UI but does NOT delete any emails from Gmail servers.")) return;

    try {
        const res = await fetch("/api/clear", { method: "POST" });
        const data = await res.json();
        if (data.success) {
            alert("Local state cleared successfully.");
            fetchStats();
            fetchTree();
        }
    } catch (e) {
        alert(`Failed to clear local database: ${e}`);
    }
}

// UI Overlay Helper Utility
function showOverlay(title, text) {
    const overlay = document.getElementById("loading-overlay");
    document.getElementById("overlay-title").textContent = title;
    document.getElementById("overlay-text").textContent = text;
    overlay.classList.add("active");
}

function hideOverlay() {
    const overlay = document.getElementById("loading-overlay");
    overlay.classList.remove("active");
}

// Manual helper to update local progress states if needed
function updateProgressUI(msg, pct, status = null) {
    document.getElementById("progress-message").textContent = msg;
    document.getElementById("progress-pct").textContent = `${pct}%`;
    document.getElementById("progress-bar-fill").style.width = `${pct}%`;
}
