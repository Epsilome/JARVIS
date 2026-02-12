import re
import typer
import httpx
import logging
import asyncio
from typing import Optional

from assistant_app.services.reminders import add_once, list_jobs, add_daily, cancel_prefix
from assistant_app.adapters.nlu.time_parse import parse_when
from assistant_app.services.prayer import get_today_timings
from assistant_app.services.movies_seen import all_seen
from assistant_app.core.settings import settings
from assistant_app.adapters.nlu.tts_kokoro import speak
from assistant_app.adapters.nlu.ollama_adapter import ask_ollama
# Optional UI hook
try:
    from assistant_app.interfaces.gui.state import state
except ImportError:
    state = None

logger = logging.getLogger(__name__)

def respond(text: str, is_command: bool = False, is_error: bool = False) -> None:
    """
    Standard function to print to CLI, update GUI state, and speak via TTS.
    Wraps text in [GUI:ASSISTANT:...] for legacy GUI parsing if needed.
    """
    # 1. CLI / Legacy GUI Protocol
    safe_text = text.replace('\n', '\\n')
    print(f"[GUI:ASSISTANT:{safe_text}]", flush=True)

    if is_command:
        print("[GUI:STATS:CMD:+1]", flush=True)
    if is_error:
        print("[GUI:STATS:ERR:+1]", flush=True)

    # 2. Typer Echo
    typer.echo(f"🤖 {text}")
    
    # 3. Update GUI State directly
    if state:
        state.add_message("assistant", text)
        state.add_log(f"Response: {text[:30]}...")
        
    # 4. Speak
    # Speak is safe to call sync as it internally queues or we might want to offload it?
    # User said: "offload generation to separate thread".
    # We'll assume speak() does that or we wrap it here?
    # For now, keep as is, we'll fix tts_kokoro.py separately.
    speak(text)

# --- Command Handlers ---

async def _handle_stop(text: str) -> bool:
    """Checks for stop commands. Returns True if handled (raises Exit)."""
    if text in ["stop", "exit", "quit", "shut down", "terminate", "goodbye", "bye"]:
        respond("Goodbye.")
        raise typer.Exit()
    return False

async def _handle_weather(text: str) -> bool:
    """Checks and handles weather requests."""
    if not any(k in text for k in ["weather", "temperature", "how hot"]):
        return False
        
    from assistant_app.services.weather_service import get_weather
    city = settings.DEFAULT_CITY or "Casablanca"
    country = settings.DEFAULT_COUNTRY or "MA"
    
    # Simple heuristic for "weather in [City]"
    words = text.split()
    if "in" in words:
        try:
            idx = words.index("in")
            if idx < len(words) - 1:
                city = words[idx+1].capitalize()
        except IndexError:
            pass
            
    try:
        w = await get_weather(city, country)
        respond(f"Currently in {w['city']}, it is {w['temp']} degrees Celsius with {w['description']}. Humidity is {w['humidity']}%.")
    except Exception as e:
        logger.error(f"Weather error: {e}")
        respond("I couldn't fetch the weather information.", is_error=True)
    return True

async def _handle_jokes(text: str) -> bool:
    """Checks and handles joke requests."""
    if not ("joke" in text or "funny" in text):
        return False

    try:
        # Dynamic filter based on keywords
        unfiltered_keywords = ["dark", "nsfw", "dirty", "adult", "offensive", "edgy"]
        wants_unfiltered = any(kw in text for kw in unfiltered_keywords)
        
        if wants_unfiltered:
            url = "https://v2.jokeapi.dev/joke/Dark?type=single"
        else:
            url = "https://v2.jokeapi.dev/joke/Any?blacklistFlags=nsfw,religious,political,racist,sexist,explicit&type=single"
        
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, timeout=5)
            if resp.status_code == 200:
                data = resp.json()
                joke = data.get("joke", "I can't think of a joke right now.")
                respond(joke)
            else:
                respond("I tried to fetch a joke, but the internet didn't laugh back.")
    except Exception as e:
        logger.error(f"Joke API failed: {e}")
        respond("Why did the AI cross the road? To get to the other side... of the firewall.")
    return True

