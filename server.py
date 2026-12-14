from contextlib import asynccontextmanager
from datetime import datetime, timezone
import sqlite3
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from config import DB_PATH

BASE_DIR = Path(__file__).resolve().parent
INDEX_FILE = BASE_DIR / "index.html"

APPS = [
    {"id": "telegram", "name": "Telegram", "category": "social", "description": "Общение, каналы и группы.", "icon": "✈️", "url": "https://apps.apple.com/app/telegram-messenger/id686449807"},
    {"id": "discord", "name": "Discord", "category": "social", "description": "Голосовые каналы и сообщества.", "icon": "🎮", "url": "https://apps.apple.com/app/discord-talk-chat-hang-out/id985746746"},
    {"id": "capcut", "name": "CapCut", "category": "creative", "description": "Редактирование видео и эффекты.", "icon": "✂️", "url": "https://apps.apple.com/app/capcut-video-editor/id1500855883"},
    {"id": "youtube", "name": "YouTube", "category": "video", "description": "Видео, трансляции и подписки.", "icon": "▶️", "url": "https://apps.apple.com/app/youtube/id544007664"},
    {"id": "spotify", "name": "Spotify", "category": "music", "description": "Музыка, подкасты и плейлисты.", "icon": "🎧", "url": "https://apps.apple.com/app/spotify-music-and-podcasts/id324684580"},
    {"id": "minecraft", "name": "Minecraft", "category": "games", "description": "Исследуй миры и строй что угодно.", "icon": "🧱", "url": "https://apps.apple.com/app/minecraft/id479516143"},
]

def connect():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    return db

def init_db():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    with connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS install_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                app_id TEXT NOT NULL,
                app_name TEXT NOT NULL,
                created_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'demo_only'
            )
        """)
        db.commit()

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(title="AppVault API", version="1.0.0", lifespan=lifespan)

class InstallRequest(BaseModel):
    app_id: str = Field(min_length=1, max_length=80)

@app.get("/")
def home():
    if not INDEX_FILE.exists():
        raise HTTPException(status_code=404, detail="index.html is missing")
    return FileResponse(INDEX_FILE)

@app.get("/api/health")
def health():
    return {"ok": True, "service": "AppVault API", "version": "1.0.0"}

@app.get("/api/apps")
def list_apps():
    return {"apps": APPS}

@app.post("/api/install-requests")
def create_install_request(payload: InstallRequest):
    selected = next((item for item in APPS if item["id"] == payload.app_id), None)
    if not selected:
        raise HTTPException(status_code=404, detail="App not found")
    created_at = datetime.now(timezone.utc).isoformat()
    with connect() as db:
        cursor = db.execute(
            "INSERT INTO install_requests (app_id, app_name, created_at, status) VALUES (?, ?, ?, ?)",
            (selected["id"], selected["name"], created_at, "demo_only")
        )
        db.commit()
        request_id = cursor.lastrowid
    return {
        "ok": True,
        "request_id": request_id,
        "app": selected["name"],
        "status": "demo_only",
        "message": "Заявка записана. Для установки откройте официальную страницу App Store."
    }

@app.get("/api/install-requests")
def get_install_requests():
    with connect() as db:
        rows = db.execute(
            "SELECT id, app_id, app_name, created_at, status FROM install_requests ORDER BY id DESC LIMIT 100"
        ).fetchall()
    return {"requests": [dict(row) for row in rows]}

@app.get("/auth/apple/status")
def apple_status():
    return {
        "configured": bool(__import__("os").getenv("APPLE_CLIENT_ID")),
        "available": False,
        "message": "Sign in with Apple ещё не настроен. Не вводите пароль Apple ID или код подтверждения на этом сайте."
    }

@app.get("/auth/apple/login")
def apple_login():
    raise HTTPException(
        status_code=501,
        detail="Официальный Sign in with Apple не настроен. Этот сайт не принимает пароль Apple ID или SMS/2FA-коды."
    )
