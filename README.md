# DJI Mavic 3T Web Monitor Dashboard

This is a premium, dark-themed web dashboard designed to receive, catalog, and map real-time human detection events uploaded from the **DJI Mavic 3T Android Application**.

## Features

- **Leaflet Map Integration**: Places interactive glowing markers showing exactly where the drone detected a person. Clicking on markers shows a popup containing the captured image, coordinates, and timestamp.
- **Dynamic List**: Shows a list of detections sorted with the newest first, using glassmorphic card layouts.
- **Telemetry Display**: Displays telemetry details (Latitude, Longitude, Altitude) in a clean, high-readability monospace font.
- **Relative Times**: Updates timestamps dynamically (e.g., "Hozirgina", "1 daqiqa oldin").
- **Live Updating**: Polls the backend API every 3 seconds to fetch new records dynamically without reloading the web page.

---

## 🛠️ Setup & Running

### Step 1: Install Python Dependencies
Open your terminal (CMD or PowerShell) in this directory and install the requirements:
```powershell
pip install -r requirements.txt
```

### Step 2: Start the Web Server
Launch the Flask backend server:
```powershell
python app.py
```
*The server will start on port `5000` and will listen on all network interfaces (`0.0.0.0`), meaning devices in the same Wi-Fi network (like the DJI Remote Controller) can upload data to it.*

### Step 3: Access the Dashboard
1. Open your web browser on your computer.
2. Navigate to:
   ```text
   http://localhost:5000
   ```

### Step 4: Configure the Android Mobile App
1. Find your computer's local IP address (e.g., `172.15.38.93`).
2. Open the app on the DJI Remote Controller.
3. In the **Target Server API Endpoint** input field, enter:
   ```text
   http://<your_computer_ip>:5000/upload
   ```
   *(For example: `http://172.15.38.93:5000/upload`)*
4. Enable the **Detection Enabled** switch. Detections will now appear on your web map and card list in real-time!
