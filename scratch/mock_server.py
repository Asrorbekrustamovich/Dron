import os
import sys
import time

PORT = 5000
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "received_images")
os.makedirs(UPLOAD_DIR, exist_ok=True)

print("=" * 60)
print("      DJI MAVIC 3T DETECTOR - MOCK TEST SERVER")
print("=" * 60)
print(f"Images will be saved to: {UPLOAD_DIR}\n")

# Try to use Flask if installed, otherwise fall back to Python's built-in http.server
try:
    from flask import Flask, request, jsonify
    
    app = Flask(__name__)
    
    @app.route('/upload', methods=['POST'])
    def upload_detection():
        try:
            # Extract metadata
            latitude = request.form.get('latitude', 'Unknown')
            longitude = request.form.get('longitude', 'Unknown')
            altitude = request.form.get('altitude', 'Unknown')
            timestamp = request.form.get('timestamp', str(int(time.time() * 1000)))
            
            # Extract image file
            image_file = request.files.get('image')
            
            print("-" * 50)
            print(f"[Detection Event Received] {time.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"  Latitude : {latitude}")
            print(f"  Longitude: {longitude}")
            print(f"  Altitude : {altitude} meters")
            print(f"  Timestamp: {timestamp}")
            
            if image_file:
                filename = f"detection_{timestamp}_{latitude}_{longitude}.jpg".replace("/", "_")
                save_path = os.path.join(UPLOAD_DIR, filename)
                image_file.save(save_path)
                print(f"  Rasm saqlandi: {filename}")
            else:
                print("  Rasm kelmadi (No image file uploaded).")
            print("-" * 50)
            
            return jsonify({
                "status": "success",
                "message": "Detection received successfully by Flask mock server",
                "saved_image": filename if image_file else None
            }), 200
            
        except Exception as e:
            print(f"Xatolik: {e}")
            return jsonify({"status": "error", "message": str(e)}), 500

    if __name__ == '__main__':
        print(f"Flask yordamida server ishga tushmoqda. Port: {PORT}")
        print("API manzili (App uchun): http://<kompyuter_ip_adresi>:5000/upload\n")
        app.run(host='0.0.0.0', port=PORT, debug=False)

except ImportError:
    # Fallback to python's built-in http.server
    print("[Info] Flask topilmadi. Python ichki 'http.server' moduli ishlatilmoqda.")
    print("Maslahat: Keyingi safar 'pip install flask' qilsangiz qulayroq bo'ladi.\n")
    
    from http.server import HTTPServer, BaseHTTPRequestHandler
    from email.parser import BytesParser
    
    class CustomHTTPRequestHandler(BaseHTTPRequestHandler):
        def do_POST(self):
            if self.path != '/upload':
                self.send_response(404)
                self.end_headers()
                return

            try:
                # Read content length
                content_length = int(self.headers.get('Content-Length', 0))
                if content_length == 0:
                    self.send_response(400)
                    self.end_headers()
                    self.wfile.write(b"Empty body")
                    return

                # Read raw post body bytes
                body_bytes = self.rfile.read(content_length)
                
                # Construct email Message to parse multipart format easily
                # Prepend dummy headers to use BytesParser
                msg_headers = f"Content-Type: {self.headers['Content-Type']}\r\n\r\n".encode('utf-8')
                msg = BytesParser().parsebytes(msg_headers + body_bytes)
                
                # Initialize variables
                latitude = "Unknown"
                longitude = "Unknown"
                altitude = "Unknown"
                timestamp = str(int(time.time() * 1000))
                image_data = None
                
                # Iterate parts
                if msg.is_multipart():
                    for part in msg.get_payload():
                        name = part.get_param('name', header='content-disposition')
                        filename = part.get_filename()
                        
                        if name == 'latitude':
                            latitude = part.get_payload(decode=True).decode('utf-8').strip()
                        elif name == 'longitude':
                            longitude = part.get_payload(decode=True).decode('utf-8').strip()
                        elif name == 'altitude':
                            altitude = part.get_payload(decode=True).decode('utf-8').strip()
                        elif name == 'timestamp':
                            timestamp = part.get_payload(decode=True).decode('utf-8').strip()
                        elif name == 'image' or filename:
                            image_data = part.get_payload(decode=True)

                print("-" * 50)
                print(f"[Detection Event Received] {time.strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"  Latitude : {latitude}")
                print(f"  Longitude: {longitude}")
                print(f"  Altitude : {altitude} meters")
                print(f"  Timestamp: {timestamp}")
                
                saved_filename = ""
                if image_data:
                    saved_filename = f"detection_{timestamp}_{latitude}_{longitude}.jpg".replace("/", "_")
                    save_path = os.path.join(UPLOAD_DIR, saved_filename)
                    with open(save_path, "wb") as f:
                        f.write(image_data)
                    print(f"  Rasm saqlandi: {saved_filename}")
                else:
                    print("  Rasm kelmadi.")
                print("-" * 50)
                
                # Send JSON response
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                
                response_json = f'{{"status":"success","message":"Detection received by built-in http.server","saved_image":"{saved_filename}"}}'
                self.wfile.write(response_json.encode('utf-8'))
                
            except Exception as e:
                print(f"Xatolik: {e}")
                self.send_response(500)
                self.end_headers()
                self.wfile.write(str(e).encode('utf-8'))

    server_address = ('0.0.0.0', PORT)
    httpd = HTTPServer(server_address, CustomHTTPRequestHandler)
    print(f"Python http.server ishlamoqda. Port: {PORT}")
    print("API manzili (App uchun): http://<kompyuter_ip_adresi>:5000/upload\n")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServer to'xtatildi.")
        sys.exit(0)
