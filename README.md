# AI Study Assistant
Upload study PDFs, chat with them (RAG with page references), summarize, take quizzes, use flashcards, plan and track study.

**Stack:** Streamlit, SQLAlchemy + SQLite, PyMuPDF, OpenAI Responses and Embeddings APIs.
**Architecture:** `app.py` (UI) → `services.py` (PDF, AI, security) → `db.py` (models); `config.py` reads `.env`.

## Run on Windows (Python 3.11+)
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    copy .env.example .env      (then add your API key)
    streamlit run app.py
Tables are created automatically. Tests: `python -m pytest`

## Troubleshooting
- "Demo mode": the key is missing from `.env`. Restart after adding it.
- Quota error: check billing on your OpenAI account.
- "No text found": the PDF is scanned; OCR is not supported.

## Limits and future work
Login lasts for the browser session. One chat per document. PDF export supports basic Latin text only. Long PDFs are sampled for summaries and quizzes.
Future: OCR, PostgreSQL with migrations, study-session tracking, separate service modules.

## Screenshots
Add yours here.
