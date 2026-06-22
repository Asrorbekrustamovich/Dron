"""
Bu MOCK server faqat Windows kompyuteringizda dashboard dizaynini ko'rish uchun mo'ljallangan.
Bunda YOLOv8 yo'q, lekin u xuddi AI ishlayotgandek simulyatsiya qiladi.

Haqiqiy serverda app.py ishlatiladi.
"""

import os
import time
from datetime import datetime
from io import BytesIO

from flask import Flask, request, jsonify, render_template, send_from_directory, Response
from PIL import Image

app = Flask(__name__)

UPLOAD_FOLDER = os.path.join('static', 'detections')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

latest_frame = {
    'image_bytes': None,
    'timestamp': 0,
    'latitude': 0.0,
    'longitude': 0.0,
    'altitude': 0.0,
    'persons_found': 0
}

detection_history = []
stats = {'total_frames': 0, 'total_detections': 0, 'start_time': time.time()}

@app.route('/upload', methods=['POST'])
def upload_frame():
    try:
        if 'image' not in request.files: return jsonify({'error': 'no image'}), 400
        
        image_bytes = request.files['image'].read()
        latest_frame['image_bytes'] = image_bytes
        latest_frame['latitude'] = float(request.form.get('latitude', 0))
        latest_frame['longitude'] = float(request.form.get('longitude', 0))
        latest_frame['altitude'] = float(request.form.get('altitude', 0))
        latest_frame['timestamp'] = int(time.time() * 1000)
        
        stats['total_frames'] += 1
        
        # MOCK DETECTION: har 5 kadrda "odam" aniqladik deb simulyatsiya qilamiz
        person_count = 1 if stats['total_frames'] % 5 == 0 else 0
        latest_frame['persons_found'] = person_count
        
        if person_count > 0:
            stats['total_detections'] += 1
            filename = f"det_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{stats['total_detections']}.jpg"
            filepath = os.path.join(UPLOAD_FOLDER, filename)
            
            with open(filepath, 'wb') as f:
                f.write(image_bytes)
                
            detection_history.insert(0, {
                'id': stats['total_detections'],
                'filename': filename,
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'latitude': latest_frame['latitude'],
                'longitude': latest_frame['longitude'],
                'altitude': latest_frame['altitude'],
                'person_count': person_count
            })
            
            return jsonify({'status': 'detected', 'persons': person_count}), 200
            
        return jsonify({'status': 'clear', 'persons': 0}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/latest')
def get_latest():
    return jsonify(latest_frame)

@app.route('/api/latest_frame')
def get_latest_frame():
    if latest_frame['image_bytes']:
        return Response(latest_frame['image_bytes'], mimetype='image/jpeg')
    return '', 204

@app.route('/api/detections')
def get_detections():
    return jsonify(detection_history[:50])

@app.route('/api/stats')
def get_stats():
    return jsonify({
        'total_frames': stats['total_frames'],
        'total_detections': stats['total_detections'],
        'uptime_seconds': int(time.time() - stats['start_time'])
    })

@app.route('/static/detections/<filename>')
def serve_detection(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route('/')
def dashboard():
    return render_template('index.html')

if __name__ == '__main__':
    print("MOCK Server ishga tushdi: http://localhost:5000")
    app.run(host='0.0.0.0', port=5000, debug=False)
