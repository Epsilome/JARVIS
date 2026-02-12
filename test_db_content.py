
import sqlite3

def check_db():
    try:
        conn = sqlite3.connect(r"d:\JARVIS\assistant.db")
        cursor = conn.cursor()
        
        cursor.execute("SELECT count(*) FROM cpu_benchmarks")
        cpus = cursor.fetchone()[0]
        
        cursor.execute("SELECT count(*) FROM gpu_benchmarks")
        gpus = cursor.fetchone()[0]
        
        print(f"CPUs: {cpus}")
        print(f"GPUs: {gpus}")
        
        if cpus > 0:
            cursor.execute("SELECT name, mark FROM cpu_benchmarks LIMIT 1")
            print("Sample CPU:", cursor.fetchone())
            
    except Exception as e:
        print(f"Error: {e}")
    finally:
        if 'conn' in locals(): conn.close()

if __name__ == "__main__":
    check_db()
