# QUICK START GUIDE - Skylark Drones Agent

## 🚀 Deploy in 2 Minutes (Replit)

### Step 1: Go to Replit
https://replit.com → Sign in → Create new Repl → Python

### Step 2: Upload Files
Drag & drop all project files, or:
1. New file → Copy-paste `app.py`
2. New folder `templates/` → Add `index.html`
3. New folder `dataset/` → Add CSV files
4. New file → Copy-paste `agent.py`, `requirements.txt`, `.gitignore`

### Step 3: Click "Run"
```
🛸 Skylark Drones - Operations Coordinator Agent
Starting Flask server on http://localhost:5000
```

### Step 4: Open Browser
Click the "Open in new tab" button → Your live app!

### Step 5: Share Link
Click "Share" button → Send link to reviewers

---

## 💻 Run Locally (5 minutes)

```bash
# 1. Install dependencies
pip install flask flask-cors pandas gspread google-auth-oauthlib

# 2. Run server
python app.py

# 3. Open browser
http://localhost:5000

# 4. Try commands from sidebar or type:
#    "Find available pilots with mapping skill in Bangalore"
#    "Show current assignments"
#    "Check for conflicts"
```

---

## 📋 What To Demo

### 1. **Roster Management** (30 sec)
```
User: "Find available pilots with mapping skill in Bangalore"
Agent: ✅ Shows 2 available pilots with skills matched
```

### 2. **Drone Inventory** (30 sec)
```
User: "Find drones with LiDAR capability in Bangalore"
Agent: ✅ Shows DJI M300 available
```

### 3. **Assignments** (30 sec)
```
User: "Show current assignments"
Agent: ✅ Lists assigned missions with dates
```

### 4. **Conflict Detection** (30 sec)
```
User: "Check for conflicts"
Agent: ✅ Reports no conflicts (or lists any found)
```

### 5. **Update Status** (30 sec)
```
User: "Update Neha status to Available"
Agent: ✅ Updates and shows confirmation
```

### 6. **Urgent Reassignment** (30 sec)
```
User: "Urgent reassignment for PRJ002"
Agent: ✅ Finds alternative pilot and reassigns
```

**Total Demo Time: ~3 minutes**

---

## 🎯 Key Features to Highlight

✅ **Conversational UI** - Natural language queries, no forms to fill  
✅ **4 Core Features** - Roster, Drones, Assignments, Conflicts  
✅ **Smart Matching** - Auto-assigns pilots/drones based on requirements  
✅ **Conflict Detection** - Catches scheduling issues automatically  
✅ **Google Sheets Ready** - 2-way sync (code prepared, local CSV for testing)  
✅ **Production Ready** - Deployable in 2 clicks  

---

## 📁 File Checklist

**Core Files:**
- ✅ `app.py` - Flask server (main entry point)
- ✅ `agent.py` - Coordinator logic
- ✅ `templates/index.html` - Chat UI
- ✅ `dataset/` - Sample data (3 CSV files)
- ✅ `requirements.txt` - Dependencies

**Documentation:**
- ✅ `README.md` - Full guide (read this!)
- ✅ `DECISION_LOG.md` - Architecture decisions
- ✅ `DEPLOYMENT.md` - Deploy anywhere guide
- ✅ `SUBMISSION_SUMMARY.md` - Deliverables checklist

**Config:**
- ✅ `.gitignore` - Don't commit secrets
- ✅ `requirements.txt` - Install packages

---

## ❓ Frequently Asked Questions

### Q: How do I enable Google Sheets sync?
A: See README.md under "Enable Google Sheets Integration" - takes ~10 min

### Q: Can I deploy without local setup?
A: Yes! Upload to Replit → Click "Run" → Done

### Q: What if the app crashes?
A: Check logs → Common issues in README.md "Troubleshooting"

### Q: How do I add more pilots/drones?
A: Edit CSV files in `dataset/` folder → Restart app

### Q: Can multiple people use it at same time?
A: Yes, it's a web app. Flask handles concurrent requests.

### Q: Is the data persistent?
A: Only while app is running. To persist, enable Google Sheets sync.

---

## 🔗 Important Links

- **Live Demo:** https://your-replit-link.repl.co (after deployment)
- **Code:** All files in this folder
- **Full Docs:** [README.md](README.md)
- **Architecture:** [DECISION_LOG.md](DECISION_LOG.md)
- **Deploy Guide:** [DEPLOYMENT.md](DEPLOYMENT.md)

---

## ⚡ Pro Tips

1. **Sidebar Prompts** - Click any sidebar prompt to auto-fill message
2. **Help Command** - Type "help" to see all available commands
3. **Summary** - Type "summary" for system overview
4. **Multiple Criteria** - "Find pilots with mapping skill AND DGCA cert in Bangalore"

---

## 📊 System Status

```
Pilots:     4 total (3 available, 1 on leave)
Drones:     4 total (3 available, 1 in maintenance)
Missions:   3 total (1 assigned, 2 unassigned)
Conflicts:  0 detected
```

---

## 🎉 You're All Set!

1. ✅ Code is ready
2. ✅ Documentation is complete
3. ✅ Ready to deploy
4. ✅ Ready to demo

**Next Step:** Click "Run" and share the link!

---

**Questions?** Check README.md or DECISION_LOG.md

**Ready to submit!** 🚀
