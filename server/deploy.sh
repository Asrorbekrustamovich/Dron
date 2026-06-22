#!/bin/bash
# ============================================
# SkyScan AI Server — Avtomatik O'rnatish
# Serverda ishga tushiring: bash deploy.sh
# ============================================

set -e

echo "=========================================="
echo "  SkyScan AI Server O'rnatish"
echo "=========================================="

# 1. System paketlarni yangilash
echo "[1/6] Tizim paketlari yangilanmoqda..."
sudo apt update
sudo apt install -y python3 python3-pip python3-venv nginx

# 2. Loyiha papkasini yaratish
echo "[2/6] Loyiha papkasi tayyorlanmoqda..."
APP_DIR="/var/www/skyscan"
sudo mkdir -p $APP_DIR
sudo cp -r ./* $APP_DIR/
sudo chown -R www-data:www-data $APP_DIR

# 3. Python virtual environment
echo "[3/6] Python virtual environment yaratilmoqda..."
cd $APP_DIR
sudo -u www-data python3 -m venv venv
sudo -u www-data $APP_DIR/venv/bin/pip install --upgrade pip
sudo -u www-data $APP_DIR/venv/bin/pip install -r requirements.txt

# 4. YOLOv8 modelni oldindan yuklab olish
echo "[4/6] YOLOv8 model yuklanmoqda (birinchi marta)..."
sudo -u www-data $APP_DIR/venv/bin/python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"

# 5. Systemd service o'rnatish
echo "[5/6] Systemd service o'rnatilmoqda..."
sudo cp $APP_DIR/skyscan.service /etc/systemd/system/skyscan.service
sudo systemctl daemon-reload
sudo systemctl enable skyscan
sudo systemctl start skyscan

# 6. Nginx sozlash
echo "[6/6] Nginx sozlanmoqda..."
sudo cp $APP_DIR/nginx_skyscan.conf /etc/nginx/sites-available/skyscan
sudo ln -sf /etc/nginx/sites-available/skyscan /etc/nginx/sites-enabled/skyscan
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl restart nginx

echo ""
echo "=========================================="
echo "  ✅ O'rnatish muvaffaqiyatli yakunlandi!"
echo "=========================================="
echo ""
echo "  Dashboard:  http://$(hostname -I | awk '{print $1}')"
echo "  API:        http://$(hostname -I | awk '{print $1}')/upload"
echo ""
echo "  Tekshirish: sudo systemctl status skyscan"
echo "  Loglar:     sudo journalctl -u skyscan -f"
echo ""
echo "  [DIQQAT] Tizimga kirish uchun admin yarating:"
echo "  sudo -u www-data $APP_DIR/venv/bin/python $APP_DIR/manage_users.py create admin"
echo "=========================================="
