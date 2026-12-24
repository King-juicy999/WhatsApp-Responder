---
name: whatsapp-responder
description: A FastAPI service that sends automated replies to WhatsApp messages during sleep hours.
metadata:
  type: project
---

**Stack:**
- Python 3.11+
- FastAPI
- Uvicorn
- SQLite
- httpx

**Goal:**
Automatically reply to direct WhatsApp messages during configured sleep hours using the Meta Graph API, while respecting cooldowns, bypass keywords, and whitelists.

**Status:**
- Initial project setup started.
- Need to implement FastAPI app, config, DB helpers, and webhook logic.

**Known Issues/Constraints:**
- Must handle midnight crossover (e.g., 23:00-07:00).
- Must avoid replying to groups, status updates, or echoes.
- Rolling cooldown of 8 hours.
- Configurable via environment variables.

**To apply:**
Follow the instructions in README.md to configure .env and run the service.
[[project-rules]]
