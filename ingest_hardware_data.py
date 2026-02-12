
import pandas as pd
import sqlite3
import os

DATA_DIR = r"d:\JARVIS\data"
DB_PATH = r"d:\JARVIS\assistant.db"

def ingest_data():
    print(f"Ingesting data from {DATA_DIR} into {DB_PATH}...")
    
    conn = sqlite3.connect(DB_PATH)
    
    # 1. CPUs
    cpu_path = os.path.join(DATA_DIR, "passmark_cpus.csv")
    if os.path.exists(cpu_path):
        print(f"Reading {cpu_path}...")
        try:
            df = pd.read_csv(cpu_path, on_bad_lines='skip')
            df.columns = [str(c).lower().strip() for c in df.columns]
            print(f"Columns: {df.columns}")
            
            # Prepare data
            # Use 'cpu mark' or 'score' or 'mark'
            mark_col = next((c for c in df.columns if 'mark' in c or 'score' in c), None)
            name_col = next((c for c in df.columns if 'name' in c or 'cpu' in c), None)
            
            if name_col and mark_col:
                db_df = pd.DataFrame()
                db_df['name'] = df[name_col]
                db_df['mark'] = pd.to_numeric(df[mark_col], errors='coerce').fillna(0)
                
                # Fill other columns with defaults if missing
                db_df['rank'] = 99999
                db_df['samples'] = 0
                db_df['url'] = ''
                db_df['socket'] = 'NA'
                db_df['tdp'] = 0.0
                db_df['clock'] = 0.0
                db_df['cores'] = 0
                db_df['thread_mark'] = 0
                
                # Deduplicate
                db_df = db_df.drop_duplicates(subset=['name'])
                print(f"Inserting {len(db_df)} CPUs...")
                
                conn.execute("DROP TABLE IF EXISTS cpu_benchmarks")
                # Schema must match benchmarks.py expectations
                conn.execute("""
                CREATE TABLE IF NOT EXISTS cpu_benchmarks (
                    name TEXT PRIMARY KEY,
                    mark INTEGER,
                    rank INTEGER,
                    samples INTEGER DEFAULT 0,
                    url TEXT,
                    socket TEXT,
                    tdp REAL,
                    clock REAL,
                    cores INTEGER,
                    thread_mark INTEGER
                )
                """)
                db_df.to_sql('cpu_benchmarks', conn, if_exists='append', index=False)
                print("CPUs inserted.")
            else:
                print("Could not find name/score columns for CPU.")
            
        except Exception as e:
            print(f"Error processing CPUs: {e}")
            import traceback
            traceback.print_exc()

    # 2. GPUs
    gpu_path = os.path.join(DATA_DIR, "passmark_gpus.csv")
    if os.path.exists(gpu_path):
        print(f"Reading {gpu_path}...")
        try:
            df = pd.read_csv(gpu_path, on_bad_lines='skip')
            df.columns = [str(c).lower().strip() for c in df.columns]
            print(f"Columns: {df.columns}")
            
            mark_col = next((c for c in df.columns if 'mark' in c or 'score' in c), None)
            name_col = next((c for c in df.columns if 'name' in c or 'gpu' in c), None)
            
            if name_col and mark_col:
                db_df = pd.DataFrame()
                db_df['name'] = df[name_col]
                db_df['mark'] = pd.to_numeric(df[mark_col], errors='coerce').fillna(0)
                
                db_df['rank'] = 99999
                db_df['samples'] = 0
                db_df['url'] = ''
                db_df['memory_size_gb'] = 0.0
                db_df['tdp'] = 0.0
                db_df['boost_clock_mhz'] = 0
                
                db_df = db_df.drop_duplicates(subset=['name'])
                print(f"Inserting {len(db_df)} GPUs...")
                
                conn.execute("DROP TABLE IF EXISTS gpu_benchmarks")
                conn.execute("""
                CREATE TABLE IF NOT EXISTS gpu_benchmarks (
                    name TEXT PRIMARY KEY,
                    mark INTEGER,
                    rank INTEGER,
                    samples INTEGER DEFAULT 0,
                    url TEXT,
                    memory_size_gb REAL,
                    tdp REAL,
                    boost_clock_mhz INTEGER
                )
                """)
                db_df.to_sql('gpu_benchmarks', conn, if_exists='append', index=False)
                print("GPUs inserted.")
            else:
                 print("Could not find name/score columns for GPU.")
            
        except Exception as e:
            print(f"Error processing GPUs: {e}")
            import traceback
            traceback.print_exc()

    conn.close()
    print("Ingestion complete.")

if __name__ == "__main__":
    ingest_data()
