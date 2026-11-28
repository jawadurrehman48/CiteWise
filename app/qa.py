"""Retrieval + answer generation with citations and a 'not found' fallback."""
from app import config, store

SYSTEM_PROMPT = (
    "You are a careful assistant that answers questions strictly from the provided context. "
    "Cite the sources you used like [1], [2]. "
    f'If the answer is not in the context, reply exactly: "{config.NOT_FOUND_MESSAGE}" '
    "Never use outside knowledge."
)


def _call_llm(question: str, context: str) -> str:
    from openai import OpenAI

    if not (config.LLM_API_KEY and config.LLM_MODEL):
        raise RuntimeError("Set LLM_API_KEY and LLM_MODEL in your .env file.")

    client = OpenAI(api_key=config.LLM_API_KEY, base_url=config.LLM_BASE_URL)
    resp = client.chat.completions.create(
        model=config.LLM_MODEL,
        temperature=0,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
        ],
    )
    return resp.choices[0].message.content.strip()


def answer(question: str, llm=_call_llm, session: str | None = None) -> dict:
    """Returns {"answer": str, "sources": [...], "found": bool}. `llm` is injectable for tests."""
    hits = store.search(question, session=session)

    # Fallback 1: nothing relevant retrieved -> don't even call the LLM
    if not hits or hits[0]["distance"] > config.MAX_DISTANCE:
        return {"answer": config.NOT_FOUND_MESSAGE, "sources": [], "found": False}

    relevant = [h for h in hits if h["distance"] <= config.MAX_DISTANCE]
    context = "\n\n".join(
        f"[{i}] ({h['source']}, p.{h['page']}) {h['text']}"
        for i, h in enumerate(relevant, start=1)
    )
    text = llm(question, context)

    # Fallback 2: the model itself says it isn't in the documents
    if config.NOT_FOUND_MESSAGE.lower().rstrip(".") in text.lower():
        return {"answer": config.NOT_FOUND_MESSAGE, "sources": [], "found": False}

    sources = [
        {
            "id": i,
            "file": h["source"],
            "page": h["page"],
            "snippet": h["text"][:300],
            "distance": round(h["distance"], 3),
        }
        for i, h in enumerate(relevant, start=1)
    ]
    return {"answer": text, "sources": sources, "found": True}
