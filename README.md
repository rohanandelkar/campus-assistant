# Campus Assistant

A campus Q&A pilot that answers from approved college PDFs and cites the document, page, and publication date. It prefers the newest relevant evidence and abstains when it cannot retrieve sufficiently relevant material.

## Local development

1. Copy `.env.example` to `.env`.
2. Run `docker compose up --build`.
3. Set a strong `INGEST_API_KEY` in `.env`, then open `http://localhost:3000`; the API is at `http://localhost:8000`.
4. A trusted curator enters that key in the UI to upload an approved PDF. The API also accepts `POST /documents` with the `X-Ingest-Key` header and multipart fields `file`, `document_date` (`YYYY-MM-DD`), and `is_official` (`true`).

The first embedding request downloads `sentence-transformers/all-MiniLM-L6-v2`. PostgreSQL stores 384-dimensional vectors using pgvector. Hosted answer generation is disabled unless both `LLM_BASE_URL` and `LLM_API_KEY` are configured. When enabled, only retrieved excerpts and the user's question are sent to the configured OpenAI-compatible endpoint.

## API

- `POST /documents`: ingest one approved PDF. Non-official documents are rejected.
- `POST /questions`: ask a question; response includes answer, citations, and whether newer evidence took precedence.
- `GET /health`: process health.

The API stores extracted PDF text and metadata; upload only documents you are permitted to use. Ingestion requires a curator key; never expose or commit it. The current recency policy ranks the newest publication date among relevant retrieved passages. It cannot infer an undocumented supersession relationship; verify dates and supersession in source documents during pilot curation.

## Tests

Run `cd backend && python -m pytest`.

The included tests cover chunk metadata, citation formatting, ingestion-key enforcement, and abstention behavior. They are not an evaluation of answer quality. The benchmark runner compares fixed-size and heading-aware chunking against a JSONL set with `question`, `expected_sources` (PDF filenames), and `out_of_scope` fields, plus a JSON map of PDF filenames to publication dates. Run it with `cd backend && python -m app.evaluate --documents /path/to/approved-pdfs --questions /path/to/questions.jsonl --document-dates /path/to/document-dates.json`. It reports top-five source recall, citation accuracy after the same newest-relevant-source rule used by the API, and out-of-scope refusal accuracy. Collect and label real questions with college staff before reporting pilot results; no benchmark results are claimed by this scaffold.

## Free-tier deployment

The deployment target is Vercel (frontend), Render (FastAPI Docker service), and Neon (PostgreSQL with pgvector). Free plans can sleep, have usage limits, and may change; this is a pilot setup, not an availability guarantee. The Render blueprint sets `CORS_ORIGINS=*` because the question endpoint is public and stateless; the document-ingestion endpoint remains protected by a generated curator key.

1. Create a Neon project and copy its pooled or direct connection URL. The API accepts `postgresql://` and converts it to the psycopg 3 SQLAlchemy driver automatically.
2. In Render, create a Blueprint from this repository and provide the Neon URL as `DATABASE_URL`. Render generates `INGEST_API_KEY`; do not share or commit it.
3. In Vercel, import this repository and set the project root to `web`. Set `NEXT_PUBLIC_API_URL` to the Render service URL (for example, `https://campus-assistant-api.onrender.com`).
4. Once both services are deployed, upload only approved documents using the curator key shown in Render's environment settings.

The sentence-transformers model is downloaded when the first question or document is processed. Render's free service may not have enough memory for PyTorch and the model; if it exits during model loading, stop and choose a smaller ONNX embedding runtime or a hosting plan with sufficient memory before proceeding. No paid resources should be enabled without explicit approval.

For production, restrict CORS to the Vercel origin, add authentication and rate limits for questions, and use managed backups and monitoring. Never commit `.env`, API keys, or student data.
