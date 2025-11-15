import json
import re
from pathlib import Path

DOCS_PATH = Path(__file__).parent / "docs.json"
SYNTAX_PATH = Path(__file__).parent / "syntax_docs.json"
FEEDBACK_PATH = Path(__file__).parent / "feedback_docs.json"

def _tokenize(text: str):
    return [t for t in re.split(r"[^a-zA-Z0-9_]+", text.lower()) if t]

RAW_DOCS = []

# 1) Feedback docs (highest priority)
if FEEDBACK_PATH.exists():
    with open(FEEDBACK_PATH, "r", encoding="utf-8") as f:
        fb_docs = json.load(f)
        for d in fb_docs:
            RAW_DOCS.append({
                "id": d.get("id"),
                "page": None,
                "text": d["text"],
                "source": "feedback",
            })

# 2) Syntax docs
if SYNTAX_PATH.exists():
    with open(SYNTAX_PATH, "r", encoding="utf-8") as f:
        syntax_docs = json.load(f)
        for s in syntax_docs:
            RAW_DOCS.append({
                "id": s.get("id"),
                "page": s.get("page"),
                "text": s["text"],
                "source": "syntax",
            })

# 3) PDF docs
if DOCS_PATH.exists():
    with open(DOCS_PATH, "r", encoding="utf-8") as f:
        pdf_docs = json.load(f)
        for p in pdf_docs:
            RAW_DOCS.append({
                "id": p.get("id"),
                "page": p.get("page"),
                "text": p["text"],
                "source": "pdf",
            })

DOCS = []
for rec in RAW_DOCS:
    text = rec.get("text", "")
    tokens = _tokenize(text)
    DOCS.append({
        "id": rec.get("id"),
        "page": rec.get("page"),
        "source": rec.get("source", "pdf"),
        "text": text,
        "tokens": tokens,
    })

print(f"Loaded {len(DOCS)} Tosca docs (feedback + syntax + pdf).")

def get_context(question: str, top_k: int = 7) -> str:
    q_tokens = set(_tokenize(question))
    scores = []

    for doc in DOCS:
        overlap = len(q_tokens.intersection(set(doc["tokens"])))
        scores.append(overlap)

    ranked_indices = sorted(range(len(DOCS)), key=lambda i: scores[i], reverse=True)
    top_indices = [i for i in ranked_indices[:top_k] if scores[i] > 0] or ranked_indices[:1]

    snippets = []
    for i in top_indices:
        d = DOCS[i]
        src = d.get("source", "pdf")
        page = d.get("page")
        header_parts = []
        if src == "feedback":
            header_parts.append("[User Correction]")
        elif src == "syntax":
            header_parts.append("[Syntax Table]")
        else:
            header_parts.append("[PDF]")

        if page:
            header_parts.append(f"Page {page}")
        header = " ".join(header_parts)
        snippets.append(header + "\n" + d["text"])

    return "\n\n---\n\n".join(snippets)

