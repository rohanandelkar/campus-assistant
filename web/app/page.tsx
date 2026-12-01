"use client";

import { FormEvent, useState } from "react";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

type Citation = {
  document_name: string;
  page_number: number;
  publication_date: string;
};

type Answer = {
  answer: string;
  citations: Citation[];
  newer_source_preferred: boolean;
  abstained: boolean;
};

export default function Home() {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<Answer | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [documentDate, setDocumentDate] = useState("");
  const [ingestKey, setIngestKey] = useState("");
  const [uploadMessage, setUploadMessage] = useState("");

  async function ask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setAnswer(null);
    try {
      const response = await fetch(`${API_URL}/questions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });
      if (!response.ok) throw new Error((await response.json()).detail ?? "Could not answer question.");
      setAnswer(await response.json());
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not reach the assistant.");
    } finally {
      setBusy(false);
    }
  }

  async function upload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file || !documentDate || !ingestKey) return;
    setUploadMessage("");
    setError("");
    const body = new FormData();
    body.append("file", file);
    body.append("document_date", documentDate);
    body.append("is_official", "true");
    try {
      const response = await fetch(`${API_URL}/documents`, {
        method: "POST",
        headers: { "X-Ingest-Key": ingestKey },
        body,
      });
      if (!response.ok) throw new Error((await response.json()).detail ?? "Upload failed.");
      const result = await response.json();
      setUploadMessage(`Added ${result.name} (${result.chunks} searchable passages).`);
      setFile(null);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not upload the document.");
    }
  }

  return (
    <main className="shell">
      <header>
        <p className="eyebrow">OFFICIAL COLLEGE DOCUMENTS</p>
        <h1>Campus Assistant</h1>
        <p>Get answers grounded in approved notices, circulars, and syllabi—with source pages.</p>
      </header>

      <section className="panel">
        <h2>Ask a question</h2>
        <form onSubmit={ask}>
          <label htmlFor="question">What do you need to know?</label>
          <textarea
            id="question"
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="When is the scholarship form due?"
            minLength={3}
            maxLength={1000}
            required
          />
          <button disabled={busy}>{busy ? "Searching documents…" : "Ask"}</button>
        </form>
        {answer && (
          <div className="answer" aria-live="polite">
            <p>{answer.answer}</p>
            {answer.newer_source_preferred && <p className="notice">A newer relevant document took precedence.</p>}
            {answer.citations.length > 0 && (
              <>
                <h3>Sources</h3>
                <ul>
                  {answer.citations.map((citation, index) => (
                    <li key={`${citation.document_name}-${citation.page_number}-${index}`}>
                      {citation.document_name}, page {citation.page_number}, dated {citation.publication_date}
                    </li>
                  ))}
                </ul>
              </>
            )}
          </div>
        )}
      </section>

      <section className="panel">
        <h2>Add an approved PDF</h2>
        <p className="muted">Only upload documents you are permitted to share. Publication date is required for recency handling.</p>
        <form onSubmit={upload}>
          <label htmlFor="ingest-key">Curator ingestion key</label>
          <input id="ingest-key" type="password" autoComplete="off" value={ingestKey} onChange={(event) => setIngestKey(event.target.value)} required />
          <label htmlFor="pdf">PDF document</label>
          <input id="pdf" type="file" accept="application/pdf,.pdf" onChange={(event) => setFile(event.target.files?.[0] ?? null)} required />
          <label htmlFor="date">Document publication date</label>
          <input id="date" type="date" value={documentDate} onChange={(event) => setDocumentDate(event.target.value)} required />
          <button disabled={!file || !documentDate || !ingestKey}>Upload approved document</button>
        </form>
        {uploadMessage && <p className="success" role="status">{uploadMessage}</p>}
      </section>
      {error && <p className="error" role="alert">{error}</p>}
      <footer>Answers can be incomplete. Verify important deadlines against the cited official source.</footer>
    </main>
  );
}
