
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), 'src')))

from assistant_app.controllers.api_server import _read_env_file

print("Checking .env loading...")
env_dict, path = _read_env_file()
print(f"Path: {path}")
print(f"File Exists: {os.path.exists(path)}")
print(f"Keys Found: {list(env_dict.keys())}")

TMDB = env_dict.get('TMDB_API_KEY')
print(f"TMDB Key Present: {bool(TMDB)}")
