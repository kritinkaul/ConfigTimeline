# Deployment Guide

## Deploy to Render (Free)

### Step 1: Push to GitHub

```bash
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/YOUR_USERNAME/config-manager.git
git branch -M main
git push -u origin main
```

### Step 2: Deploy Backend

1. Go to https://render.com and sign up
2. Click "New +" → "Web Service"
3. Connect GitHub and select your repo
4. Configure:
   - Name: `config-manager-backend`
   - Environment: `Docker`
   - Docker Context: `./backend`
   - Dockerfile Path: `./backend/Dockerfile`
5. Click "Create Web Service"
6. Copy your backend URL (e.g., `https://config-manager-backend.onrender.com`)

### Step 3: Deploy Frontend

1. Click "New +" → "Web Service" again
2. Select same repo
3. Configure:
   - Name: `config-manager-frontend`
   - Environment: `Docker`
   - Docker Context: `./frontend`
   - Dockerfile Path: `./frontend/Dockerfile`
   - Add Environment Variable:
     - Key: `VITE_API_URL`
     - Value: `https://config-manager-backend.onrender.com` (from step 2)
4. Click "Create Web Service"
5. Your frontend URL: `https://config-manager-frontend.onrender.com`

### Step 4: Share!

**Your live demo URLs:**
- Frontend: `https://config-manager-frontend.onrender.com`
- API: `https://config-manager-backend.onrender.com`
- API Docs: `https://config-manager-backend.onrender.com/docs`

**GitHub:** `https://github.com/YOUR_USERNAME/config-manager`

---

## Important Notes

⚠️ **Free Tier Limitations:**
- Services spin down after 15 minutes of inactivity
- First request after sleep takes ~30 seconds to wake up
- Limited to 750 hours/month

💡 **Pro Tip:** 
Mention in your application: "Demo hosted on Render free tier - first load may take 30s"

---

## Alternative: Deploy Backend Only

If you want faster performance, deploy only the backend:

1. Deploy backend to Render
2. Run frontend locally pointing to deployed API
3. Share: "Backend live at [URL], run frontend locally with docker-compose"
