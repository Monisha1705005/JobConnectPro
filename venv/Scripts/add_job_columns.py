import os, sqlite3
root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
db_path = os.path.join(root, "jobconnect.db")

if not os.path.exists(db_path):
    print("jobconnect.db not found at:", db_path)
    raise SystemExit(1)

conn = sqlite3.connect(db_path)
try:
    conn.execute("ALTER TABLE job ADD COLUMN job_type TEXT;")
    print("Added column: job_type")
except sqlite3.OperationalError as e:
    print("Skipped / already present:", e)
finally:
    conn.commit()
    conn.close()
    print("Done")