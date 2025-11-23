# 🔧 FIX: "Failed to detect vehicles" Error

## ✅ Quick Fix (Try This First!)

### Step 1: Restart the API Server
```bash
cd /home/muhammad-fasih/Downloads/PROVAX
./restart_api.sh
```

This will:
- Stop any running servers
- Start a fresh instance
- Verify it's working
- Show you the status

### Step 2: Refresh Your Browser
- Press `Ctrl+Shift+R` (hard refresh)
- Or close and reopen the browser
- Open `web_interface.html` again

### Step 3: Test
- Open the test page: `test_api.html`
- Should show all green checkmarks ✅
- If you see red ❌, check logs below

---

## 🔍 Diagnostics

### Check if API is Running
```bash
curl http://localhost:8000/health
```

**Expected output:**
```json
{
  "status": "healthy",
  "model_loaded": true,
  "classes": {...}
}
```

**If it fails:**
```bash
# Start the server
cd /home/muhammad-fasih/Downloads/PROVAX
source venv311/bin/activate
python3 services/structure_ai/main_yolo.py
```

---

### Check Server Logs
```bash
tail -f /home/muhammad-fasih/Downloads/PROVAX/api_server.log
```

Look for:
- ✅ `Uvicorn running on http://0.0.0.0:8000`
- ❌ `Error` or `Exception`

---

### Verify Port is Open
```bash
ss -tlnp | grep :8000
```

**Should show:**
```
LISTEN 0 ... 0.0.0.0:8000 ... python3
```

---

## 🐛 Common Issues & Solutions

### Issue 1: "Cannot connect to API server"

**Cause:** Server not running

**Solution:**
```bash
./restart_api.sh
```

---

### Issue 2: "CORS error" in browser console

**Cause:** Missing CORS headers

**Solution:** CORS is already enabled in the updated `main_yolo.py`

Verify with:
```bash
curl -I http://localhost:8000/health | grep -i cors
```

Should show: `access-control-allow-origin: *`

---

### Issue 3: Server starts then crashes

**Cause:** Port already in use or missing dependencies

**Solution:**
```bash
# Kill old processes
pkill -f main_yolo.py

# Check port
lsof -i :8000

# If something else is using port 8000, kill it or change port
# To change port, edit main_yolo.py line 85:
# uvicorn.run(app, host="0.0.0.0", port=8001)
```

---

### Issue 4: "Module not found" error

**Cause:** Missing dependencies

**Solution:**
```bash
cd /home/muhammad-fasih/Downloads/PROVAX
source venv311/bin/activate
pip install fastapi uvicorn python-multipart ultralytics -U
```

---

### Issue 5: Browser shows timeout

**Cause:** Server is slow or frozen

**Solution:**
```bash
# Restart with verbose logging
pkill -f main_yolo.py
cd /home/muhammad-fasih/Downloads/PROVAX
source venv311/bin/activate
python3 services/structure_ai/main_yolo.py
```

Watch for any errors in the terminal

---

## 🧪 Test Step-by-Step

### 1. Test API from Terminal
```bash
# Test health
curl http://localhost:8000/health

# Test prediction with sample image
curl -X POST http://localhost:8000/predict \
  -F "file=@data/real_datasets/coco_vehicles/val2017/000000435081.jpg"
```

**Expected:** JSON response with detections

---

### 2. Test from Browser Console

Open browser console (`F12`), paste:

```javascript
fetch('http://localhost:8000/health')
  .then(r => r.json())
  .then(d => console.log('✅ API working:', d))
  .catch(e => console.error('❌ API error:', e));
```

**Expected:** `✅ API working: {status: "healthy", ...}`

---

### 3. Test File Upload from Browser

```javascript
// Create test image
const canvas = document.createElement('canvas');
canvas.width = 100;
canvas.height = 100;
canvas.toBlob(async (blob) => {
    const formData = new FormData();
    formData.append('file', blob, 'test.png');
    
    try {
        const response = await fetch('http://localhost:8000/predict', {
            method: 'POST',
            body: formData
        });
        const data = await response.json();
        console.log('✅ Upload works:', data);
    } catch (e) {
        console.error('❌ Upload failed:', e);
    }
});
```

---

## 📋 Checklist

Before opening `web_interface.html`:

- [ ] API server is running (`./restart_api.sh`)
- [ ] Health endpoint responds (`curl http://localhost:8000/health`)
- [ ] Test page shows green checks (`test_api.html`)
- [ ] Browser console shows no CORS errors
- [ ] Firewall allows localhost connections

---

## 🚀 Complete Fresh Start

If nothing works, nuclear option:

```bash
cd /home/muhammad-fasih/Downloads/PROVAX

# 1. Kill everything
pkill -f main_yolo.py
pkill -f python3

# 2. Clean environment
deactivate 2>/dev/null
rm -rf venv311
python3 -m venv venv311
source venv311/bin/activate

# 3. Reinstall dependencies
pip install -U pip
pip install fastapi uvicorn python-multipart ultralytics opencv-python pillow

# 4. Start server
python3 services/structure_ai/main_yolo.py &
sleep 3

# 5. Test
curl http://localhost:8000/health

# 6. Open interface
xdg-open web_interface.html
```

---

## 💡 Understanding the Error

The error **"Failed to detect vehicles. Make sure the API server is running..."** means:

1. **Browser cannot reach the API** at `http://localhost:8000`
2. Possible reasons:
   - Server not running
   - Server crashed
   - Port blocked
   - CORS issue
   - Network/firewall issue

---

## ✅ Verification Commands

Run these to confirm everything is working:

```bash
# 1. Server running?
ps aux | grep main_yolo

# 2. Port listening?
ss -tlnp | grep 8000

# 3. Health check?
curl http://localhost:8000/health

# 4. Can predict?
curl -X POST http://localhost:8000/predict \
  -F "file=@data/real_datasets/coco_vehicles/val2017/000000435081.jpg" \
  | jq .

# All passing? Open web interface!
xdg-open web_interface.html
```

---

## 📞 Still Not Working?

1. **Check browser console** (`F12` → Console tab)
   - Look for red errors
   - Copy error message

2. **Check server logs**
   ```bash
   tail -50 api_server.log
   ```

3. **Use test page**
   ```bash
   xdg-open test_api.html
   ```
   - Shows exactly what's failing

4. **Try different browser**
   - Firefox vs Chrome vs Edge
   - Sometimes browser-specific issues

---

## 🎯 Expected Behavior

When working correctly:

1. **Start server:**
   ```
   INFO: Uvicorn running on http://0.0.0.0:8000
   ```

2. **Open web_interface.html:**
   - No error message at top
   - Console shows: `✅ API is running`

3. **Upload image:**
   - Shows preview
   - Click detect
   - Results appear in 2-5 seconds

---

## 🛠️ Files You Can Use

| File | Purpose |
|------|---------|
| `restart_api.sh` | Quick restart & verify |
| `test_api.html` | Diagnostic tests |
| `web_interface.html` | Main UI (updated with better errors) |

---

**TL;DR: Run `./restart_api.sh` then refresh your browser** 🚀
