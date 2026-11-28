import shutil

from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel

from app import config, qa, store
from app.ingest import load_chunks

app = FastAPI(title="Document Q&A (RAG) API")


class Question(BaseModel):
    question: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are supported.")
    dest = config.UPLOAD_DIR / file.filename.replace("/", "_").replace("\\", "_")
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)
    try:
        chunks = load_chunks(dest)
    except ValueError as e:
        dest.unlink(missing_ok=True)
        raise HTTPException(422, str(e))
    n = store.add_chunks(chunks)
    return {"file": dest.name, "chunks_indexed": n}


@app.post("/ask")
def ask(body: Question):
    if not body.question.strip():
        raise HTTPException(400, "Question is empty.")
    try:
        return qa.answer(body.question)
    except RuntimeError as e:
        raise HTTPException(500, str(e))


@app.get("/documents")
def documents():
    return {"documents": store.list_documents()}


@app.delete("/documents")
def clear_documents():
    store.clear_all()
    for p in config.UPLOAD_DIR.glob("*.pdf"):
        p.unlink(missing_ok=True)
    return {"status": "cleared"}
