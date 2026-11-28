# 📄 CiteWise: Document Q&A with Page-Level Citations
 
> Upload PDFs, ask questions in plain English, and get answers that point to the **exact file and page**.
> If the answer isn't in your documents, CiteWise says so instead of guessing.
 
**[▶ Live demo](https://citewisee.streamlit.app)** 
 

 
---
 
## Why this exists
Chatbots that answer from documents often sound confident while making things up. CiteWise is built around trust:
 
- **Every answer cites its sources** (file, page and the matching text).
- **It refuses when it doesn't know.** A retrieval-distance check plus a strict prompt stop it from answering from outside knowledge.
- **It's measured, not just demoed.** A 20-question evaluation set checks retrieval accuracy and refusal behavior.
## Features
- 📑 Page-level citations with highlighted source snippets
- 🚫 "Not found" fallback for questions the documents don't answer
- 📊 Table-aware PDF extraction (pdfplumber), so fee schedules, grading scales and similar tables stay readable
- 🔒 Per-visitor sessions: each user's documents are private to their session
- 🧪 Built-in evaluation script (retrieval hit rate and refusal accuracy)
- 🔌 Works with any OpenAI-compatible LLM API (Gemini, OpenAI, Groq, and others)
- 🐳 Docker Compose setup, plus a FastAPI backend if you want an API
## How it works
```mermaid
flowchart LR
    A[PDF upload] --> B[Extract text and tables per page]
    B --> C[Chunk 800 chars, 150 overlap, keep file + page]
    C --> D[Embed with all-MiniLM-L6-v2]
    D --> E[(Chroma vector store)]
    Q[Question] --> F[Embed question]
    F --> G[Top-K similar chunks]
    E --> G
    G --> H{Best match close enough?}
    H -- No --> I["I couldn't find this in the uploaded documents."]
    H -- Yes --> J[LLM answers only from the context]
    J --> K[Answer with citations and source pages]
```
 
## Tech stack
| Layer | Tools |
|---|---|
| Language | Python 3.11+ |
| PDF parsing | pdfplumber (tables), pypdf (fallback) |
| Embeddings | sentence-transformers (`all-MiniLM-L6-v2`, runs locally and free) |
| Vector store | Chroma (cosine similarity) |
| LLM | Any OpenAI-compatible API (tested with Gemini) |
| UI | Streamlit |
| API (optional) | FastAPI |
| Packaging | Docker, Docker Compose |
 
## Try it
**Live:** open the demo link above. Use the included fictional sample document: `data/sample/LIT_Student_Handbook_2026.pdf`.
 
Good questions to try:
- *What percentage of tuition is refunded within the first 2 weeks?*
- *How much does a single hostel room cost per semester?*
- *What is the weather in Lahore in July?* (expected: "I couldn't find this in the uploaded documents.")
> The sample handbook is entirely fictional and created for demonstration. Please don't upload confidential documents to the public demo.
 
## Run locally
```bash
git clone https://github.com/jawadurrehman48/CiteWise.git
cd CiteWise
 
python -m venv venv
# Windows PowerShell:  venv\Scripts\Activate.ps1
# macOS / Linux:       source venv/bin/activate
 
pip install -r requirements.txt
 
# create your settings file
# Windows: copy .env.example .env      macOS / Linux: cp .env.example .env
# then edit .env and add your own LLM_API_KEY and LLM_MODEL
 
streamlit run streamlit_app.py
```
 
### Optional: separate API + UI
```bash
uvicorn app.main:app --reload     # API on :8000 (docs at /docs)
streamlit run ui.py               # UI on :8501
```
 
### Docker
```bash
docker compose up --build
```
 
## Configuration (`.env`)
| Variable | Purpose | Example |
|---|---|---|
| `LLM_BASE_URL` | OpenAI-compatible endpoint | `https://generativelanguage.googleapis.com/v1beta/openai/` |
| `LLM_API_KEY` | Your provider key (**never commit this**) | |
| `LLM_MODEL` | Model name from your provider's docs | |
| `TOP_K` | Chunks retrieved per question | `5` |
| `MAX_DISTANCE` | Cosine-distance cutoff. A best match worse than this triggers "not found". Tune it with the evaluation script. | `0.7` |
 
## Evaluation
`eval/questions.json` contains 20 questions over the sample handbook: 15 answerable (with the expected page) and 5 unanswerable.
 
```bash
python -m eval.run_eval
```
 
| Metric | Result |
|---|---|
| Retrieval hit rate (expected page in top-K) | **X / 15** |
| Fallback accuracy (unanswerable questions refused) | **X / 5** |
| Answerable questions wrongly blocked by the threshold | **X** |
 
*Settings: `TOP_K=5`, `MAX_DISTANCE=0.7`.*
 
## Project structure
```
app/
  ingest.py     PDF -> page-aware chunks (tables handled separately)
  store.py      embeddings + Chroma (per-session filtering)
  qa.py         retrieval, distance check, LLM answer, citation filtering
  main.py       optional FastAPI backend
streamlit_app.py   single-process UI (used for the live demo)
ui.py              UI for the FastAPI backend
eval/              evaluation questions and runner
data/sample/       fictional sample PDF
scripts/           helper to inspect extraction output
```
 
## Design decisions
- **Citations come from retrieval metadata**, not from the model's memory. File and page are stored with every chunk, and only the sources the answer actually cites are shown.
- **Two layers of "I don't know"**: a distance threshold blocks unrelated questions before the LLM runs (saving cost), and the prompt forces a fixed refusal when the context doesn't contain the answer.
- **Tables are chunked by whole rows** with the header repeated, so a retrieved chunk is still understandable on its own.
- **Local embeddings** keep the project free to run and avoid sending document text to a second vendor.
## Known limitations
- Scanned PDFs need OCR, which isn't included.
- Complex or merged-cell tables may still extract imperfectly.
- Vague instructions like "summarize this" or "review the document" aren't matched well by similarity search.
- Fixed-size chunking. Semantic chunking and reranking would likely improve retrieval.
## Roadmap
- [ ] Summary mode for whole-document questions
- [ ] Hybrid search (BM25 + embeddings) and reranking
- [ ] OCR for scanned PDFs
- [ ] DOCX and TXT support
- [ ] Streaming answers
## Author
**Jawad Ur Rehman**, Computer Science graduate focused on AI automation: LLM chatbots, RAG systems and data pipelines.
[GitHub](https://github.com/jawadurrehman48) · [Upwork](ADD-YOUR-UPWORK-PROFILE-LINK) · [LinkedIn](https://linkedin.com/in/jawadurrehman48)
 
