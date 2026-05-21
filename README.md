# PEA Agent (Project Extension Agent)

Automated project-extension monitoring for the **ITC Infotech Hackathon 2026**. The PEA agent reads RIS and SO Excel data, flags projects nearing end dates, sends reminder emails to PMs/DMs, and exposes results through a FastAPI backend and React dashboard.

Built with **Python**, **FastAPI**, **APScheduler**, **pandas**, and a **React + Vite** UI. The rule engine is fully deterministic—no LLM or external AI APIs.

## Features

- **Rule-based pipeline** — Flags active projects at 30 / 15 / 7 days before end date, or when overdue.
- **SMTP reminders** — Sends templated emails to project managers; delivery manager CC’d in production mode.
- **Test mode** — Routes all mail to a single test inbox with a per-run send cap so you can demo safely.
- **Daily cron** — APScheduler runs the agent automatically at a configurable time.
- **REST API** — Trigger runs and fetch extension pending, bench forecast, and email log data.
- **Dashboard UI** — React app with extension pending, bench forecast, and email log tabs.

## Project structure

```
Agent_Masters/
├── api.py                 # FastAPI app and REST endpoints
├── server.py              # Uvicorn entry point + APScheduler cron
├── requirements.txt       # Python dependencies
├── .env.example           # Environment template (copy to .env)
├── data/
│   ├── ris_data.xlsx      # RIS (projects + employee allocations)
│   └── so_data.xlsx       # Staffing orders
└── agents/
    ├── pea_agent/         # Core agent (load, rules, email, dashboards)
    └── ui/                # React + Vite frontend
```

## Prerequisites

- **Python 3.10+**
- **Node.js 18+** (for the UI only)
- Excel input files in `data/` (sample files are included)
- SMTP credentials (e.g. Gmail App Password) if you want real email delivery

## Quick start

### 1. Python backend

```bash
cd d:\Agent_Masters
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux

pip install -r requirements.txt
cp .env.example .env            # then edit .env with your values
python server.py
```

API base URL: **http://localhost:8000** (or your `HOST` / `PORT`).

Interactive docs: **http://localhost:8000/docs**

### 2. React UI (optional)

In a second terminal:

```bash
cd agents/ui
npm install
npm run dev
```

Open **http://localhost:5173**. Vite proxies `/api` to `http://localhost:8000`.

## Environment variables

Copy `.env.example` to `.env` and configure:

| Variable | Description | Default |
|----------|-------------|---------|
| `RIS_CSV_PATH` | Path to RIS Excel file | `data/ris_data.xlsx` |
| `SO_CSV_PATH` | Path to SO Excel file | `data/so_data.xlsx` |
| `SMTP_HOST` | SMTP server hostname | `smtp.gmail.com` |
| `SMTP_PORT` | SMTP port | `587` |
| `SMTP_USE_TLS` | Use STARTTLS (`true` / `false`) | `true` |
| `SMTP_USER` | SMTP login username | — |
| `SMTP_PASSWORD` | SMTP password or app password | — |
| `SENDER_EMAIL` | From address on outgoing mail | — |
| `TEST_MODE` | Redirect all mail to `TEST_EMAIL` | `true` in example |
| `TEST_EMAIL` | Inbox used when test mode is on | — |
| `MAX_TEST_EMAILS` | Max sends per run in test mode | `3` |
| `CRON_HOUR` | Hour for daily scheduled run (0–23) | `8` |
| `CRON_MINUTE` | Minute for daily scheduled run (0–59) | `0` |
| `HOST` | Bind address for uvicorn | `0.0.0.0` |
| `PORT` | HTTP port | `8000` |

**Test mode:** With `TEST_MODE=true`, emails go only to `TEST_EMAIL`, CC is disabled, and at most `MAX_TEST_EMAILS` messages are sent per run. Set `TEST_MODE=false` only when you intend to email real PM/DM addresses from the dataset.

**Security:** Never commit `.env`. `.env.example` contains placeholders only.

## API endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/health` | Health check |
| `GET` | `/api/config` | Safe config (`test_mode`, `test_email`) — no secrets |
| `POST` | `/api/run` | Run the full agent pipeline |
| `GET` | `/api/metadata` | Metadata from the last run |
| `GET` | `/api/extension-pending` | Projects flagged for extension |
| `GET` | `/api/bench-forecast` | Bench forecast rows for flagged projects |
| `GET` | `/api/email-log` | Email dispatch log from the last run |

Example — trigger a run:

```bash
curl -X POST http://localhost:8000/api/run
```

## How the agent works

1. **Load** — Reads RIS (projects + allocations) and SO (staffing orders) from Excel.
2. **Rules** — Keeps active projects whose end date is within 30 days, 15 days, 7 days, or overdue.
3. **Reminders** — Sends one email per flagged project (subject/body from templates in `agents/pea_agent/prompts.py`).
4. **Dashboards** — Builds extension-pending and bench-forecast views for the API/UI.

Scheduled runs use the same pipeline via `POST /api/run` logic inside `server.py`.

## Troubleshooting

| Issue | What to check |
|-------|----------------|
| `404` on `/api/run` | `RIS_CSV_PATH` / `SO_CSV_PATH` exist and are valid Excel files |
| SMTP auth errors | App password, `SMTP_USER`, and `SENDER_EMAIL` aligned (Gmail) |
| No emails in test mode | `TEST_EMAIL` set; throttle — only `MAX_TEST_EMAILS` sent per run |
| UI cannot reach API | Backend running on port 8000; use `npm run dev` so the Vite proxy works |

## License

Hackathon / internal use — ITC Infotech Hackathon 2026.
