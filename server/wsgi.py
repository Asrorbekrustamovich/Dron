"""
WSGI entry point for production deployment.
Gunicorn ishga tushirish uchun:
    gunicorn wsgi:app --bind 0.0.0.0:5000 --workers 2 --timeout 120
"""
from app import app

if __name__ == '__main__':
    app.run()
