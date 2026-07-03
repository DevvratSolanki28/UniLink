# 🌐 Share UniLink with Your Friends

This guide explains how to share your UniLink website with friends locally (same WiFi network) or publicly on the internet.

---

## 🏠 Option 1: Share on Local Network (Same WiFi)

This is the easiest way to share with friends on the same WiFi network!

### Step 1: Find Your Computer's IP Address

**On Windows:**
1. Open PowerShell (right-click and select "Run as Administrator")
2. Type: `ipconfig`
3. Look for "IPv4 Address" under your active connection
4. It will look like: `192.168.x.x` or `10.0.x.x`

**Example Output:**
```
Ethernet adapter Ethernet:
   IPv4 Address  . . . . . . . . . . . : 192.168.1.100
```

### Step 2: Start Your App

Make sure your UniLink app is running:

```bash
python run.py
```

It will show something like:
```
⚠️  Port 5000 unavailable, starting on port 52623
```

### Step 3: Share the URL with Friends

Tell your friends to open this URL in their browser:

```
http://192.168.1.100:5000
```

(Replace `192.168.1.100` with your actual IPv4 address and `5000` with the port shown in the terminal)

### Step 4: Demo Login

Your friends can immediately login with demo accounts:

| Username  | Password    |
|-----------|-------------|
| alice     | Alice123    |
| bob       | Bob123      |
| charlie   | Charlie123  |
| diana     | Diana123    |

**No email verification required!** They can start exploring right away.

---

## 🔧 Option 2: Allow External Network Connections

By default, the app only accepts connections from your computer (`localhost`). To allow connections from other devices, you need to modify the startup.

### Method A: Modify run.py (Permanent)

Edit `run.py` and change this line:

```python
socketio.run(app, host='0.0.0.0', port=port, debug=debug)
```

The `host='0.0.0.0'` already allows external connections! Just make sure it says that.

### Method B: Quick Test without Modifying

If unsure, verify the current `run.py` is set to:

```python
socketio.run(app, host='0.0.0.0', port=port, debug=debug)
```

This is already configured to accept connections from any network interface.

---

## 🌍 Option 3: Share Publicly on the Internet

For sharing with friends outside your WiFi network, you need to expose your app to the internet.

### Prerequisites
- A public IP address (you get this from your ISP automatically)
- Port forwarding configured on your router
- A domain name (optional but recommended)

### Step 1: Enable Port Forwarding

1. Log into your router's admin panel (usually 192.168.1.1)
2. Find "Port Forwarding" settings
3. Forward external port 80 (or 8080) to your computer's port 5000
4. Save settings

### Step 2: Find Your Public IP

