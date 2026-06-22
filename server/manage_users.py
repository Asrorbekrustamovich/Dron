import sys
import sqlite3
from werkzeug.security import generate_password_hash

DB_PATH = 'skyscan.db'

def get_db():
    return sqlite3.connect(DB_PATH)

def init_db_if_needed():
    conn = get_db()
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE,
                    password_hash TEXT,
                    role TEXT
                )''')
    conn.commit()
    conn.close()

def create_user(username, password, role='admin'):
    init_db_if_needed()
    conn = get_db()
    c = conn.cursor()
    
    # Check if user exists
    user = c.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
    if user:
        print(f"Xato: '{username}' nomli foydalanuvchi allaqachon mavjud!")
        return
        
    password_hash = generate_password_hash(password)
    try:
        c.execute('INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)', 
                  (username, password_hash, role))
        conn.commit()
        print(f"✅ Foydalanuvchi '{username}' (Rol: {role}) muvaffaqiyatli yaratildi!")
    except Exception as e:
        print(f"Xato yuz berdi: {e}")
    finally:
        conn.close()

def list_users():
    init_db_if_needed()
    conn = get_db()
    c = conn.cursor()
    users = c.execute('SELECT id, username, role FROM users').fetchall()
    
    print("\n--- Foydalanuvchilar ---")
    print(f"{'ID':<5} | {'Username':<15} | {'Role':<10}")
    print("-" * 35)
    for u in users:
        print(f"{u[0]:<5} | {u[1]:<15} | {u[2]:<10}")
    print("-" * 35)
    print(f"Jami: {len(users)} ta foydalanuvchi.\n")
    conn.close()

def delete_user(username):
    conn = get_db()
    c = conn.cursor()
    c.execute('DELETE FROM users WHERE username = ?', (username,))
    if c.rowcount > 0:
        conn.commit()
        print(f"✅ '{username}' muvaffaqiyatli o'chirildi.")
    else:
        print(f"Xato: '{username}' topilmadi.")
    conn.close()

def main():
    if len(sys.argv) < 2:
        print("Foydalanish:")
        print("  python manage_users.py create <username>  # Yangi admin yaratish")
        print("  python manage_users.py list               # Ro'yxatni ko'rish")
        print("  python manage_users.py delete <username>  # O'chirish")
        return

    action = sys.argv[1].lower()

    if action == 'create':
        if len(sys.argv) < 3:
            print("Xato: username ko'rsatilmadi. (Masalan: python manage_users.py create admin)")
            return
        username = sys.argv[2]
        import getpass
        password = getpass.getpass(f"'{username}' uchun parol kiriting: ")
        password_confirm = getpass.getpass("Parolni takrorlang: ")
        
        if password != password_confirm:
            print("Xato: Parollar mos kelmadi!")
            return
            
        create_user(username, password, 'admin')

    elif action == 'list':
        list_users()

    elif action == 'delete':
        if len(sys.argv) < 3:
            print("Xato: username ko'rsatilmadi.")
            return
        username = sys.argv[2]
        delete_user(username)
    else:
        print("Noto'g'ri buyruq.")

if __name__ == '__main__':
    main()
