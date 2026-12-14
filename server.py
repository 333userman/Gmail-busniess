from __future__ import annotations
import hashlib, json, os, plistlib, shutil, subprocess, tempfile, time, zipfile
from pathlib import Path, PurePosixPath
from typing import Any
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

BASE = Path(__file__).resolve().parent
STATIC = BASE / "static"
RULES = BASE / "rules" / "appvault.yar"
MAX_UPLOAD = int(os.getenv("MAX_UPLOAD_BYTES", str(200 * 1024 * 1024)))
MAX_FILES = 12000
MAX_UNPACKED = 700 * 1024 * 1024
DB = BASE / "appvault.db"

app = FastAPI(title="AppVault", version="2.0.0")
app.mount("/static", StaticFiles(directory=STATIC), name="static")

APPS = [
 {"id":"max","name":"MAX","category":"Мессенджеры","developer":"ООО Коммуникационная платформа","description":"Мессенджер для общения и звонков. Перед установкой проверяйте разработчика и региональную доступность.","url":"https://apps.apple.com/ru/search?term=MAX%20%D0%BC%D0%B5%D1%81%D1%81%D0%B5%D0%BD%D0%B4%D0%B6%D0%B5%D1%80","icon":"M","color":"#20c878"},
 {"id":"telegram","name":"Telegram","category":"Мессенджеры","developer":"Telegram FZ-LLC","description":"Облачный мессенджер и звонки.","url":"https://apps.apple.com/app/telegram-messenger/id686449807","icon":"➤","color":"#229ed9"},
 {"id":"vk","name":"ВКонтакте","category":"Социальные сети","developer":"VK LLC","description":"Социальная сеть, музыка и сообщества.","url":"https://apps.apple.com/ru/app/vk/id564177498","icon":"VK","color":"#2787f5"},
 {"id":"gosuslugi","name":"Госуслуги","category":"Государственные","developer":"Минцифры России","description":"Государственные услуги и документы. Используйте только официальную страницу.","url":"https://apps.apple.com/ru/search?term=%D0%93%D0%BE%D1%81%D1%83%D1%81%D0%BB%D1%83%D0%B3%D0%B8","icon":"Г","color":"#2878d0"},
 {"id":"sber","name":"СберБанк Онлайн","category":"Финансы","developer":"Сбербанк России","description":"Поиск официального приложения в App Store. Проверяйте издателя.","url":"https://apps.apple.com/ru/search?term=%D0%A1%D0%B1%D0%B5%D1%80%D0%91%D0%B0%D0%BD%D0%BA","icon":"С","color":"#20a86b"},
 {"id":"gazprom","name":"Газпромбанк","category":"Финансы","developer":"Газпромбанк","description":"Поиск официальных приложений банка.","url":"https://apps.apple.com/ru/search?term=%D0%93%D0%B0%D0%B7%D0%BF%D1%80%D0%BE%D0%BC%D0%B1%D0%B0%D0%BD%D0%BA","icon":"Г","color":"#2797c8"},
 {"id":"vtb","name":"ВТБ Онлайн","category":"Финансы","developer":"Банк ВТБ","description":"Поиск приложений ВТБ в App Store.","url":"https://apps.apple.com/ru/search?term=%D0%92%D0%A2%D0%91","icon":"В","color":"#2a70d6"},
 {"id":"youtube","name":"YouTube","category":"Видео","developer":"Google LLC","description":"Видео и трансляции.","url":"https://apps.apple.com/app/youtube-watch-listen-stream/id544007664","icon":"▶","color":"#e34d4d"},
 {"id":"roblox","name":"Roblox","category":"Игры","developer":"Roblox Corporation","description":"Игровая платформа. Совместимость зависит от версии iOS/iPadOS.","url":"https://apps.apple.com/app/roblox/id431946152","icon":"◇","color":"#d7dce5"},
 {"id":"amongus","name":"Among Us!","category":"Игры","developer":"Innersloth LLC","description":"Многопользовательская игра.","url":"https://apps.apple.com/app/among-us/id1351168404","icon":"A","color":"#d94f61"},
 {"id":"subway","name":"Subway Surfers","category":"Игры","developer":"Sybo Games ApS","description":"Аркадная игра.","url":"https://apps.apple.com/app/subway-surfers/id512939461","icon":"S","color":"#e9a23b"},
 {"id":"capcut","name":"CapCut","category":"Фото и видео","developer":"Bytedance Pte. Ltd.","description":"Редактор видео.","url":"https://apps.apple.com/app/capcut-video-editor/id1500855883","icon":"✂","color":"#a5a8b7"},
]
NEWS = [
 {"id":1,"tag":"APPVAULT","date":"Обновление","title":"Добро пожаловать в AppVault 2.0","text":"Каталог, новости и безопасная проверка IPA теперь собраны в одном интерфейсе."},
 {"id":2,"tag":"БЕЗОПАСНОСТЬ","date":"Важно","title":"Проверка IPA не даёт 100% гарантии","text":"Даже несколько антивирусных движков могут пропустить новую или замаскированную угрозу. Не устанавливайте неизвестные приложения."},
 {"id":3,"tag":"УСТАНОВКА","date":"Совет","title":"Используйте официальные источники","text":"Для обычной установки переходите на официальную страницу App Store или разработчика."},
]

