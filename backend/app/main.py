from datetime import date
from pathlib import Path

import fitz
from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .answers import Evidence, build_answer
from .auth import valid_ingest_key
from .chunking import chunk_pages
from .config import settings
from .database import SessionLocal, initialize_database
from .embeddings import embed_texts
from .models import Chunk, Document


app = FastAPI(title="Campus Assistant API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",")],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-Ingest-Key"],
)


class QuestionRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)


class CitationResponse(BaseModel):
    document_name: str
    page_number: int
    publication_date: date


class QuestionResponse(BaseModel):
    answer: str
    citations: list[CitationResponse]
    newer_source_preferred: bool
    abstained: bool


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.on_event("startup")
def startup() -> None:
    initialize_database()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/documents", status_code=201)
async def ingest_document(
    file: UploadFile = File(...),
    document_date: date = Form(...),
    is_official: bool = Form(...),
    ingest_key: str | None = Header(default=None, alias="X-Ingest-Key"),
    db: Session = Depends(get_db),
) -> dict[str, int | str]:
    if not valid_ingest_key(ingest_key, settings.ingest_api_key):
        raise HTTPException(status_code=401, detail="A valid curator ingestion key is required.")
    if not is_official:
        raise HTTPException(status_code=400, detail="Only approved official documents may be ingested.")
    filename = file.filename or "uploaded.pdf"
    if Path(filename).suffix.lower() != ".pdf":
        raise HTTPException(status_code=415, detail="Only PDF documents are supported.")
    payload = await file.read(20 * 1024 * 1024 + 1)
    if len(payload) > 20 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="PDF must be 20 MB or smaller.")
    try:
        with fitz.open(stream=payload, filetype="pdf") as pdf:
            pages = [(index + 1, page.get_text()) for index, page in enumerate(pdf)]
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Could not read the uploaded PDF.") from exc
    chunks = chunk_pages(pages)
    if not chunks:
        raise HTTPException(status_code=422, detail="The PDF contains no extractable text.")

    vectors = embed_texts([chunk.text for chunk in chunks])
    document = Document(
        name=Path(filename).name,
        publication_date=document_date,
        is_official=True,
    )
    db.add(document)
    db.flush()
    db.add_all(
        Chunk(
            document_id=document.id,
            page_number=chunk.page_number,
            content=chunk.text,
            embedding=vector,
        )
        for chunk, vector in zip(chunks, vectors, strict=True)
    )
    db.commit()
    return {"document_id": document.id, "name": document.name, "chunks": len(chunks)}


@app.post("/questions", response_model=QuestionResponse)
def ask_question(request: QuestionRequest, db: Session = Depends(get_db)) -> QuestionResponse:
    query_vector = embed_texts([request.question])[0]
    distance = Chunk.embedding.cosine_distance(query_vector).label("distance")
    rows = db.execute(
        select(Chunk, Document, distance)
        .join(Document, Chunk.document_id == Document.id)
        .where(Document.is_official.is_(True))
        .order_by(distance)
        .limit(settings.retrieval_limit)
    ).all()
    evidence = [
        Evidence(
            document_name=document.name,
            publication_date=document.publication_date,
            page_number=chunk.page_number,
            content=chunk.content,
            similarity=1.0 - float(distance_value),
        )
        for chunk, document, distance_value in rows
    ]
    answer = build_answer(request.question, evidence)
    return QuestionResponse(
        answer=answer.text,
        citations=[
            CitationResponse(
                document_name=item.document_name,
                page_number=item.page_number,
                publication_date=item.publication_date,
            )
            for item in answer.citations
        ],
        newer_source_preferred=answer.newer_source_preferred,
        abstained=not bool(answer.citations),
    )
