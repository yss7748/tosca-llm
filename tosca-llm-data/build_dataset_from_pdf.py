from pypdf import PdfReader
from pathlib import Path
import json
import re

PDF_PATH = Path("Tosca.pdf")
OUT_PATH = Path("docs.json")

def clean_text(text: str) -> str:
    if not text:
        return ""
    text = text.replace("\u00a0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n\s*\n+", "\n\n", text)
    return text.strip()

def chunk_text(text: str, max_len: int = 1000):
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks = []
    current = ""

    for p in paragraphs:
        if len(current) + len(p) + 2 <= max_len:
            current = current + ("\n\n" if current else "") + p
        else:
            if current:
                chunks.append(current)
            current = p
    if current:
        chunks.append(current)
    return chunks

def main():
    if not PDF_PATH.exists():
        raise FileNotFoundError(f"PDF not found: {PDF_PATH}")

    reader = PdfReader(str(PDF_PATH))

    docs = []
    doc_id = 0

    for i, page in enumerate(reader.pages):
        raw = page.extract_text()
        text = clean_text(raw)
        if not text:
            continue

        chunks = chunk_text(text, max_len=1200)
        for chunk in chunks:
            docs.append({
                "id": f"page_{i+1}_chunk_{doc_id}",
                "page": i + 1,
                "text": chunk
            })
            doc_id += 1

    with open(OUT_PATH, "w") as f:
        json.dump(docs, f, indent=2)

    print(f"Saved {len(docs)} chunks to {OUT_PATH}")

if __name__ == "__main__":
    main()

