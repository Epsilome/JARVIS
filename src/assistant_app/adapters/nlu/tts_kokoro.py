import logging

# Defer RealtimeTTS import to avoid startup hangs/DLL errors
REALTIMETTS_AVAILABLE = True 


logger = logging.getLogger(__name__)

_STREAM = None
_ENGINE = None

def _get_stream():
    """Singleton to initialize the heavy Kokoro engine once."""
    global _STREAM, _ENGINE, REALTIMETTS_AVAILABLE
    if not REALTIMETTS_AVAILABLE:
        return None
        
    if _STREAM is None:
        try:
            import os
            # Defer imports
            try:
                from RealtimeTTS import TextToAudioStream, KokoroEngine
            except ImportError as e:
                logger.error(f"RealtimeTTS/Kokoro not installed or compatible: {e}")
                REALTIMETTS_AVAILABLE = False
                return None

            voice = os.getenv("TTS_VOICE", "af_bella")
            logger.info(f"Initializing Kokoro TTS Engine (Local) - CPU Forced (Eco Mode) - Voice: {voice}...")
            # Force CPU usage by hiding CUDA from Torch (Kokoro uses torch internally)
            import torch
            torch.cuda.is_available = lambda: False
            
            _ENGINE = KokoroEngine(voice=voice) 
            _STREAM = TextToAudioStream(_ENGINE)
            logger.info("Kokoro TTS Initialized.")
        except Exception as e:
            logger.error(f"Failed to init Kokoro: {e}")
            _STREAM = False
            
    return _STREAM if _STREAM else None

def preload_model():
    """Warm up the TTS engine to avoid latency on first speech."""
    try:
        if REALTIMETTS_AVAILABLE:
            _get_stream()
            logger.info("Kokoro TTS preloaded successfully.")
    except Exception as e:
        logger.error(f"Failed to preload Kokoro: {e}")

def reload_voice(new_voice: str = None):
    """Reload TTS engine with a new voice. Allows hot-swapping voice without restart."""
    global _STREAM, _ENGINE
    
    if not REALTIMETTS_AVAILABLE:
        return False
    
    try:
        import os
        from RealtimeTTS import TextToAudioStream, KokoroEngine
        voice = new_voice or os.getenv("TTS_VOICE", "af_bella")
        
        # Validate voice name format (Kokoro usually expects 'af_bella', 'af_nicole', etc.)
        if not voice.startswith("af_") and not voice.startswith("bf_"):
            # Auto-fix common names if user just sends "nicole"
            if voice.lower() == "nicole": voice = "af_nicole"
            elif voice.lower() == "bella": voice = "af_bella"
            elif voice.lower() == "sarah": voice = "af_sarah"
            elif voice.lower() == "sky": voice = "af_sky"
            elif voice.lower() == "adam": voice = "am_adam"
            elif voice.lower() == "michael": voice = "am_michael"
        
        logger.info(f"Reloading Kokoro TTS Engine with voice: {voice}...")
        
        # Clean up existing engine
        if _STREAM:
            try:
                if _STREAM.is_playing():
                    _STREAM.stop()
            except:
                pass
        
        # Explicitly delete/gc to free resources if possible
        import gc
        _STREAM = None
        _ENGINE = None
        gc.collect()
        
        # Force CPU usage (Safety for concurrency with Whisper/Ollama on GPU)
        import torch
        if torch.cuda.is_available():
            torch.cuda.is_available = lambda: False
        
        # Reinitialize with new voice
        try:
            logger.info(f"Attempting to load voice '{voice}'...")
            _ENGINE = KokoroEngine(voice=voice)
            _STREAM = TextToAudioStream(_ENGINE)
        except Exception as init_error:
            logger.error(f"KokoroEngine Init Failed for '{voice}': {init_error}")
            # Try falling back to 'af_bella' if nicole failed, before giving up completely
            if voice != "af_bella":
                logger.warning("Retrying with default voice 'af_bella'...")
                _ENGINE = KokoroEngine(voice="af_bella")
                _STREAM = TextToAudioStream(_ENGINE)
                voice = "af_bella" # Update voice var for env
            else:
                raise init_error

        # Update env var for persistence in this session
        os.environ["TTS_VOICE"] = voice
        
        logger.info(f"Kokoro TTS reloaded successfully with voice: {voice}")
        return True
    except Exception as e:
        logger.error(f"Failed to reload Kokoro with voice {new_voice}: {e}")
        # Don't set _STREAM to False immediately, try to keep old one if possible?
        # But if we failed, state is likely corrupted.
        _STREAM = False
        return False

def stop_speech():
    """Stop any currently playing speech immediately."""
    global _STREAM
    if _STREAM and hasattr(_STREAM, 'stop'):
        try:
            _STREAM.stop()
            logger.info("TTS Stopped by user.")
            return True
        except Exception as e:
            logger.error(f"Failed to stop TTS: {e}")
    return False

import threading

def _speak_worker(text: str):
    """Actual synchronous synthesis and playback, running in a thread."""
    global _STREAM
    
    # 1. Try Kokoro
    stream = _get_stream()
    if stream:
        try:
            # Clean Markdown and URLs for natural speech
            import re
            
            # Remove URLs (http://, https://, www.)
            clean_text = re.sub(r'https?://[^\s\]]+', '', text)
            clean_text = re.sub(r'www\.[^\s\]]+', '', clean_text)
            
            # Remove markdown links [text](url) - keep just the text
            clean_text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', clean_text)
            
            # Remove **bold**, *italic*, ### Headers, backticks
            clean_text = re.sub(r'[\*#`]', '', clean_text)
            
            # Remove leading "- " for lists (reads as "dash")
            clean_text = re.sub(r'\n-\s+', '\n, ', clean_text)
            
            # Remove bullet points (•)
            clean_text = clean_text.replace('•', ',')
            
            # Collapse whitespace
            clean_text = " ".join(clean_text.split())
            if not clean_text: return
            
            logger.info(f"Speaking (Kokoro): {clean_text[:50]}...")
            
            # Stop previous if any (though we might be running in parallel, 
            # ideally we should have a queue, but strict interruption is okay for now)
            if stream.is_playing():
                stream.stop()

            stream.feed(clean_text)
            stream.play() # Blocking playback
            return
        except KeyboardInterrupt:
            logger.info("Speech interrupted by user.")
            try:
                stream.stop()
            except:
                pass
            return
        except Exception as e:
            logger.error(f"Kokoro Error: {e}")
            
    # 2. Fallback to offline pyttsx3 if Kokoro fails
    logger.warning("Falling back to standard offline TTS...")
    try:
        import pyttsx3
        engine = pyttsx3.init()
        engine.setProperty('rate', 170)
        engine.say(text)
        engine.runAndWait()
    except Exception as e:
        logger.error(f"Fallback TTS failed: {e}")

def speak(text: str):
    """Speaks the given text using local Kokoro engine (Non-blocking)."""
    # Create a thread for the heavy lifting
    t = threading.Thread(target=_speak_worker, args=(text,), daemon=True)
    t.start()
