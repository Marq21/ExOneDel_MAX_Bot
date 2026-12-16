# ExOneDel MAX Bot

> Logistics automation bot for the **MAX messenger**. Recognizes Ozon / Wildberries
> pickup codes from photos and routes them to the right delivery team chats.

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)
![Caddy](https://img.shields.io/badge/Caddy-1F88C0?logo=caddy&logoColor=white)
![Tests](https://img.shields.io/badge/tests-pytest-0A9EDC?logo=pytest&logoColor=white)

🔗 **Sibling project:** [ExOneDeliveryBot](https://github.com/Marq21/ExOneDeliveryBot) — the Telegram version of the same product.

## Why

Delivery teams manually collect codes for picking up orders from marketplaces: customers send photos to staff, who then relay them into work chats.
This process is slow and prone to errors.
This bot completely eliminates the need for human involvement — it is a **commercial product currently used on a daily basis by the delivery service at ExOne**.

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
| Language | Python |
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

Caddy terminates TLS and reverse-proxies MAX webhooks to the bot
(see `Caddyfile` and `docker-compose.yml`).

