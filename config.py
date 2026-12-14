import os
from pathlib import Path

# Render's filesystem is temporary on the free plan. Set DB_PATH to a persistent
# mounted-disk path if you later add one; otherwise SQLite uses the project folder.
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = os.getenv("DB_PATH", str(BASE_DIR / "appvault.db"))