async def _handle_prayer(text: str) -> bool:
    """Checks and handles prayer time requests."""
    if not any(k in text for k in ["prayer times", "when is fajr", "when is isha"]):
        return False

    city = settings.DEFAULT_CITY or "Casablanca"
    country = settings.DEFAULT_COUNTRY or "MA"
    try:
        times = await get_today_timings(city, country, 2, 0)
        respond(f"Here are the prayer times for {city}.")
        for k in ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]:
            typer.echo(f"  {k}: {times.get(k, 'N/A')}")
    except Exception as e:
        logger.error(f"Prayer times error: {e}")
        respond("Could not retrieve prayer times.", is_error=True)
    return True

async def _handle_movies(text: str) -> bool:
    """Checks and handles generic watched movie queries."""
    if not any(k in text for k in ["watched movies", "movies i have seen", "seen movies"]):
        return False

    # DB Call -> wrap in thread
    rows = await asyncio.to_thread(all_seen)
    if not rows:
        respond("You haven't marked any movies as watched yet.")
    else:
        respond(f"You have watched {len(rows)} movies. Here are the last 5:")
        for r in rows[:5]:
            typer.echo(f"✓ {r.title} ({r.year})")
    return True

async def _handle_eye_care(text: str) -> bool:
    """Enables eye care reminders."""
    if not ("start eye care" in text or "enable eye care" in text):
        return False

    times = ["12:00", "16:00", "20:00"]
    try:
        await asyncio.to_thread(cancel_prefix, "eye_")
        for t in times:
            hh, mm = map(int, t.split(":"))
            job_id = f"eye_{hh:02d}{mm:02d}"
            # DB/Scheduler Call -> thread
            await asyncio.to_thread(add_daily, "Use eye-cleaning product", hh, mm, job_id=job_id)
        respond(f"Eye care reminders enabled for {', '.join(times)}.")
    except Exception as e:
        logger.error(f"Eye care error: {e}")
        respond("Failed to set eye care reminders.", is_error=True)
    return True

async def _handle_reminders_list(text: str) -> bool:
    """Lists current reminders."""
    if not ("list reminders" in text or "show reminders" in text or "my reminders" in text):
        return False

    rows = await asyncio.to_thread(list_jobs)
    if not rows:
        respond("You have no active reminders.")
    else:
        respond(f"You have {len(rows)} reminders.")
        for jid, trig, next_run in rows:
            typer.echo(f"  • {jid} | {next_run}")
    return True

# --- Main Processor ---

async def process_voice_command(text: str, speak_response: bool = True) -> None:
    """
    Main entry point for voice command processing.
    Routes the input text to the appropriate handler or falls back to LLM.
    """
    text = text.lower().strip()
    # Normalize: strip punctuation for easier matching
    text_clean = re.sub(r'[^\w\s]', '', text)
    typer.echo(f"DEBUG: Processing '{text_clean}'")

    # Dispatch Clean Chain
    # Order matters for precedence
    handlers = [
        _handle_stop,
        _handle_weather,
        _handle_jokes,
        _handle_prayer,
        _handle_movies,
        _handle_eye_care,
        _handle_reminders_list
    ]

    for handler in handlers:
        if await handler(text_clean):
            return

    # Fallback: Ollama LLM
    # Verify if ask_ollama is async or needs wrapping
    # We will assume ask_ollama will be updated to async, so we await it.
    # If it's not yet async, we might need to wrap it temporarily or fix it in next step.
    # To be safe, let's wrap it in to_thread if it's not a coroutine, or await it if it is.
    # But checking inspect is complex here.
    # Let's assume we update ollama_adapter immediately.
    # I'll try to await it. If it fails (TypeError: object str is not awaitable), 
    # it means it returned a string synchronously.
    
    # Interim safe wrapper:
    if asyncio.iscoroutinefunction(ask_ollama):
         answer = await ask_ollama(text)
    else:
         answer = await asyncio.to_thread(ask_ollama, text)

    if answer:
        respond(answer, is_command=True)
    else:
        respond("I'm sorry, I couldn't process that.", is_error=True)