def tool_status(name: str) -> bool:
    return shutil.which(name) is not None

def db_init():
    import sqlite3
    with sqlite3.connect(DB) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS scans(
            id INTEGER PRIMARY KEY AUTOINCREMENT, created REAL, filename TEXT,
            sha256 TEXT, status TEXT, details TEXT)""")
        con.execute("""CREATE TABLE IF NOT EXISTS events(
            id INTEGER PRIMARY KEY AUTOINCREMENT, created REAL, app_id TEXT,
            action TEXT, note TEXT)""")
db_init()

@app.get("/")
def home():
    return FileResponse(STATIC / "index.html")

@app.get("/api/health")
def health():
    return {"ok": True, "service":"AppVault", "version":"2.0.0",
            "engines":{"clamav":tool_status("clamscan"),"yara":tool_status("yara")},
            "scanner_rules":RULES.exists()}

@app.get("/api/apps")
def get_apps(q: str = "", category: str = "Все"):
    items = APPS
    if category and category != "Все":
        items = [x for x in items if x["category"] == category]
    if q.strip():
        term=q.strip().casefold()
        items=[x for x in items if term in x["name"].casefold() or term in x["description"].casefold() or term in x["developer"].casefold()]
    return {"items":items,"categories":["Все"]+sorted({x["category"] for x in APPS})}

@app.get("/api/news")
def get_news():
    return {"items":NEWS}

@app.get("/api/scans")
def get_scans():
    import sqlite3
    with sqlite3.connect(DB) as con:
        con.row_factory=sqlite3.Row
        rows=con.execute("SELECT id,created,filename,sha256,status,details FROM scans ORDER BY id DESC LIMIT 20").fetchall()
    return {"items":[dict(r) for r in rows]}

@app.post("/api/install-requests")
def install_request(payload: dict[str, Any]):
    app_id=str(payload.get("app_id",""))[:80]
    found=next((x for x in APPS if x["id"]==app_id),None)
    if not found: raise HTTPException(404,"Приложение не найдено")
    import sqlite3
    with sqlite3.connect(DB) as con:
        con.execute("INSERT INTO events(created,app_id,action,note) VALUES(?,?,?,?)",(time.time(),app_id,"official_store_redirect","User opened official store link"))
    return {"ok":True,"url":found["url"],"message":"Открывается официальная страница приложения."}

def inspect_ipa(path: Path) -> dict:
    info={"archive_valid":False,"file_count":0,"unpacked_bytes":0,"bundle_id":None,"app_version":None,"app_name":None,"warnings":[]}
    try:
        with zipfile.ZipFile(path) as z:
            infos=z.infolist()
            if len(infos)>MAX_FILES: raise ValueError("Слишком много файлов в архиве")
            total=0
            for item in infos:
                p=PurePosixPath(item.filename)
                if p.is_absolute() or ".." in p.parts or "\\" in item.filename:
                    raise ValueError("В архиве обнаружен небезопасный путь")
                total += item.file_size
                if total>MAX_UNPACKED: raise ValueError("Распакованный размер превышает лимит")
                if item.flag_bits & 0x1: raise ValueError("Зашифрованные ZIP-элементы не поддерживаются")
            info.update(archive_valid=True,file_count=len(infos),unpacked_bytes=total)
            plist_item=next((x for x in infos if x.filename.startswith("Payload/") and x.filename.endswith(".app/Info.plist")),None)
            if plist_item:
                raw=z.read(plist_item)
                pl=plistlib.loads(raw)
                info.update(bundle_id=pl.get("CFBundleIdentifier"),app_version=pl.get("CFBundleShortVersionString") or pl.get("CFBundleVersion"),app_name=pl.get("CFBundleDisplayName") or pl.get("CFBundleName"))
            else:
                info["warnings"].append("Не найден стандартный Payload/*.app/Info.plist")
            if not any(x.filename.endswith("_CodeSignature/CodeResources") for x in infos):
                info["warnings"].append("Не найден файл метаданных подписи CodeResources")
    except Exception as e:
        info["warnings"].append(str(e))
    return info

def run_engine(cmd: list[str], timeout: int = 100) -> dict:
    try:
        p=subprocess.run(cmd,capture_output=True,text=True,timeout=timeout)
        out=(p.stdout+"\n"+p.stderr).strip()[-6000:]
        return {"available":True,"exit_code":p.returncode,"output":out}
    except FileNotFoundError:
        return {"available":False,"output":"Движок не установлен"}
    except subprocess.TimeoutExpired:
        return {"available":True,"timeout":True,"output":"Превышено время проверки"}

@app.post("/api/scan")
async def scan_ipa(file: UploadFile = File(...)):
    name=Path(file.filename or "upload.ipa").name
    if not name.lower().endswith(".ipa"):
        raise HTTPException(400,"Загрузите файл с расширением .ipa")
    data=await file.read(MAX_UPLOAD+1)
    if len(data)>MAX_UPLOAD: raise HTTPException(413,"Файл больше допустимого лимита 200 МБ")
    if not data: raise HTTPException(400,"Файл пустой")
    digest=hashlib.sha256(data).hexdigest()
    with tempfile.TemporaryDirectory(prefix="appvault-") as td:
        target=Path(td)/"sample.ipa"
        target.write_bytes(data)
        meta=inspect_ipa(target)
        if not meta["archive_valid"]:
            status="incomplete"
            clam={"available":tool_status("clamscan"),"output":"Проверка не запускалась: архив не прошёл структурную проверку"}
            yara={"available":tool_status("yara"),"output":"Проверка не запускалась"}
        else:
            clam=run_engine(["clamscan","--no-summary",str(target)],100) if tool_status("clamscan") else {"available":False,"output":"ClamAV недоступен"}
            yara=run_engine(["yara","-r",str(RULES),str(target)],45) if tool_status("yara") and RULES.exists() else {"available":False,"output":"YARA или набор правил недоступен"}
            detections = (clam.get("exit_code")==1) or (yara.get("exit_code")==0 and bool(yara.get("output","").strip()))
            all_done=clam.get("available") and yara.get("available") and not clam.get("timeout") and not yara.get("timeout")
            status="danger" if detections else ("no_detections" if all_done and clam.get("exit_code")==0 and yara.get("exit_code")==1 else "incomplete")
    result={"filename":name,"sha256":digest,"status":status,"metadata":meta,
            "engines":{"ClamAV":clam,"YARA":yara},
            "notice":"Отсутствие обнаружений не доказывает безопасность. Проверка не является гарантией и не выполняет динамический запуск приложения."}
    import sqlite3
    with sqlite3.connect(DB) as con:
        con.execute("INSERT INTO scans(created,filename,sha256,status,details) VALUES(?,?,?,?,?)",
                    (time.time(),name,digest,status,json.dumps(result,ensure_ascii=False)))
    return result
