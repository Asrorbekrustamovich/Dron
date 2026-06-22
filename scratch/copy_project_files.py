import shutil
import os

src_dir = r"c:\Users\Asror\OneDrive\Рабочий стол\Dron_project"
dst_dir = r"C:\Users\Asror\Dron_project"

files_to_copy = [
    r"app\build.gradle",
    r"app\src\main\AndroidManifest.xml",
    r"app\src\main\res\layout\activity_main.xml",
    r"app\src\main\java\com\dron\project\MainActivity.kt"
]

for rel_path in files_to_copy:
    src_file = os.path.join(src_dir, rel_path)
    dst_file = os.path.join(dst_dir, rel_path)
    
    # Ensure destination parent directories exist
    os.makedirs(os.path.dirname(dst_file), exist_ok=True)
    
    shutil.copy2(src_file, dst_file)

print("Copy completed successfully without unicode print issues!")
