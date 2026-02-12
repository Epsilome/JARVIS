import os

ROOT_DIR = r"d:\JARVIS\src\assistant_app"

REPLACEMENTS = [
    # Config -> Core
    ("from assistant_app.config.settings", "from assistant_app.core.settings"),
    ("import assistant_app.config.settings", "import assistant_app.core.settings"),
    ("from assistant_app.config", "from assistant_app.core"),
    
    # Domain -> Models
    ("from assistant_app.domain", "from assistant_app.models"),
    ("import assistant_app.domain", "import assistant_app.models"),
    
    # DB -> Core
    ("from assistant_app.adapters.persistence.db", "from assistant_app.core.db"),
    ("import assistant_app.adapters.persistence.db", "import assistant_app.core.db"),
]

def patch_file(filepath):
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
        
        new_content = content
        for old, new in REPLACEMENTS:
            if old in new_content:
                new_content = new_content.replace(old, new)
        
        if new_content != content:
            print(f"Patching {filepath}...")
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(new_content)
    except Exception as e:
        print(f"Failed to patch {filepath}: {e}")

def main():
    print(f"Scanning {ROOT_DIR}...")
    for root, dirs, files in os.walk(ROOT_DIR):
        for file in files:
            if file.endswith(".py"):
                patch_file(os.path.join(root, file))
    print("Patching complete.")

if __name__ == "__main__":
    main()
