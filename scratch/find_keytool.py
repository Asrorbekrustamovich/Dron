import os

def find_keytool():
    possible_paths = [
        r"C:\Program Files\Android\Android Studio\jbr\bin\keytool.exe",
        r"C:\Program Files\Android\Android Studio\jre\bin\keytool.exe",
        r"C:\Program Files\Android\Android Studio\jdk\bin\keytool.exe",
    ]
    for path in possible_paths:
        if os.path.exists(path):
            return path
            
    # Try searching AppData or general directories
    for root, dirs, files in os.walk(r"C:\Program Files\Android"):
        if "keytool.exe" in files:
            return os.path.join(root, "keytool.exe")
            
    return None

keytool_path = find_keytool()
print(f"KEYTOOL_PATH: {keytool_path}")
