import requests
from tosca_kb import get_context
from feedback_store import add_feedback

API_URL = "http://localhost:8080/v1/chat/completions"
MODEL_NAME = "models/Meta-Llama-3-8B-Instruct-Q5_K_S.gguf"

SYSTEM_PROMPT = """
You are a **Tricentis Tosca expert AI**.

STYLE RULES:
- Be **short and precise**.
- Answer in **3–8 bullet points**, no long paragraphs.
- **Highlight important words** using Markdown bold: **like this**.
- For Tosca commands / syntaxes, ALWAYS put them in code blocks.
- If you’re not fully sure, say **Assumption:** clearly.

FOCUS:
- Only give what is needed to solve the problem.
- Prefer **syntax + minimal explanation** over long theory.
"""

def main():
    print("Tosca Documentation Chat (type 'exit' to quit, 'teach:' to correct)\n")

    last_question = None

    while True:
        user_input = input("You: ").strip()
        if not user_input:
            continue

        if user_input.lower() == "exit":
            break

        # LEARNING MODE: user provides correction
        if user_input.lower().startswith("teach:"):
            if not last_question:
                print("No previous question to attach correction to.")
                continue
            correct_answer = user_input[len("teach:"):].strip()
            if not correct_answer:
                print("Please provide a correction after 'teach:'.")
                continue
            doc_id = add_feedback(last_question, correct_answer)
            print(f"✅ Learned correction as {doc_id}. Future answers will use this.")
            continue

        # Normal question flow
        last_question = user_input

        context = get_context(user_input)

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "system", "content": f"Relevant Tosca Documentation:\n{context}"},
            {"role": "user", "content": user_input},
        ]

        payload = {
            "model": MODEL_NAME,
            "messages": messages,
            "max_tokens": 250,   # shorter answers
            "temperature": 0.15, # more deterministic
        }

        resp = requests.post(API_URL, json=payload)

        if not resp.ok:
            print("Server error:", resp.status_code, resp.text)
            continue

        data = resp.json()
        answer = data["choices"][0]["message"]["content"]
        print("\nAssistant:\n" + answer + "\n")


if __name__ == "__main__":
    main()

