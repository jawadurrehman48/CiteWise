# Document Q&A Chatbot with Citations (RAG)

Upload PDFs, ask questions in plain English, and get answers that cite the **exact file and page**.
If the answer isn't in the documents, the bot says so instead of guessing.

> Add a screenshot or GIF of the app here: `docs/demo.gif`
> Add your Loom link here: `[Watch the 2-minute demo](...)`

## Features
- Page-level citations with the matching text snippet
- "Not found" fallback (retrieval-distance threshold + strict prompt)
- Local embeddings (sentence-transformers) and a persistent Chroma vector store
- FastAPI backend and a Streamlit chat UI
- Works with any OpenAI-compatible LLM API (Gemini, OpenAI, Groq...)
- Evaluation script with a 20-question test set
- Docker Compose setup

## Architecture
```
PDF -> pdfplumber (tables + text; pypdf fallback) -> chunks (800 chars, 150 overlap, keep file+page)
    -> embeddings (all-MiniLM-L6-v2) -> Chroma (cosine)

Question -> embed -> top-5 chunks -> distance check -> LLM (answer only from context)
         -> answer + [1][2] citations + sources (file, page, snippet)
```

## Quick start
```bash
python -m venv venv
venv\Scripts\Activate.ps1            # Windows PowerShell
pip install -r requirements.txt
copy .env.example .env               # then edit .env: LLM_API_KEY, LLM_MODEL

uvicorn app.main:app --reload        # terminal 1 (API on :8000)
streamlit run ui.py                  # terminal 2 (UI on :8501)
```

### Docker
```bash
docker compose up --build
```
UI: http://localhost:8501, API docs: http://localhost:8000/docs

## Evaluation
Results on my test set (`eval/questions.json`, N questions over [your sample PDFs]):

| Metric | Result |
|---|---|
| Retrieval hit rate (expected page in top-5) | _fill in_ |
| Fallback accuracy (unanswerable refused) | _fill in_ |

Run: `python -m eval.run_eval`

## Known limitations
- Table extraction uses pdfplumber; complex or scanned tables may still extract imperfectly. Scanned PDFs need OCR (not included).
- Fixed-size chunking; semantic chunking and reranking are possible upgrades

## Tech stack
Python, FastAPI, Chroma, sentence-transformers, Streamlit, Docker
