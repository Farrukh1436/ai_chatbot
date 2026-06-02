# AI Support Assistant

AI-powered support assistant built with FastAPI, NiceGUI, PostgreSQL, SQLAlchemy, and OpenAI.

## Tech Stack

* Python 3.12+
* Poetry
* FastAPI
* NiceGUI
* PostgreSQL
* SQLAlchemy
* Alembic
* Docker

## Setup

```bash
poetry install
docker compose up -d
alembic upgrade head
```

## Run

```bash
poetry run python src/ai_chatbot/main.py
```
