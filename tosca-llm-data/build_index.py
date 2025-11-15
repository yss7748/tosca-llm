import json
import re

def tokenize(text: str):
    # lowercase + split on non-letters/numbers
    return [t for t in re.split(r"[^a-zA-Z0-9_]+", text.lower()) if t]

docs = []

with open("tosca_qa.jsonl", "r") as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        rec = json.loads(line)
        text = rec["instruction"] + "\n\n" + rec["output"]
        tokens = tokenize(text)
        docs.append({"text": text, "tokens": tokens})

if not docs:
    raise ValueError("No records found in tosca_qa.jsonl")

with open("docs.json", "w") as f:
    json.dump(docs, f)

print(f"Saved {len(docs)} Tosca docs to docs.json")

