import os

import requests
import streamlit as st

API = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="Document Q&A", page_icon="📄", layout="wide")
st.title("📄 Document Q&A with citations")
st.caption("Upload PDFs, ask questions, and see exactly which page each answer came from.")

# ---------- Sidebar: documents ----------
with st.sidebar:
    st.header("Documents")
    uploaded = st.file_uploader("Upload PDF(s)", type="pdf", accept_multiple_files=True)
    if uploaded and st.button("Index documents", type="primary"):
        for f in uploaded:
            with st.spinner(f"Indexing {f.name}..."):
                r = requests.post(
                    f"{API}/upload", files={"file": (f.name, f.getvalue(), "application/pdf")}
                )
            if r.ok:
                st.success(f"{f.name}: {r.json()['chunks_indexed']} chunks indexed")
            else:
                st.error(f"{f.name}: {r.json().get('detail', r.text)}")

    try:
        docs = requests.get(f"{API}/documents", timeout=5).json()["documents"]
    except Exception:
        docs = []
        st.error("API not reachable. Is the backend running?")
    st.write("**Indexed:**" if docs else "_No documents yet_")
    for d in docs:
        st.write(f"• {d}")

    if docs and st.button("🗑️ Clear all documents"):
        requests.delete(f"{API}/documents")
        st.session_state.pop("history", None)
        st.rerun()

# ---------- Chat ----------
if "history" not in st.session_state:
    st.session_state.history = []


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
            r = requests.post(f"{API}/ask", json={"question": q})
        if r.ok:
            data = r.json()
            st.write(data["answer"])
            if data["sources"]:
                render_sources(data["sources"])
            st.session_state.history.append(
                {"role": "assistant", "content": data["answer"], "sources": data["sources"]}
            )
        else:
            st.error(r.json().get("detail", r.text))