Visit [ipify.org](https://www.ipify.org/) or [whatismyipaddress.com](https://whatismyipaddress.com)

It will show your public IP like: `203.0.113.42`

### Step 3: Share the Public URL

```
http://203.0.113.42
```

or if using a custom port:

```
http://203.0.113.42:8080
```

### ⚠️ Security Note for Public Deployment

**DO NOT deploy to the internet without:**
1. Setting `FLASK_ENV=production`
2. Configuring HTTPS/SSL certificates
3. Setting a strong `SECRET_KEY`
4. Configuring proper email SMTP
5. Enabling rate limiting
6. Using a production WSGI server (Gunicorn)

For local testing only, the above simple setup is fine.

---

## 🚀 Option 4: Use Cloud Hosting (Easiest for Public)

For the best experience sharing publicly, use free or paid cloud hosting:

### Free Options:
- **Heroku** (free tier available)
- **Railway** (free credits)
- **Render.com** (free tier)
- **Fly.io** (free tier)
- **Replit** (browser-based)

### Basic Heroku Deployment:

1. **Install Heroku CLI** from [heroku.com](https://www.heroku.com/home)

2. **Create Procfile** in your project root:
   ```
   web: gunicorn "app:create_app('production')"
   ```

3. **Install gunicorn**:
   ```bash
   pip install gunicorn
   pip freeze > requirements.txt
   ```

4. **Deploy**:
   ```bash
   heroku login
   heroku create your-app-name
   git push heroku main
   ```

5. **Share URL**:
   ```
   https://your-app-name.herokuapp.com
   ```

---

## 📋 Quick Reference: Network Setup Checklist

- ✅ Computer's IP address: `192.168.x.x`
- ✅ App running: `python run.py`
- ✅ Port number (default: 5000)
- ✅ Full URL: `http://YOUR-IP:PORT`
- ✅ Share with friends
- ✅ Friends login with demo accounts

---

## 🐛 Troubleshooting

### Friends can't connect

**Check 1:** Are you on the same WiFi?
```bash
# On your computer
ping 192.168.1.x  # Replace with friend's IP - should get response
```

**Check 2:** Is the app running?
```bash
# Terminal should show the app listening on port 5000
python run.py
```

**Check 3:** Is the firewall blocking connections?
- **Windows**: Open Windows Defender Firewall → Allow app through firewall
- Add `python.exe` to allowed apps

**Check 4:** Wrong IP or port?
- Double-check IP address with `ipconfig`
- Check port in terminal output
- Try: `http://192.168.1.100:5000` (not `localhost:5000`)

### Connection times out

- Firewall is blocking → Disable or add exception
- Wrong IP address → Verify with `ipconfig`
- Device not on same WiFi → Connect to same WiFi network

### "Connection refused" error

- App is not running → Start with `python run.py`
- Wrong port number → Check terminal output
- Firewall blocking → See above

---

## 💡 Tips for Better Sharing Experience

1. **Create a Document**: Share setup instructions with your friends
2. **Test Before Sharing**: Try connecting from another device yourself
3. **Stay Running**: Keep the app running while friends are using it
4. **Use Long Passwords**: For public sharing, use strong passwords
5. **Backup Data**: Regularly export important data
6. **Announce the URL**: Share in a group chat or Discord

---

## 📱 Accessing from Different Devices

### From Another Computer on WiFi
```
http://192.168.1.100:5000
```

### From a Phone on Same WiFi
1. Find your computer's IP: `ipconfig`
2. Open browser on phone
3. Type: `http://192.168.1.100:5000`
4. Bookmark it for easy access!

### Voice Chat from a Phone

Phone browsers require a secure context before they allow microphone access. Plain `http://192.168.x.x:5000` can load the site, but voice calls will fail because the browser blocks `getUserMedia`.

For local phone testing, start the app with HTTPS:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
$env:USE_HTTPS = "1"
.\venv\Scripts\python.exe run.py
```

Then open the HTTPS phone URL printed by the server, for example:

```text
https://192.168.1.100:5000
```

Your phone will show a certificate warning because this is a local development certificate. Continue only for local testing on your own WiFi network. For friends outside your WiFi, use real HTTPS hosting or an HTTPS tunnel.

### From Tablet
Same as phone above!

### From Outside Network (Public)
You need Option 3 or Option 4 (port forwarding or cloud hosting)

---

## 🎯 Recommended Setup for Friends

**For Local Friends (Same WiFi):**
→ Use **Option 1** (Local Network)
- Easiest to set up
- No security concerns for local testing
- Works instantly

**For Remote Friends:**
→ Use **Option 4** (Cloud Hosting)
- Most reliable
- Better performance
- Automatic SSL/HTTPS
- Easy sharing

---

## 📞 Need Help?

If your friends have issues:

1. Check they're on the same WiFi network
2. Verify your computer's IP address
3. Make sure the app is running
4. Check Windows firewall settings
5. Try restarting the app
6. Check the terminal for error messages

---

## 🎉 Great! Friends Can Now Access Your Website

Share the URL with your friends and they can immediately:

- ✅ Create accounts
- ✅ Login with demo accounts
- ✅ Explore communities
- ✅ Post and comment
- ✅ Chat in real-time
- ✅ Join communities

Happy sharing! 🚀


