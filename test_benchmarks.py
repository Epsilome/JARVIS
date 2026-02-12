
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), 'src')))

try:
    from assistant_app.models.benchmarks import match_cpu, match_gpu
    print("Benchmarks module imported.")
    
    cpu = match_cpu("core i9 14900hx")
    print(f"Matched CPU: {cpu}")
    
    gpu = match_gpu("rtx 4090 laptop")
    print(f"Matched GPU: {gpu}")
    
except Exception as e:
    print(f"Benchmarks Error: {e}")
    import traceback
    traceback.print_exc()
