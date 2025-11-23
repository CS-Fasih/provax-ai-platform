# 🌐 PROVAX Web Interface - Quick Start

## ✅ Setup Complete!

Your web interface is ready to use!

---

## 🚀 How to Use

### Step 1: Start the API Server

```bash
cd /home/muhammad-fasih/Downloads/PROVAX
source venv311/bin/activate
python3 services/structure_ai/main_yolo.py
```

**Leave this terminal running!** You should see:
```
INFO: Uvicorn running on http://0.0.0.0:8000
```

---

### Step 2: Open Web Interface

**Option A: Double-click the file**
- Navigate to: `/home/muhammad-fasih/Downloads/PROVAX/`
- Double-click `web_interface.html`

**Option B: Command line**
```bash
xdg-open /home/muhammad-fasih/Downloads/PROVAX/web_interface.html
```

**Option C: Manual**
- Open your web browser (Chrome, Firefox, etc.)
- Press `Ctrl+O` to open file
- Navigate to `/home/muhammad-fasih/Downloads/PROVAX/web_interface.html`

---

## 📸 Using the Interface

1. **Upload Image**
   - Click "Choose Image" or drag & drop a vehicle photo
   - Supported formats: JPG, PNG, JPEG

2. **Detect Vehicles**
   - Preview will appear
   - Click "🔍 Detect Vehicles" button
   - Wait for analysis (2-5 seconds)

3. **View Results**
   - See detected vehicles with confidence scores
   - View statistics (count, average confidence, processing time)
   - Color-coded confidence:
     - 🟢 Green: >70% (High)
     - 🟡 Yellow: 30-70% (Medium)
     - 🔴 Red: <30% (Low)

4. **Detect Another**
   - Click "↻ Detect Another Image"
   - Upload new image

---

## 🎨 Features

✅ **Drag & Drop** - Easy image upload  
✅ **Live Preview** - See your image before detection  
✅ **Real-time Detection** - Instant results  
✅ **Detailed Stats** - Count, confidence, processing time  
✅ **Beautiful UI** - Modern, responsive design  
✅ **Multiple Vehicles** - Detects all vehicles in one image  

---

## 🔧 Troubleshooting

### "API server not running" Error

**Solution:**
```bash
# Terminal 1 - Start API
cd /home/muhammad-fasih/Downloads/PROVAX
source venv311/bin/activate
python3 services/structure_ai/main_yolo.py
```

Keep this terminal open while using the web interface.

---

### Low Confidence / No Detections

This is normal! Your model needs more training:
- Current accuracy: ~35%
- Retrain with more images (1000+)
- See `HOW_TO_USE_MODEL.md` for improvement tips

---

### CORS Errors in Browser Console

Already fixed! The API includes CORS headers for browser access.

---

## 🌐 Access from Other Devices

### Use on Phone/Tablet (Same Network)

1. Find your computer's IP address:
```bash
hostname -I | awk '{print $1}'
```

2. Edit `web_interface.html` line 409:
```javascript
const API_URL = 'http://YOUR_IP_ADDRESS:8000';
```

3. Open on phone: `http://YOUR_IP_ADDRESS:8000/web_interface.html`

---

## 📊 Quick Test

Test with sample images:
```bash
# Copy a test image to Desktop for easy access
cp data/real_datasets/coco_vehicles/val2017/000000435081.jpg ~/Desktop/test_vehicle.jpg
```

Then upload `~/Desktop/test_vehicle.jpg` through the web interface!

---

## 🎯 Expected Results

**For the sample image (000000435081.jpg):**
- Detection: 2 vehicles (truck, motorcycle)
- Confidence: 11-36% (low, but working!)
- Processing: 200-500ms

---

## ⚡ Performance Tips

- **Faster processing:** Use smaller images (resize to 640x640)
- **Better accuracy:** Retrain model with more data
- **Multiple images:** Upload and test one at a time

---

## 🛠️ Advanced: Deploy Online

### Option 1: ngrok (Free, Easy)

```bash
# Install ngrok
sudo snap install ngrok

# Expose local server
ngrok http 8000
```

You'll get a public URL like: `https://abc123.ngrok.io`
- Update `API_URL` in `web_interface.html`
- Share the URL with anyone!

### Option 2: Deploy to Cloud

Deploy both files to:
- **Netlify** (web_interface.html)
- **Railway/Render** (API server)

See `DEPLOYMENT_GUIDE.md` for details.

---

## 📁 Files Created

1. **web_interface.html** - Beautiful web UI
2. **services/structure_ai/main_yolo.py** - API server (CORS enabled)
3. **START_WEB_INTERFACE.md** - This guide

---

## 🎉 You're All Set!

**Quick Start:**
```bash
# Terminal 1
cd /home/muhammad-fasih/Downloads/PROVAX
source venv311/bin/activate
python3 services/structure_ai/main_yolo.py

# Terminal 2 (or just double-click the file)
xdg-open web_interface.html
```

**Then:**
1. Open the HTML file in your browser
2. Upload a vehicle image
3. Click "Detect Vehicles"
4. View results!

---

## 📞 Need Help?

- **API not starting?** Check if port 8000 is free: `lsof -i :8000`
- **No detections?** Model needs more training (normal for 500-image dataset)
- **Browser errors?** Check browser console (F12) for details

Enjoy your PROVAX web interface! 🚗✨
