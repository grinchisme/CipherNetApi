# CipherNet Backend

Бэкенд часть мессенджера CipherNet. Пет-проект на FastAPI с PostgreSQL, JWT-аутентификацией, WebSocket и хранением зашифрованных сообщений.

## Что реализовано

- регистрация и авторизация пользователей
- access/refresh JWT токены
- получение текущего пользователя и поиск пользователей
- получение публичного ключа пользователя
- создание приватных чатов
- создание групповых чатов
- список чатов пользователя
- отправка и получение сообщений
- WebSocket для событий в чате
- хранение E2EE-полей сообщения: `ciphertext`, `encrypted_key`, `iv`
- поддержка голосовых сообщений через `audio_url`
- миграции базы через Alembic

## В процессе

- развитие групповых чатов
- роли и управление участниками
- улучшение событий для WebSocket
- доработка загрузки и хранения медиа

## Стек

- FastAPI
- PostgreSQL
- SQLAlchemy Async
- Alembic
- WebSocket
- Docker Compose

## Запуск

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .
Copy-Item .env.example .env
docker compose up -d
alembic upgrade head
uvicorn app.main:app --reload
```

Документация API будет доступна по адресу `http://127.0.0.1:8000/docs`.
