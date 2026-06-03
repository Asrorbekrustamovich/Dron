from app import app, db, User, Role
import uuid

def create_superuser(username, password):
    with app.app_context():
        # Admin rolini topish
        admin_role = Role.query.filter_by(name='admin').first()
        if not admin_role:
            print("Xato: Baza hali to'liq ishga tushmagan. Avval 'python app.py' ni bir marta yurgizib yuboring.")
            return

        # Foydalanuvchi bor-yo'qligini tekshirish
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            print(f"Xato: '{username}' degan login band!")
            return

        # Yangi admin yaratish
        new_admin = User(
            id=str(uuid.uuid4()),
            username=username,
            password=password,
            role=admin_role
        )
        db.session.add(new_admin)
        db.session.commit()
        
        print(f"Muvaffaqiyatli! '{username}' nomli yangi Superuser (Admin) yaratildi!")

if __name__ == "__main__":
    print("=== Superuser Yaratish ===")
    new_username = input("Yangi admin logini (masalan: asror_admin): ")
    new_password = input("Yangi admin paroli: ")
    
    if new_username and new_password:
        create_superuser(new_username, new_password)
    else:
        print("Login yoki parol bo'sh bo'lishi mumkin emas!")
