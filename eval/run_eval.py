"""Evaluate retrieval + fallback behaviour.

Usage (from project root, with PDFs already indexed):
    python -m eval.run_eval

Metrics:
  - Retrieval hit rate: expected page appears in top-K results (no LLM needed)
  - Fallback accuracy:  unanswerable questions are refused ("not found")
"""
import json
from pathlib import Path

from app import config, qa, store

QUESTIONS = Path(__file__).parent / "questions.json"
RESULTS = Path(__file__).parent / "results.json"


def main():
    items = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    answerable = [q for q in items if q["answerable"]]
    unanswerable = [q for q in items if not q["answerable"]]

    # ---- 1) retrieval hit rate (answerable) ----
    hits, rows = 0, []
    for q in answerable:
        res = store.search(q["question"], k=config.TOP_K)
        found = any(
            r["source"] == q["expected_file"] and r["page"] == q["expected_page"] for r in res
        )
        hits += found
        rows.append(
            {
                "question": q["question"],
                "type": "answerable",
                "retrieval_hit": found,
                "best_distance": round(res[0]["distance"], 3) if res else None,
            }
        )

    # ---- 2) fallback accuracy (unanswerable) ----
    refused = 0
    for q in unanswerable:
        out = qa.answer(q["question"])
        ok = not out["found"]
        refused += ok
        rows.append({"question": q["question"], "type": "unanswerable", "correctly_refused": ok})

    # ---- 3) wrongly refused answerable questions (threshold too strict?) ----
    wrongly_refused = sum(
        1
        for q in answerable
        if (lambda r: not r or r[0]["distance"] > config.MAX_DISTANCE)(
            store.search(q["question"], k=1)
        )
    )

    summary = {
        "retrieval_hit_rate": f"{hits}/{len(answerable)}",
        "fallback_accuracy": f"{refused}/{len(unanswerable)}",
        "answerable_wrongly_blocked_by_threshold": wrongly_refused,
        "top_k": config.TOP_K,
        "max_distance": config.MAX_DISTANCE,
    }
    RESULTS.write_text(json.dumps({"summary": summary, "rows": rows}, indent=2), encoding="utf-8")

    print(json.dumps(summary, indent=2))
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
