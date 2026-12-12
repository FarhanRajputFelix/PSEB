# Mini Task/Ticket Tracker

Ticket tracker with a Streamlit-first UI and SQLite storage. It can run without deploying a separate backend.

## Live App

https://tickettrackerapi.streamlit.app/

## Setup

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Never commit `.env`, `.venv/`, or `*.db` files.

## Run Streamlit only (recommended)

```bash
streamlit run ui/streamlit_app.py
```

Open http://localhost:8501.

## Deploy Streamlit directly (no Vercel needed)

1. Open https://share.streamlit.io/
2. Select repository `FarhanRajputFelix/PSEB`
3. Branch: `main`
4. Main file path: `assignments/assignment-1-ticket-tracker/ui/streamlit_app.py`
5. Deploy

The app uses local SQLite (`tickets.db` by default).

## Optional API mode (for FastAPI practice)

```bash
uvicorn app.main:app --reload
```

Swagger docs: http://127.0.0.1:8000/docs

## Run tests

```bash
pytest -v
```
