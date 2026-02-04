import torch
import logging
import re
import sounddevice as sd
import numpy as np
from transformers import AutoConfig, AutoModel, AutoProcessor

# Access Qwen-TTS internals
from qwen_tts.core.models import (
    Qwen3TTSConfig, 
    Qwen3TTSForConditionalGeneration, 
    Qwen3TTSProcessor
)
# We still use the wrapper for generation, but we init it manually
from qwen_tts.inference.qwen3_tts_model import Qwen3TTSModel

logger = logging.getLogger(__name__)

_QWEN_MODEL = None

def _get_model():
    global _QWEN_MODEL
    if _QWEN_MODEL is not None:
        return _QWEN_MODEL

    try:
        # Check for CUDA availability
        if torch.cuda.is_available():
            device = "cuda"
            logger.info(f"Initializing Qwen3-TTS Model on GPU ({torch.cuda.get_device_name(0)})...")
            
            # Register classes manually
            AutoConfig.register("qwen3_tts", Qwen3TTSConfig)
            AutoModel.register(Qwen3TTSConfig, Qwen3TTSForConditionalGeneration)
            AutoProcessor.register(Qwen3TTSConfig, Qwen3TTSProcessor)

            # MODEL DOWNGRADE: 1.7B -> 0.6B
            # The User requested this specific variant to save ~2.6GB VRAM.
            # Confirmed via screenshot: Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice
            model_id = "Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice"  
            
            # FP32 (Full Precision) - 0.6B Model uses ~2.4GB VRAM.
            # FP16 caused "device-side assert" (TensorCompare input!=0), likely due to underflow.
            logger.info("Loading Qwen3-TTS 0.6B Variant (Target VRAM: ~2.4GB, FP32)...")
            _QWEN_MODEL = Qwen3TTSModel.from_pretrained(
                model_id,
                device_map="cuda",
                dtype=torch.float32
            )
            logger.info("Success: Qwen3-TTS (0.6B) loaded in FP32 Mode.")
            
            # 3. COMPILATION OPTIMIZATION
            # DISABLED: Causing "device-side assert triggered" on 0.6B model on Windows.
            # logger.info("Compiling model graph with torch.compile...")
            # try:
            #     _QWEN_MODEL.model = torch.compile(_QWEN_MODEL.model)
            #     logger.info("Model compiled successfully (Experimental).")
            # except Exception as e:
            #     logger.warning(f"torch.compile failed (skipping): {e}")

        else:
            device = "cpu"
            logger.warning("GPU not found. Qwen-TTS will run on CPU (Very Slow)")
            _QWEN_MODEL = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-0.6B-CustomVoice", device_map="cpu")

    except Exception as e:
        logger.error(f"Failed to initialize Qwen3-TTS: {e}")
        # Fallback to None handled in speak()
        
    return _QWEN_MODEL

def _clean_text(text):
    # Remove markdown asterisks, hashes, etc for cleaner speech
    text = re.sub(r'[*#_`]', '', text)
    return text.strip()

def _split_sentences(text):
    """Simple sentence splitter to avoid NLTK dependency overhead."""
    # Split on periods, exclamation, questions that are followed by space or end of string
    sentences = re.split(r'(?<=[.!?])\s+', text)
    return [s.strip() for s in sentences if s.strip()]

def speak(text: str, voice: str = "Aiden", prompt: str = None):
    """
    Synthesizes speech using Qwen3-TTS.
    """
    clean_text = _clean_text(text)
    if not clean_text: return

    model = _get_model()
    if not model:
        logger.error("Qwen model not available. Falling back.")
        return

    # STREAMING IMPLEMENTATION
    sentences = _split_sentences(clean_text)
    if not sentences: return

    logger.info(f"Speaking (Qwen Streamed 0.6B): '{clean_text[:50]}...' as {voice}")
    
    # Language detection hint (basic)
    lang_hint = "English"
    if any(char in text for char in "àèìòùé"): lang_hint = "French" 
    
    try:
        # Pre-seed with first sentence
        with torch.no_grad(): 
            wavs, sr = model.generate_custom_voice(
                text=sentences[0],
                language=lang_hint,
                speaker=voice,
                instruct=prompt or "" 
            )
            
        # Play first chunk (Non-blocking)
        # Ensure we are yielding/playing chunks
        sd.play(wavs[0], sr)
        
        # Iterate over remaining sentences
        for i in range(1, len(sentences)):
            with torch.no_grad():
                wavs_next, _ = model.generate_custom_voice(
                    text=sentences[i],
                    language=lang_hint,
                    speaker=voice,
                    instruct=prompt or "" 
                )
            
            sd.wait() # Wait for previous chunk to finish
            sd.play(wavs_next[0], sr) # Play next chunk
            
        sd.wait() # Wait for final chunk

    except Exception as e:
        logger.error(f"Qwen Streaming Error: {e}")
