from app import app, db, User, Role
import uuid

def create_employee(username, password):
    with app.app_context():
        # Xodim (employee) rolini topish
        employee_role = Role.query.filter_by(name='employee').first()
        if not employee_role:
            print("Xato: Baza hali to'liq ishga tushmagan. Avval 'python app.py' ni bir marta yurgizib yuboring.")
            return

        # Foydalanuvchi bor-yo'qligini tekshirish
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            print(f"Xato: '{username}' degan login band!")
            return

        # Yangi xodim yaratish
        new_employee = User(
            id=str(uuid.uuid4()),
            username=username,
            password=password,
            role=employee_role
        )
        db.session.add(new_employee)
        db.session.commit()
        
        print(f"Muvaffaqiyatli! '{username}' nomli yangi Oddiy Xodim yaratildi!")

if __name__ == "__main__":
    print("=== Oddiy Xodim Yaratish ===")
    new_username = input("Yangi xodim logini (masalan: xodim_ali): ")
    new_password = input("Yangi xodim paroli: ")
    
    if new_username and new_password:
        create_employee(new_username, new_password)
    else:
        print("Login yoki parol bo'sh bo'lishi mumkin emas!")
