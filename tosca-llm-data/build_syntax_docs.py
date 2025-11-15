import csv
import json
from pathlib import Path

CSV_PATH = Path("Tosca.csv")
OUT_PATH = Path("syntax_docs.json")

def main():
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"CSV not found: {CSV_PATH}")

    docs = []
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            category = row.get("Category", "").strip()
            item = row.get("Item/Feature", "").strip()
            syntax = row.get("Syntax/Command/Value", "").strip()
            desc = row.get("Description/Notes", "").strip()
            page = row.get("Source Page", "").strip()

            # Build a nice text block for retrieval + LLM
            text_parts = []
            if category:
                text_parts.append(f"Category: {category}")
            if item:
                text_parts.append(f"Item/Feature: {item}")
            if syntax:
                text_parts.append(f"Syntax/Command/Value: {syntax}")
            if desc:
                text_parts.append(f"Description/Notes: {desc}")
            if page:
                text_parts.append(f"Source Page: {page}")

            text = "\n".join(text_parts)
            if not text.strip():
                continue

            docs.append({
                "id": f"syntax_{i}",
                "category": category,
                "item": item,
                "syntax": syntax,
                "description": desc,
                "page": page,
                "text": text,
            })

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(docs, f, indent=2, ensure_ascii=False)

    print(f"Saved {len(docs)} syntax docs to {OUT_PATH}")

if __name__ == "__main__":
    main()

