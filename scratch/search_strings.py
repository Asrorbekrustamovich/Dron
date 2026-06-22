import os

def search_text_in_dir(directory, search_text):
    for root, dirs, files in os.walk(directory):
        for file in files:
            if file.endswith('.kt') or file.endswith('.java') or file.endswith('.xml'):
                path = os.path.join(root, file)
                try:
                    with open(path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        if search_text in content:
                            print(f"Found in {path}")
                except Exception as e:
                    pass

search_text_in_dir(r"C:\Users\Asror\Dron_project\app\src\main", "Using Phone Camera")
