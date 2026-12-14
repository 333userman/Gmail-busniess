# AppVault — исправленная сборка

## Что исправлено
Render ранее использовал Python 3.14. Для закреплённых версий `pydantic-core` pip пытался собирать Rust-пакет из исходников и падал на read-only Cargo cache. Файл `.python-version` закрепляет Python 3.12.8, для которого доступно готовое колесо зависимости.

## Загрузка
Загрузите ВСЕ файлы из архива в корень GitHub-репозитория, включая скрытый `.python-version`. Затем Render → Manual Deploy → Deploy latest commit.

Build Command:
`pip install -r requirements.txt`

Start Command:
`uvicorn server:app --host 0.0.0.0 --port $PORT`

Health Check:
`/api/health`

Проверка:
`https://ВАШ-СЕРВИС.onrender.com/api/health` — ожидается `{"ok":true,...}`.

Важно: каталог ведёт на App Store. Backend не устанавливает приложения от имени Apple ID и не принимает пароль или коды подтверждения. Бесплатная файловая система Render может быть временной.
