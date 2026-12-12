# Mini Task/Ticket Tracker

A full-stack ticket tracker built with FastAPI, SQLite, Pydantic, Streamlit, and pytest.

## Setup

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Never commit `.env`, `.venv/`, or `*.db` files.

## Run the API

```bash
uvicorn app.main:app --reload
```

Open FastAPI docs at http://127.0.0.1:8000/docs.

## Run the UI

Use a second terminal:

```bash
.venv\Scripts\Activate.ps1
streamlit run ui/streamlit_app.py
```

Open http://localhost:8501.

## Run tests

```bash
pytest -v
```

The tests use `tmp_path`, so they do not modify the application database.

## API endpoints

- `GET /health`
- `POST /tickets`
- `GET /tickets` with optional `priority` and `status` filters
- `PATCH /tickets/{ticket_id}`

## Demo

Show ticket creation and status updates in Streamlit, use Swagger under `/docs`, and run `pytest -v`. The implementation keeps SQL in `app/db.py` and API validation in Pydantic schemas, so route code remains small and focused.
