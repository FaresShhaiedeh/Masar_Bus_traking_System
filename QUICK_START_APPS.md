# 🚀 Quick Start Guide - Flutter Apps

## ✅ Prerequisites Configured
- Backend running on: `http://127.0.0.1:8000`
- Ngrok domain: `https://phenological-uncomplemented-jonie.ngrok-free.dev`
- Admin credentials: `admin` / `admin123`

## 📱 Running the Apps

### Driver App
1. Open VS Code in the Driver_APP-main folder (already opened)
2. Connect your device/emulator
3. Press F5 or click "Run and Debug"
4. Or run from terminal:
   ```bash
   cd "c:\Users\Fares\Desktop\edit26.12.2025-main\Driver_APP-main"
   flutter run
   ```

### User App
1. Open another VS Code window:
   ```bash
   code "c:\Users\Fares\Desktop\edit26.12.2025-main\user_app-main"
   ```
2. Connect your device/emulator
3. Press F5 or click "Run and Debug"
4. Or run from terminal:
   ```bash
   cd "c:\Users\Fares\Desktop\edit26.12.2025-main\user_app-main"
   flutter run
   ```

## 🔑 Testing Login

### Driver App Login
1. You need to create a driver account first via Django admin:
   - Go to: `https://phenological-uncomplemented-jonie.ngrok-free.dev/admin/`
   - Login with: `admin` / `admin123`
   - Go to "Drivers" → "Add Driver"
   - Create a driver with phone number and assign a bus
   - Create an access key for the driver in "Driver access keys"

2. In the Driver App:
   - Enter the phone number
   - Enter the access key
   - Select the bus
   - Login and start tracking

### User App
- No login required
- Opens directly to the map showing buses in real-time

## 🌐 Testing the System

1. **Start Backend**: Already running ✅
2. **Start Ngrok**: Point to `127.0.0.1:8000` ✅
3. **Run Driver App**: To simulate bus movement
4. **Run User App**: To see buses on the map

## 📊 Accessing the Dashboard

- URL: `https://phenological-uncomplemented-jonie.ngrok-free.dev/`
- Or locally: `http://127.0.0.1:8000/`
- Login: `admin` / `admin123`

## 🛠️ Useful Commands

### Add Sample Data
```bash
cd "c:\Users\Fares\Desktop\edit26.12.2025-main\Buses_BACK_END-main"
python add_lattakia_buses.py
```

### Check Database
```bash
python check_database.py
```

### Create Driver Token
```bash
python create_driver_token.py
```

### Monitor WebSocket
```bash
python monitor_websocket.py
```

## 🎯 Next Steps

1. Create drivers and buses via Django admin
2. Generate access keys for drivers
3. Test Driver app login and location tracking
4. Test User app to see real-time bus locations
5. Test WebSocket connectivity

Everything is configured and ready to go! 🚀
