# 🚀 Deployment Guide

## Option 1: Hugging Face Spaces (Recommended for Hackathons)

### Why Hugging Face Spaces?
- ✅ **Free hosting**
- ✅ **Custom domain**
- ✅ **One-click deploy**
- ✅ **Auto-scaling**
- ✅ **Perfect for demos**

### Steps:

1. **Create a Hugging Face Account**
   - Go to: https://huggingface.co
   - Sign up (free)

2. **Create a New Space**
   - Click "New Space"
   - Name: `supply-chain-ai`
   - License: MIT
   - SDK: Docker

3. **Prepare Files**
   
   Create a `README.md` in your repo root:
   ```markdown
   ---
   title: Supply Chain AI
   emoji: 🏭
   colorFrom: purple
   colorTo: blue
   sdk: docker
   sdk_version: latest
   app_port: 8002
   ---
   ```

4. **Deploy via Git**
   ```bash
   # Install Hugging Face CLI
   pip install huggingface_hub
   
   # Login
   huggingface-cli login
   
   # Clone your space
   git clone https://huggingface.co/spaces/YOUR_USERNAME/supply-chain-ai
   cd supply-chain-ai
   
   # Copy all project files here
   # Then commit and push
   git add .
   git commit -m "Deploy Supply Chain AI"
   git push
   ```

5. **Access Your Live App**
   ```
   https://YOUR_USERNAME-supply-chain-ai.hf.space
   ```

---

## Option 2: Railway (Easy Cloud Deployment)

### Steps:

1. **Create Account**
   - Go to: https://railway.app
   - Sign up with GitHub

2. **Deploy from GitHub**
   - Click "New Project"
   - Select "Deploy from GitHub repo"
   - Choose your repository

3. **Configure**
   Railway auto-detects Python apps. Just ensure:
   - `requirements.txt` exists
   - `server.py` has `if __name__ == "__main__"` block

4. **Set Environment Variables**
   ```
   PORT=8002
   ```

5. **Deploy**
   Railway will automatically:
   - Build Docker image
   - Deploy your app
   - Give you a public URL

---

## Option 3: Render (Free Tier Available)

### Steps:

1. **Create Account**
   - Go to: https://render.com
   - Sign up with GitHub

2. **Create Web Service**
   - Click "New +"
   - Select "Web Service"
   - Connect your GitHub repo

3. **Configure**
   ```
   Build Command: pip install -r requirements.txt
   Start Command: python server.py
   ```

4. **Deploy**
   - Render will build and deploy
   - You get: `https://supply-chain-triage.onrender.com`

---

## Option 4: Run Locally (For Demos)

### Quick Start:
```bash
# Clone repo
git clone https://github.com/yourusername/supply-chain-triage.git
cd supply-chain-triage

# Install dependencies
pip install -r requirements.txt

# Start server
python server.py

# Open browser
# http://localhost:8002
```

---

## Docker Deployment

### Build Image:
```bash
docker build -t supply-chain-ai .
```

### Run Container:
```bash
docker run -d -p 8002:8002 --name supply-chain-ai supply-chain-ai
```

### Access:
```
http://localhost:8002
```

### Push to Docker Hub:
```bash
docker tag supply-chain-ai yourusername/supply-chain-ai:latest
docker push yourusername/supply-chain-ai:latest
```

---

## Post-Deployment Checklist

- [ ] App loads at public URL
- [ ] Dashboard displays correctly
- [ ] Reset environment works
- [ ] AI analysis endpoint responds
- [ ] Auto-run simulation completes
- [ ] Charts render properly
- [ ] Mobile responsive (test on phone)
- [ ] API docs accessible at `/docs`

---

## Troubleshooting

### Port Already in Use
```bash
# Windows
netstat -ano | findstr :8002
taskkill /F /PID <PID>

# Linux/Mac
lsof -ti:8002 | xargs kill -9
```

### Dependencies Missing
```bash
pip install -r requirements.txt --upgrade
```

### Server Won't Start
```bash
# Check logs
python server.py 2>&1 | tee debug.log

# Test endpoint
curl http://localhost:8002/test
```

---

## Custom Domain (Optional)

### For Hugging Face:
1. Go to Space Settings
2. Add custom domain
3. Configure DNS (CNAME record)

### For Railway/Render:
1. Go to Project Settings
2. Add custom domain
3. Follow DNS instructions

---

## Performance Optimization

### For Production:
```python
# server.py - Update the last line
import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8002,
        workers=4,  # Multiple workers for concurrency
        log_level="info"
    )
```

---

## Monitoring & Analytics

### Add basic logging:
```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("app.log"),
        logging.StreamHandler()
    ]
)
```

### Track usage:
- Google Analytics (add to dashboard.html)
- Server logs in `/var/log/`
- Uptime monitoring: UptimeRobot (free)

---

## Need Help?

- **FastAPI Docs**: https://fastapi.tiangolo.com/
- **Hugging Face Spaces**: https://huggingface.co/docs/hub/spaces
- **Docker**: https://docs.docker.com/

**Good luck with your deployment! 🚀**
