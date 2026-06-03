import os
import uuid
import time
from datetime import datetime

from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from flask_cors import CORS
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv

# Load env variables
load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'skyscan-secret-key-1234')

# Database Config (SQLite)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{os.path.join(BASE_DIR, 'data', 'skyscan.db')}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
CORS(app)

app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, 'data'), exist_ok=True)

# ============================================================
# Models
# ============================================================
class Role(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)

class User(UserMixin, db.Model):
    id = db.Column(db.String(50), primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    role_id = db.Column(db.Integer, db.ForeignKey('role.id'), nullable=False)
    role = db.relationship('Role', backref=db.backref('users', lazy=True))

class Detection(db.Model):
    id = db.Column(db.String(100), primary_key=True)
    latitude = db.Column(db.Float, nullable=False, default=0.0)
    longitude = db.Column(db.Float, nullable=False, default=0.0)
    altitude = db.Column(db.Float, nullable=False, default=0.0)
    timestamp = db.Column(db.BigInteger, nullable=False)
    image_url = db.Column(db.String(255), nullable=False)

    @property
    def time_str(self):
        return datetime.fromtimestamp(self.timestamp / 1000).strftime('%Y-%m-%d %H:%M:%S')

    def to_dict(self):
        return {
            "id": self.id,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "altitude": self.altitude,
            "timestamp": self.timestamp,
            "time_str": self.time_str,
            "image_url": self.image_url
        }

# ============================================================
# Login Manager
# ============================================================
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = "Iltimos, ushbu sahifaga kirish uchun tizimga kiring."
login_manager.login_message_category = "danger"

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(user_id)

# Initialize Database and default users and roles
with app.app_context():
    db.create_all()
    
    # Create roles if they don't exist
    admin_role = Role.query.filter_by(name='admin').first()
    if not admin_role:
        admin_role = Role(name='admin')
        db.session.add(admin_role)
        
    employee_role = Role.query.filter_by(name='employee').first()
    if not employee_role:
        employee_role = Role(name='employee')
        db.session.add(employee_role)
        
    db.session.commit() # Commit roles so they get IDs

    # Create users
    if not User.query.filter_by(username='admin').first():
        admin = User(id='admin', username='admin', password='admin123', role=admin_role)
        db.session.add(admin)
    if not User.query.filter_by(username='xodim').first():
        xodim = User(id='xodim', username='xodim', password='xodim123', role=employee_role)
        db.session.add(xodim)
        
    db.session.commit()

# ============================================================
# Routes
# ============================================================

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        if user and user.password == password:
            login_user(user)
            return redirect(url_for('index'))
        else:
            flash("Noto'g'ri login yoki parol!")
            
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/admin', methods=['GET', 'POST'])
@login_required
def admin_panel():
    if current_user.role.name != 'admin':
        return "Sizda bu sahifaga kirish huquqi yo'q!", 403
        
    if request.method == 'POST':
        # Yangi xodim yaratish formasi bosilganda
        new_username = request.form.get('new_username')
        new_password = request.form.get('new_password')
        
        if new_username and new_password:
            existing_user = User.query.filter_by(username=new_username).first()
            if existing_user:
                flash(f"Xato: '{new_username}' degan login band!", "danger")
            else:
                employee_role = Role.query.filter_by(name='employee').first()
                new_user = User(
                    id=str(uuid.uuid4()),
                    username=new_username,
                    password=new_password,
                    role=employee_role
                )
                db.session.add(new_user)
                db.session.commit()
                flash(f"'{new_username}' nomli yangi xodim muvaffaqiyatli yaratildi!", "success")
        else:
            flash("Login yoki parol bo'sh bo'lishi mumkin emas!", "danger")
            
        return redirect(url_for('admin_panel'))
        
    detections = Detection.query.order_by(Detection.timestamp.desc()).all()
    detections_dict = [d.to_dict() for d in detections]
    
    # Barcha foydalanuvchilarni admin paneliga yuborish
    all_users = User.query.all()
    
    return render_template('admin.html', total_detections=len(detections), detections=detections_dict, users=all_users)

@app.route('/admin/delete_user/<user_id>', methods=['POST'])
@login_required
def delete_user(user_id):
    if current_user.role.name != 'admin':
        return jsonify({"status": "error", "message": "Ruxsat yo'q"}), 403
        
    if current_user.id == user_id:
        flash("O'zingizni o'chira olmaysiz!", "danger")
        return redirect(url_for('admin_panel'))
        
    user_to_delete = User.query.get(user_id)
    if user_to_delete:
        db.session.delete(user_to_delete)
        db.session.commit()
        flash(f"Foydalanuvchi '{user_to_delete.username}' o'chirildi!", "success")
    else:
        flash("Foydalanuvchi topilmadi!", "danger")
        
    return redirect(url_for('admin_panel'))

@app.route('/admin/edit_user/<user_id>', methods=['POST'])
@login_required
def edit_user(user_id):
    if current_user.role.name != 'admin':
        return jsonify({"status": "error", "message": "Ruxsat yo'q"}), 403
        
    user_to_edit = User.query.get(user_id)
    if user_to_edit:
        new_password = request.form.get('new_password')
        if new_password:
            user_to_edit.password = new_password
            db.session.commit()
            flash(f"Foydalanuvchi '{user_to_edit.username}' paroli yangilandi!", "success")
        else:
            flash("Parol bo'sh bo'lishi mumkin emas!", "danger")
    else:
        flash("Foydalanuvchi topilmadi!", "danger")
        
    return redirect(url_for('admin_panel'))

@app.route('/')
@login_required
def index():
    detections = Detection.query.order_by(Detection.timestamp.desc()).all()
    total_detections = len(detections)
    
    last_seen = "Hech kim"
    if total_detections > 0:
        latest = detections[0]
        last_seen = f"Lat: {latest.latitude:.4f}, Lon: {latest.longitude:.4f}"
        
    return render_template(
        'index.html',
        total_detections=total_detections,
        last_seen=last_seen
    )

@app.route('/upload', methods=['POST'])
def upload_detection():
    try:
        latitude = request.form.get('latitude', '0.0')
        longitude = request.form.get('longitude', '0.0')
        altitude = request.form.get('altitude', '0.0')
        timestamp = request.form.get('timestamp')
        
        if not timestamp:
            timestamp = str(int(time.time() * 1000))
            
        image_file = request.files.get('image')
        if not image_file:
            return jsonify({"status": "error", "message": "Rasm fayli yuklanmadi"}), 400
            
        filename = f"detection_{timestamp}_{uuid.uuid4().hex[:6]}.jpg"
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        image_file.save(filepath)
        
        new_det = Detection(
            id=str(uuid.uuid4()),
            latitude=float(latitude),
            longitude=float(longitude),
            altitude=float(altitude),
            timestamp=int(timestamp),
            image_url=f"/static/uploads/{filename}"
        )
        db.session.add(new_det)
        db.session.commit()
        
        return jsonify({
            "status": "success",
            "message": "Ma'lumotlar saqlandi",
            "detection": new_det.to_dict()
        }), 200
        
    except Exception as e:
        print(f"[Upload Error] Exception: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/detections')
@login_required
def get_detections_api():
    detections = Detection.query.order_by(Detection.timestamp.desc()).limit(100).all()
    return jsonify([d.to_dict() for d in detections])

@app.route('/api/clear', methods=['POST'])
@login_required
def clear_detections():
    if current_user.role.name != 'admin':
        return jsonify({"status": "error", "message": "Ruxsat yo'q"}), 403
    try:
        Detection.query.delete()
        db.session.commit()
        
        for filename in os.listdir(UPLOAD_FOLDER):
            file_path = os.path.join(UPLOAD_FOLDER, filename)
            if os.path.isfile(file_path):
                os.remove(file_path)
                
        return jsonify({"status": "success", "message": "Tarix va rasmlar tozalandi"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == '__main__':
    host = os.environ.get('HOST', '0.0.0.0')
    port = int(os.environ.get('PORT', 5000))
    app.run(host=host, port=port, debug=False)
