import json
from pathlib import Path
import time

FEEDBACK_PATH = Path(__file__).parent / "feedback_docs.json"

def load_feedback():
    if not FEEDBACK_PATH.exists():
        return []
    with open(FEEDBACK_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def save_feedback(docs):
    with open(FEEDBACK_PATH, "w", encoding="utf-8") as f:
        json.dump(docs, f, indent=2, ensure_ascii=False)

def add_feedback(question: str, correct_answer: str):
    docs = load_feedback()
    doc_id = f"fb_{int(time.time())}_{len(docs)}"
    text = f"User correction for question:\n{question}\n\nCorrect Tosca answer:\n{correct_answer}"
    docs.append({
        "id": doc_id,
        "text": text,
        "source": "feedback"
    })
    save_feedback(docs)
    return doc_id

