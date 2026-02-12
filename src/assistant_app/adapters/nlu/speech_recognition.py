import speech_recognition as sr
import logging
import os
import sys
import tempfile
from pathlib import Path

# Disable HuggingFace Symlinks to avoid WinError 1314 on non-admin Windows
os.environ["HF_HUB_DISABLE_SYMLINKS"] = "1"

# Inject cuDNN/cuBLAS paths for CTranslate2 (Faster-Whisper)
try:
    site_packages = Path(sys.executable).parent / "Lib" / "site-packages"
    cudnn_bin = site_packages / "nvidia" / "cudnn" / "bin"
    cublas_bin = site_packages / "nvidia" / "cublas" / "bin"
    
    if cudnn_bin.exists():
        os.environ["PATH"] += f";{cudnn_bin}"
    if cublas_bin.exists():
        os.environ["PATH"] += f";{cublas_bin}"
except Exception:
    pass

logger = logging.getLogger(__name__)

# Initialize Whisper Model (Lazy loading or global)
# User requested "distil-small.en" for instant latency (sub-1s).
MODEL_SIZE = "systran/faster-distil-whisper-small.en" 
_model = None

def get_model():
    global _model
    if _model is None:
        logger.info(f"Loading Faster Whisper model ({MODEL_SIZE})...")
        from faster_whisper import WhisperModel
        
        # GPU Execution
        try:
            import torch
            if torch.cuda.is_available():
                # RTX 50-series/Blackwell prefers float16 or int8 over int8_float16
                logger.info(f"Initializing STT on GPU (CUDA FLOAT16) - Device: {torch.cuda.get_device_name(0)}")
                # Try float16 first (best speed/compatibility for newer GPUs)
                _model = WhisperModel(MODEL_SIZE, device="cuda", compute_type="float16")
            else:
                raise RuntimeError("Torch says CUDA not available")
        except Exception as e:
            logger.error(f"Failed to load Whisper on GPU: {e}")
            logger.warning("Falling back to CPU (INT8). This will be slower.")
            _model = WhisperModel(MODEL_SIZE, device="cpu", compute_type="int8")
    return _model

class VoiceListener:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        self._setup()

    def _setup(self):
        with self.microphone as source:
            logger.info("Adjusting for ambient noise (one-time)...")
            # Increase base threshold to ignore background chatter (Discord, etc.)
            self.recognizer.energy_threshold = 1000  # Start higher (default is 300)
            self.recognizer.dynamic_energy_threshold = True
            self.recognizer.dynamic_energy_adjustment_damping = 0.15
            self.recognizer.dynamic_energy_ratio = 1.5
            self.recognizer.pause_threshold = 1.0 # Reduce from 2.0 to stop listening sooner
            
            # Calibrate briefly
            self.recognizer.adjust_for_ambient_noise(source, duration=1)
            logger.info(f"Energy threshold set to: {self.recognizer.energy_threshold}")

    def listen(self, timeout: int = 5, phrase_time_limit: int = 15) -> str | None:
        try:
            with self.microphone as source:
                logger.info("Listening...")
                print("[GUI:LOG:Listening for audio...]", flush=True) # Tag for GUI Logs
                try:
                    audio = self.recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
                except sr.WaitTimeoutError:
                    return None
            
            # Save audio to temp file for Whisper
            print("[GUI:LOG:Processing audio...]", flush=True)
            return self._transcribe(audio)
        except Exception as e:
            logger.error(f"Listening error: {e}")
            return None

    def _transcribe(self, audio) -> str | None:
        tmp_path = None
        try:
            logger.info("Recognizing with Whisper...")
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_file:
                tmp_file.write(audio.get_wav_data())
                tmp_path = tmp_file.name
            
            model = get_model()
            # Context prompting: Biases the model to recognize specific terms
            prompt = "JARVIS context: eFootball, Steam, Valorant, Discord, launch application, Spotify, Chrome, system status."
            
            # Greedy Search (beam_size=1) for maximum speed
            segments, info = model.transcribe(
                tmp_path, 
                beam_size=1, 
                best_of=1,
                vad_filter=True,
                vad_parameters=dict(min_silence_duration_ms=500),
                initial_prompt=prompt
            )
            text = " ".join([segment.text for segment in segments]).strip()
            
            if text:
                logger.info(f"Recognized: {text}")
                return text
            return None
            
        except Exception as e:
            logger.error(f"Whisper transcription error: {e}")
            return None
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except:
                    pass

# Legacy/Helper function for backward compatibility if needed, 
# but main.py should use the class.
_listener = None
def listen_and_recognize(timeout: int = 5, phrase_time_limit: int = 15) -> str | None:
    global _listener
    if _listener is None:
        _listener = VoiceListener()
    return _listener.listen(timeout, phrase_time_limit)
