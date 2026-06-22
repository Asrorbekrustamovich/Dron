"""
SkyScan AI Server — Dron kadrlarini qabul qilish, odamlarni aniqlash, 
baza bilan ishlash va avtorizatsiya.
"""

import os
import time
import json
import sqlite3
import threading
from datetime import datetime, timedelta
from io import BytesIO
from functools import wraps

from flask import Flask, request, jsonify, render_template, send_from_directory, Response, session, redirect, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from PIL import Image
try:
    from ultralytics import YOLO
except ImportError:
    YOLO = None
    print("[WARN] ultralytics (YOLO) o'rnatilmagan! AI ishlashi simulyatsiya qilinadi.")

app = Flask(__name__)
app.secret_key = 'skyscan-secret-key-change-in-production'  # Sessiya uchun maxfiy kalit

# ==================== KONFIGURATSIYA ====================
DETECTION_CONFIDENCE = 0.40
UPLOAD_FOLDER = os.path.join('static', 'detections')
DB_PATH = 'skyscan.db'
MAX_STORED_IMAGES = 500
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ==================== MA'LUMOTLAR BAZASI ====================
def get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Jadvallarni yaratish"""
    conn = get_db()
    c = conn.cursor()
    # Detections (Aniqlangan odamlar)
    c.execute('''CREATE TABLE IF NOT EXISTS detections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    filename TEXT,
                    timestamp TEXT,
                    latitude REAL,
                    longitude REAL,
                    altitude REAL,
                    person_count INTEGER
                )''')
    # Users (Foydalanuvchilar)
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE,
                    password_hash TEXT,
                    role TEXT
                )''')
    conn.commit()
    conn.close()

# Dastur ishga tushganda bazani tayyorlaymiz
init_db()

# ==================== YOLO MODEL ====================
print("[AI] YOLOv8n model yuklanmoqda...")
try:
    model = YOLO('yolov8n.pt')
    print("[AI] YOLOv8n model tayyor!")
except Exception as e:
    print(f"[ERROR] YOLOv8 model yuklanmadi: {e}")
    model = None

# ==================== GLOBAL STATE (RAM) ====================
# Oxirgi kadr doim RAM da turadi (tezkor live stream uchun)
latest_frame = {
    'image_bytes': None,
    'timestamp': 0,
    'latitude': 0.0,
    'longitude': 0.0,
    'altitude': 0.0,
    'persons_found': 0
}
stats = {'total_frames': 0, 'start_time': time.time()}


# ==================== AVTORIZATSIYA (LOGIN) ====================
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            # Agar API zapros bo'lsa JSON xato, HTML bo'lsa login page qaytaramiz
            if request.path.startswith('/api/'):
                return jsonify({'error': 'Unauthorized'}), 401
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        conn = get_db()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()
        
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            return redirect(url_for('dashboard'))
        else:
            return render_template('login.html', error='Login yoki parol xato!')
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# ==================== API ENDPOINTS ====================

@app.route('/upload', methods=['POST'])
def upload_frame():
    """Dron pultidan ma'lumot qabul qilish. BU YER PAROLSIZ (Ochiq)"""
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'Rasm topilmadi'}), 400
        
        image_file = request.files['image']
        latitude = float(request.form.get('latitude', 0))
        longitude = float(request.form.get('longitude', 0))
        altitude = float(request.form.get('altitude', 0))
        timestamp = int(request.form.get('timestamp', time.time() * 1000))
        
        image_bytes = image_file.read()
        
        stats['total_frames'] += 1
        person_count = 0
        
        # YOLO bilan aniqlash
        if model:
            image = Image.open(BytesIO(image_bytes))
            results = model(image, verbose=False, conf=DETECTION_CONFIDENCE)
            
            # Personlarni sanash
            for result in results:
                for box in result.boxes:
                    if int(box.cls[0]) == 0:  # 0 = person
                        person_count += 1
            
            # Agar odam bo'lsa, chizilgan rasmni tayyorlaymiz
            if person_count > 0:
                annotated = results[0].plot()
                save_image = Image.fromarray(annotated)
            else:
                save_image = image
        
        # Ramni yangilash
        latest_frame['image_bytes'] = image_bytes
        latest_frame['timestamp'] = timestamp
        latest_frame['latitude'] = latitude
        latest_frame['longitude'] = longitude
        latest_frame['altitude'] = altitude
        latest_frame['persons_found'] = person_count
        
        # Agar odam topilsa, bazaga saqlaymiz
        if person_count > 0:
            tashkent_time = datetime.utcnow() + timedelta(hours=5)
            filename = f"det_{tashkent_time.strftime('%Y%m%d_%H%M%S')}_{int(time.time())}.jpg"
            filepath = os.path.join(UPLOAD_FOLDER, filename)
            
            # Rasmni saqlash
            if model:
                save_image.save(filepath, 'JPEG', quality=85)
            else:
                # Agar YOLO bo'lmasa, aslini saqlaymiz
                with open(filepath, 'wb') as f:
                    f.write(image_bytes)
            
            # Bazaga yozish
            conn = get_db()
            conn.execute('''
                INSERT INTO detections (filename, timestamp, latitude, longitude, altitude, person_count)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (filename, tashkent_time.strftime('%Y-%m-%d %H:%M:%S'), latitude, longitude, altitude, person_count))
            conn.commit()
            conn.close()
            
            cleanup_old_images()
            print(f"[DETECTION] {person_count} odam! Lat={latitude}, Lon={longitude}")
            
            return jsonify({'status': 'detected', 'persons': person_count}), 200
            
        return jsonify({'status': 'clear', 'persons': 0}), 200
            
    except Exception as e:
        print(f"[ERROR] Upload xatosi: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/latest', methods=['GET'])
@login_required
def get_latest():
    return jsonify({
        'timestamp': latest_frame['timestamp'],
        'latitude': latest_frame['latitude'],
        'longitude': latest_frame['longitude'],
        'altitude': latest_frame['altitude'],
        'persons_found': latest_frame['persons_found'],
        'has_frame': latest_frame['image_bytes'] is not None
    })

@app.route('/api/latest_frame', methods=['GET'])
@login_required
def get_latest_frame():
    if latest_frame['image_bytes']:
        return Response(latest_frame['image_bytes'], mimetype='image/jpeg',
                        headers={'Cache-Control': 'no-cache, no-store'})
    return '', 204

@app.route('/api/detections', methods=['GET'])
@login_required
def get_detections():
    """Bazadan oxirgi 50 ta aniqlashni olish"""
    conn = get_db()
    rows = conn.execute('SELECT * FROM detections ORDER BY id DESC LIMIT 50').fetchall()
    conn.close()
    
    # SQLite Row larni dict ga o'tkazish
    detections = [dict(row) for row in rows]
    return jsonify(detections)

@app.route('/api/stats', methods=['GET'])
@login_required
def get_stats_api():
    conn = get_db()
    total_det = conn.execute('SELECT COUNT(*) FROM detections').fetchone()[0]
    conn.close()
    
    return jsonify({
        'total_frames': stats['total_frames'],
        'total_detections': total_det,
        'uptime_seconds': int(time.time() - stats['start_time'])
    })

@app.route('/static/detections/<filename>')
@login_required
def serve_detection_image(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route('/')
@login_required
def dashboard():
    return render_template('index.html', username=session.get('username'), role=session.get('role'))

@app.route('/admin')
@login_required
def admin_panel():
    if session.get('role') != 'admin':
        return redirect(url_for('dashboard'))
    
    conn = get_db()
    users = conn.execute('SELECT * FROM users').fetchall()
    conn.close()
    return render_template('admin.html', users=users, message=request.args.get('message'))

@app.route('/admin/add_user', methods=['POST'])
@login_required
def admin_add_user():
    if session.get('role') != 'admin':
        return redirect(url_for('dashboard'))
        
    username = request.form.get('username')
    password = request.form.get('password')
    role = request.form.get('role', 'staff')
    
    conn = get_db()
    if conn.execute('SELECT id FROM users WHERE username = ?', (username,)).fetchone():
        msg = f"Xato: {username} band!"
    else:
        conn.execute('INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)',
                     (username, generate_password_hash(password), role))
        conn.commit()
        msg = f"Foydalanuvchi {username} qo'shildi!"
    conn.close()
    return redirect(url_for('admin_panel', message=msg))

@app.route('/admin/delete_user/<int:user_id>', methods=['POST'])
@login_required
def admin_delete_user(user_id):
    if session.get('role') != 'admin':
        return redirect(url_for('dashboard'))
        
    conn = get_db()
    conn.execute('DELETE FROM users WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_panel', message="Foydalanuvchi o'chirildi!"))

def cleanup_old_images():
    try:
        files = sorted(
            [f for f in os.listdir(UPLOAD_FOLDER) if f.endswith('.jpg')],
            key=lambda x: os.path.getmtime(os.path.join(UPLOAD_FOLDER, x))
        )
        # Agar rasm fayllari o'chirilsa, bazadan ham tozalash tavsiya etiladi (hozircha faqat rasmlar)
        while len(files) > MAX_STORED_IMAGES:
            oldest = files.pop(0)
            os.remove(os.path.join(UPLOAD_FOLDER, oldest))
            # Bazadan o'chirish
            conn = get_db()
            conn.execute('DELETE FROM detections WHERE filename = ?', (oldest,))
            conn.commit()
            conn.close()
    except Exception as e:
        print(f"[WARN] Cleanup error: {e}")

if __name__ == '__main__':
    print("=" * 50)
    print("  SkyScan AI Server (Auth + DB)")
    print("=" * 50)
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
