"""Single-process version for Streamlit Community Cloud (no separate FastAPI server).

Run locally:  streamlit run streamlit_app.py
"""
import os
import sys
import tempfile
import uuid

# Chroma needs a newer SQLite than some cloud images ship; use pysqlite3 when available.
try:
    import pysqlite3  # noqa: F401

    sys.modules["sqlite3"] = sys.modules.pop("pysqlite3")
except ImportError:
    pass

import streamlit as st

# Streamlit Cloud secrets -> environment variables (must happen BEFORE importing app.config)
try:
    for _k, _v in st.secrets.items():
        if isinstance(_v, (str, int, float)):
            os.environ.setdefault(_k, str(_v))
except Exception:
    pass  # no secrets file locally: .env is used instead

os.environ.setdefault("CHROMA_DIR", os.path.join(tempfile.gettempdir(), "rag_chroma_db"))

from app import qa, store  # noqa: E402
from app.ingest import load_chunks  # noqa: E402

st.set_page_config(page_title="Document Q&A", page_icon="📄", layout="wide")

# Each visitor gets a private session id, so documents are never shared between users.
if "sid" not in st.session_state:
    st.session_state.sid = uuid.uuid4().hex
    st.session_state.history = []
SID = st.session_state.sid

st.title("📄 Document Q&A with citations")
st.caption("Upload PDFs, ask questions, and see exactly which page each answer came from.")
st.info(
    "Demo app: documents are private to your session and not kept long-term. "
    "Please don't upload confidential files.",
    icon="ℹ️",
)

# ---------- Sidebar ----------
with st.sidebar:
    st.header("Documents")
    uploaded = st.file_uploader("Upload PDF(s)", type="pdf", accept_multiple_files=True)
    if uploaded and st.button("Index documents", type="primary"):
        for f in uploaded:
            with st.spinner(f"Indexing {f.name}..."):
                tmp = os.path.join(tempfile.gettempdir(), f"{SID}_{f.name}")
                with open(tmp, "wb") as out:
                    out.write(f.getvalue())
                try:
                    chunks = load_chunks(tmp)
                    for c in chunks:
                        c["source"] = f.name  # show the original name, not the temp name
                    n = store.add_chunks(chunks, session=SID)
                    st.success(f"{f.name}: {n} chunks indexed")
                except ValueError as e:
                    st.error(f"{f.name}: {e}")
                finally:
                    os.remove(tmp)

    docs = store.list_documents(session=SID)
    st.write("**Indexed:**" if docs else "_No documents yet_")
    for d in docs:
        st.write(f"• {d}")

    if docs and st.button("🗑️ Clear my documents"):
        store.clear_session(SID)
        st.session_state.history = []
        st.rerun()


# ---------- Chat ----------
def render_sources(sources):
    with st.expander(f"Sources ({len(sources)})"):
        for s in sources:
            st.markdown(f"**[{s['id']}] {s['file']} — page {s['page']}**")
            st.caption(s["snippet"] + "...")


for msg in st.session_state.history:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])
        if msg.get("sources"):
            render_sources(msg["sources"])

if q := st.chat_input("Ask a question about your documents"):
    st.session_state.history.append({"role": "user", "content": q})
    with st.chat_message("user"):
        st.write(q)
    with st.chat_message("assistant"):
        with st.spinner("Searching documents..."):
            try:
                data = qa.answer(q, session=SID)
                st.write(data["answer"])
                if data["sources"]:
                    render_sources(data["sources"])
                st.session_state.history.append(
                    {"role": "assistant", "content": data["answer"], "sources": data["sources"]}
                )
            except Exception as e:
                st.error(f"LLM request failed ({type(e).__name__}). Please try again in a moment.")
