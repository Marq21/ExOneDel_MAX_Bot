# ExOneDel MAX Bot

> Logistics automation bot for the **MAX messenger**. Recognizes Ozon / Wildberries
> pickup codes from photos and routes them to the right delivery team chats.

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)
![Caddy](https://img.shields.io/badge/Caddy-1F88C0?logo=caddy&logoColor=white)
![Tests](https://img.shields.io/badge/tests-pytest-0A9EDC?logo=pytest&logoColor=white)

🔗 **Sibling project:** [ExOneDeliveryBot](https://github.com/Marq21/ExOneDeliveryBot) — the Telegram version of the same product.

## Demo

<!-- TODO: скриншот или GIF: фото с кодом → сообщение бота в рабочем чате.
     Это самая важная часть README — рекрутер смотрит 30–60 секунд. -->

## Why

Delivery teams collect marketplace pickup codes manually: couriers send photos,
someone reads the code, retypes it, and forwards it to the right chat. It's slow
and error-prone. This bot removes the human relay entirely — and it's a
**commercial product used by real delivery teams every day**.

## Features

- 📷 Pickup code recognition from photos (image-processing pipeline)
- 🔀 Routing: codes are forwarded to the correct team chat
- 🗂 Photo cache to avoid re-processing duplicates
- 🕒 Schedule system for time-based workflows
- 🔔 Webhook updates (no polling), TLS terminated by Caddy
- 🐳 Fully dockerized deployment
- ✅ Test suite (pytest)

## Tech stack

| Layer | Tech |
|---|---|
| Language | Python <!-- TODO: версия, например 3.12 --> |
| Messenger | MAX Bot API |
| Image processing | OpenCV <!-- TODO: сверь по requirements.txt --> |
| Storage | <!-- TODO: MySQL/SQLite — сверь --> |
| Infra | Docker, Docker Compose, Caddy (auto-HTTPS reverse proxy) |
| Tests | pytest |

## How it works

```
photo → update (webhook via Caddy) → recognition pipeline → code validation
      → photo cache check → chat routing → message to the team chat
```

## Quick start (Docker)

```bash
git clone https://github.com/Marq21/ExOneDel_MAX_Bot.git
cd ExOneDel_MAX_Bot
cp .env.example .env   # fill in bot token, chat IDs, DB credentials
docker compose up -d --build
```

Caddy terminates TLS and reverse-proxies MAX webhooks to the bot
(see `Caddyfile` and `docker-compose.yml`).

## Local development

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# TODO: точная команда запуска, например: python -m src.main
```

## Configuration

All variables are documented in [`.env.example`](.env.example):
bot token, target chat IDs, database connection, schedule settings.
<!-- TODO: сверь категории с реальным .env.example -->

## Tests

```bash
pytest
```

## Project layout

```
src/            # handlers, recognition pipeline, routing, schedule
tests/          # pytest suite
static/images/  # example photos used in docs/tests
Caddyfile       # TLS + webhook reverse proxy
```
