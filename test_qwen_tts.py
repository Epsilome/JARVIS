"""
Qwen-TTS Diagnostic Script
This script attempts to initialize Qwen-TTS and reports any errors.
"""
import sys

def check_import(module_name):
    """Try to import a module and report success/failure."""
    try:
        __import__(module_name)
        print(f"✅ {module_name}")
        return True
    except ImportError as e:
        print(f"❌ {module_name}: {e}")
        return False
    except Exception as e:
        print(f"⚠️ {module_name}: {e}")
        return False

def main():
    print("=" * 60)
    print("QWEN-TTS DIAGNOSTIC TOOL")
    print("=" * 60)
    
    print("\n📦 Checking Required Packages...")
    required = [
        "torch",
        "torchaudio", 
        "transformers",
        "accelerate",
        "librosa",
        "sounddevice",
        "soundfile",
        "numpy",
        "onnxruntime",
        "qwen_tts",
    ]
    
    all_good = True
    for pkg in required:
        if not check_import(pkg):
            all_good = False
    
    if not all_good:
        print("\n❌ Some packages are missing. Install them first.")
        return False
    
    print("\n🔧 Checking PyTorch CUDA...")
    import torch
    if torch.cuda.is_available():
        print(f"✅ CUDA available: {torch.cuda.get_device_name(0)}")
    else:
        print("⚠️ CUDA not available. Will use CPU (slower).")
    
    print("\n🚀 Attempting to Initialize Qwen3-TTS Model...")
    try:
        from qwen_tts import Qwen3TTSModel
        
        # FORCE CPU MODE: RTX 5070 Blackwell (sm_120) is not supported by PyTorch yet
        device = "cpu"
        dtype = torch.float32
        
        print(f"   Loading model on {device} (Blackwell GPU not yet supported)...")
        model = Qwen3TTSModel.from_pretrained(
            "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice",
            device_map=device,
            dtype=dtype,
        )
        print("✅ Model loaded successfully!")
        
        print("\n🎤 Generating test audio...")
        wavs, sr = model.generate_custom_voice(
            text="Hello, this is a test of Qwen TTS.",
            language="English",
            speaker="Aiden",
            instruct=""
        )
        
        print(f"✅ Audio generated! Shape: {wavs[0].shape}, Sample Rate: {sr}")
        
        # Play it
        import sounddevice as sd
        print("🔊 Playing audio...")
        sd.play(wavs[0], sr)
        sd.wait()
        print("✅ Audio playback complete!")
        
        return True
        
    except Exception as e:
        print(f"\n❌ FAILED: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    print("\n" + "=" * 60)
    if success:
        print("🎉 ALL TESTS PASSED! Qwen-TTS is working!")
    else:
        print("❌ TESTS FAILED. See errors above.")
    print("=" * 60)
    sys.exit(0 if success else 1)
