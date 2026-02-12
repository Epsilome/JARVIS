
import asyncio
import sys
import os

# Add src to path
sys.path.append(os.path.join(os.getcwd(), "src"))

from assistant_app.services.voice_command import process_voice_command, respond

# Mock respond to avoid actual TTS and printing to stdout
def mock_respond(text, is_command=False, is_error=False):
    print(f"RESPOND: {text} (Command={is_command}, Error={is_error})")

import assistant_app.services.voice_command
assistant_app.services.voice_command.respond = mock_respond

async def main():
    print("Testing Voice Command 'how are u'...")
    try:
        await process_voice_command("how are u")
        print("Success!")
    except Exception as e:
        print(f"CRASH: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
