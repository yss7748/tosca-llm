from fastapi import FastAPI
from pydantic import BaseModel
import json
import re
import requests

# Local LLM server config (already working)
LLM_API_URL = "http://localhost:8080/v1/chat/completions"
LLM_MODEL_NAME = "tosca-llm"

app = FastAPI()

# ----- Load docs -----
with open("docs.json", "r") as f:
    DOCS = json.load(f)

print(f"Loaded {len(DOCS)} Tosca docs.")


def tokenize(text: str):
    return [t for t in re.split(r"[^a-zA-Z0-9_]+", text.lower()) if t]


class ChatRequest(BaseModel):
    message: str
    history: list[dict] | None = None


def retrieve_context(question: str, top_k: int = 5) -> list[str]:
    q_tokens = tokenize(question)
    q_set = set(q_tokens)
    scores = []

    for doc in DOCS:
        d_tokens = doc["tokens"]
        d_set = set(d_tokens)
        overlap = len(q_set.intersection(d_set))
        scores.append(overlap)

    # Get indices of top_k docs with highest overlap
    ranked_indices = sorted(range(len(DOCS)), key=lambda i: scores[i], reverse=True)
    top_indices = [i for i in ranked_indices[:top_k] if scores[i] > 0]

    # Fallback: if no overlap, just return first doc
    if not top_indices:
        top_indices = ranked_indices[:1]

    return [DOCS[i]["text"] for i in top_indices]


def call_local_llm(system_prompt: str, user_prompt: str) -> str:
    payload = {
        "model": LLM_MODEL_NAME,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "max_tokens": 1200,
        "temperature": 0.2,
    }
    resp = requests.post(LLM_API_URL, json=payload)
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"]


@app.post("/chat")
def chat(req: ChatRequest):
    question = req.message

    # 1) Retrieve relevant Tosca snippets
    context_docs = retrieve_context(question, top_k=5)
    context = "\n\n---\n\n".join(context_docs)

    # 2) Build prompts
    system_prompt = """
You are an expert Tricentis Tosca assistant.

Rules:
- Answer specifically for Tricentis Tosca.
- First give a 2–3 line summary.
- Then give step-by-step instructions.
- Then give Tosca-specific syntaxes and module names in clear code blocks.
- If you guess something, state the assumption.
"""

    user_prompt = f"""
Use the following Tosca knowledge base snippets as context:

{context}

User question:
{question}

Answer in the requested format.
"""

    answer = call_local_llm(system_prompt, user_prompt)
    return {"answer": answer}

