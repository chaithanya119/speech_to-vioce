# 🎙️ Real-time Speech to Text (Hindi + English)

Python **FastAPI** + **PostgreSQL** + **faster-whisper** (open-source Whisper, self-hosted).
Speak in Hindi, English or a mix; text appears live; finals are saved to Postgres; dashboard has full CRUD + search + pagination.

```
Browser mic → AudioWorklet (16 kHz PCM16) → WebSocket /ws/transcribe
            → faster-whisper (partial every ~1.5s, final on silence) → PostgreSQL
Dashboard  ⇄ REST /api/transcriptions (GET / POST / PUT / DELETE)
```

## Run option A — Docker (easiest)
Install Docker Desktop, then in this folder:
```bash
docker compose up --build
```
Open http://localhost:8000 (first start downloads the Whisper model, ~500 MB for `small`; wait for `[stt] model ready` in logs).

## Run option B — From scratch, no Docker
1. Install **Python 3.10+** and **PostgreSQL 14+**.
2. Create the DB:
   ```bash
   # Linux/mac
   psql -U postgres -c "CREATE DATABASE speech_db;"
   # Windows: open "SQL Shell (psql)" and run: CREATE DATABASE speech_db;
   ```
3. Setup + run:
   ```bash
   python -m venv .venv
   source .venv/bin/activate          # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   cp .env.example .env               # Windows: copy .env.example .env
   # edit .env -> set DATABASE_URL user/password to match your Postgres
   uvicorn app.main:app --reload
   ```
4. Open http://localhost:8000 → allow mic → **Start recording**.

Tables are created automatically on startup.

## Config (`.env`)
| Var | Meaning |
|---|---|
| `WHISPER_MODEL` | `tiny/base/small/medium/large-v3`. Use `small`+ for decent Hindi; `base` for low RAM |
| `SILENCE_SECONDS` | pause length that ends a sentence (default 0.9) |
| `SILENCE_RMS` | mic sensitivity; raise if noisy room, lower if quiet mic |
| `PARTIAL_EVERY_SECONDS` | how often live partial text updates |
| `WHISPER_INITIAL_PROMPT` | hint text to bias toward Hinglish |

Language dropdown: **Auto** (detects per sentence), **Hindi/Hinglish**, **English**. For code-mixed speech where auto flips wrong, pick Hindi/Hinglish.

## API
| Method | Path | |
|---|---|---|
| GET | `/api/transcriptions?search=&limit=&offset=` | list |
| POST | `/api/transcriptions` | create `{text, language?}` |
| GET | `/api/transcriptions/{id}` | read |
| PUT | `/api/transcriptions/{id}` | update |
| DELETE | `/api/transcriptions/{id}` | delete |
| WS | `/ws/transcribe?lang=auto\|hi\|en` | streaming |

Interactive docs: http://localhost:8000/docs

## Tests
```bash
pip install pytest httpx
DATABASE_URL=sqlite:///./test.db PRELOAD_MODEL=false pytest -q
```

## Push to GitHub
```bash
git init && git add . && git commit -m "Real-time speech to text"
git branch -M main
git remote add origin https://github.com/<your-username>/speech-to-text.git
git push -u origin main
```

## Deploy (needs HTTPS for mic access)
Whisper needs RAM: use a VM with **≥2 GB** (`WHISPER_MODEL=base`) or **≥4 GB** (`small`).
- **Easiest:** Render / Railway / Fly.io "Docker" service + managed Postgres. Set `DATABASE_URL` (`postgresql+psycopg2://...`) and `WHISPER_MODEL`.
- **VM (AWS EC2 / DigitalOcean):** install Docker, `git clone`, `docker compose up -d --build`, put Caddy/Nginx in front for HTTPS + WebSocket support (e.g. `caddy reverse-proxy --from yourdomain.com --to :8000`).
- Free tiers with 512 MB RAM will crash loading Whisper.
