
import sys
import os

# Add src to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), 'src')))

print("Testing imports...")
try:
    from assistant_app.core.settings import settings
    print(f"Settings loaded. DB URL: {settings.DATABASE_URL or 'Missing'}")
    
    from assistant_app.core.db import get_db_session
    print("DB imported.")

    from assistant_app.services.movies import search_movies
    print("Movies service imported.")

    from assistant_app.services.voice_command import process_voice_command
    print("Voice command imported.")

    from assistant_app.controllers.api_server import app
    print("API Server imported.")

except Exception as e:
    print(f"Import Error: {e}")
    import traceback
    traceback.print_exc()
