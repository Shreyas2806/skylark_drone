# Deployment Guide - Skylark Drones Agent

## Option 1: Deploy to Replit (Recommended - Fastest)

### Steps:
1. Go to https://replit.com → Sign in/Sign up
2. Click "Create Repl" → Select "Python"
3. Upload project files (or import from GitHub)
4. Click "Run" → App starts automatically
5. Click "Share" → Get public link

### .replit file (create in root):
```
run = "python app.py"
entrypoint = "app.py"
modules = ["python-3.10"]
```

### Expected Output:
```
🛸 Skylark Drones - Operations Coordinator Agent
Starting Flask server on http://localhost:5000
```

**Advantages:**
- ✅ One-click deployment
- ✅ Free tier available
- ✅ Automatic restarts
- ✅ Shareable public link

---

## Option 2: Deploy to Railway

### Prerequisites:
- GitHub account (upload code there first)
- Railway account: https://railway.app

### Steps:
1. Connect GitHub repo to Railway
2. Railway auto-detects Python project
3. Set start command: `python app.py`
4. Deploy automatically on push

### Railway.json:
```json
{
  "build": {
    "builder": "dockerfile"
  },
  "deploy": {
    "restartPolicyType": "always",
    "restartPolicyMaxRetries": 10
  }
}
```

**Cost:** ~$5/month for always-on service

---

## Option 3: Docker Container Deployment

### Dockerfile (create in root):
```dockerfile
FROM python:3.10-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 5000
CMD ["python", "app.py"]
```

### Build & Run:
```bash
docker build -t drone-agent .
docker run -p 5000:5000 drone-agent
```

### Push to Docker Hub:
```bash
docker tag drone-agent YOUR_USERNAME/drone-agent
docker push YOUR_USERNAME/drone-agent
```

---

## Option 4: Deploy to Vercel (Advanced)

### Install Vercel CLI:
```bash
npm install -g vercel
```

### Deploy:
```bash
vercel --prod
```

**Note:** Vercel is optimized for Next.js; Flask works but needs serverless adapter.

---

## Environment Variables

Create `.env` file (don't commit to git):
```
SPREADSHEET_ID=your-google-sheet-id
FLASK_ENV=production
DEBUG=False
```

In app.py, load with:
```python
from dotenv import load_dotenv
import os

load_dotenv()
SPREADSHEET_ID = os.getenv('SPREADSHEET_ID')
```

---

## Production Checklist

- [ ] Set `DEBUG=False` in app.py
- [ ] Use environment variables for secrets
- [ ] Add HTTPS/SSL certificate
- [ ] Setup logging (not just print)
- [ ] Add rate limiting (prevent abuse)
- [ ] Enable CORS only for trusted domains
- [ ] Database backup strategy (if using persistent storage)
- [ ] Monitor uptime/errors (e.g., Sentry, New Relic)
- [ ] Add request timeout (prevent hanging)
- [ ] Setup CI/CD pipeline (GitHub Actions)

---

## Monitoring

### View Logs:
**Replit:** "Show hidden files" → .replit output  
**Railway:** Dashboard → "Logs" tab  
**Docker:** `docker logs <container-id>`

### Health Check Endpoint (Add to app.py):
```python
@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "healthy"}), 200
```

Then test: `curl https://your-app.repl.co/health`

---

## Troubleshooting Deployment

### Issue: Port 5000 not accessible
**Solution:** Some platforms require PORT env var
```python
port = os.getenv('PORT', 5000)
app.run(host='0.0.0.0', port=int(port))
```

### Issue: Google Sheets auth fails in production
**Solution:** Use environment variable for credentials:
```python
import json
creds_json = os.getenv('GOOGLE_CREDS')
creds = Credentials.from_service_account_info(json.loads(creds_json))
```

### Issue: Static files (CSS/JS) not loading
**Solution:** Flask expects templates/ and static/ folders:
```
drone/
├── app.py
├── templates/
│   └── index.html
└── static/
    └── style.css
```

### Issue: 502 Bad Gateway
**Solution:** App crashed. Check:
1. Dependencies installed (`pip install -r requirements.txt`)
2. No syntax errors (`python -m py_compile app.py`)
3. Correct port configured
4. Check logs for stack trace

---

## Performance Tuning

### For Small Scale (< 100 missions):
- Current setup sufficient
- In-memory pandas is fast

### For Medium Scale (100-1000 missions):
- Add caching: `pip install redis`
- Use connection pooling for database

### For Large Scale (> 1000 missions):
- Migrate to PostgreSQL/MongoDB
- Add Celery for async tasks
- Implement ElasticSearch for full-text search
- Use load balancer (nginx/HAProxy)

---

## Backup & Recovery

### Backup CSV Data:
```bash
# Automated daily backup
0 3 * * * cp -r ~/drone/dataset ~/backups/dataset_$(date +\%Y\%m\%d)
```

### Restore from Backup:
```bash
cp ~/backups/dataset_20260210/* ~/drone/dataset/
# Restart app
```

---

## Security Best Practices

1. **Never commit credentials.json**
   ```bash
   # Add to .gitignore
   echo "credentials.json" >> .gitignore
   ```

2. **Use HTTPS in production**
   - Replit: automatic
   - Railway: automatic
   - Self-hosted: use certbot (Let's Encrypt)

3. **Validate all user inputs**
   ```python
   # Already done with regex patterns
   mission_match = re.search(r'(?:assign|to)\s+(\w+)', query, re.IGNORECASE)
   ```

4. **Rate limit API**
   ```python
   from flask_limiter import Limiter
   limiter = Limiter(app, key_func=lambda: request.remote_addr)
   
   @app.route('/api/chat', methods=['POST'])
   @limiter.limit("100 per hour")
   def chat():
       ...
   ```

---

## Version Control

### Initialize Git repo:
```bash
git init
git add .
git commit -m "Initial commit: Skylark Drones Agent"
git branch -M main
git remote add origin https://github.com/yourusername/drone-agent.git
git push -u origin main
```

### GitHub Actions CI/CD:
Create `.github/workflows/deploy.yml`:
```yaml
name: Deploy
on:
  push:
    branches: [ main ]
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Deploy to Railway
        run: |
          npm install -g @railway/cli
          railway up --service drone-agent
        env:
          RAILWAY_TOKEN: ${{ secrets.RAILWAY_TOKEN }}
```

---

**Status:** Ready for deployment  
**Last Updated:** February 10, 2026
