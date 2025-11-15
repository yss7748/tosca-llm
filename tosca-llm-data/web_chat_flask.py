import requests
from flask import Flask, request, jsonify, render_template_string

from tosca_kb import get_context
from feedback_store import add_feedback

API_URL = "http://localhost:8080/v1/chat/completions"
MODEL_NAME = "models/Meta-Llama-3-8B-Instruct-Q5_K_S.gguf"

SYSTEM_PROMPT = """
You are a **Tricentis Tosca expert AI**.

STYLE RULES:
- Be **short and precise**.
- Answer in **3–8 bullet points**, no long paragraphs.
- **Highlight important words** using Markdown bold.
- For Tosca commands / syntaxes, ALWAYS put them in fenced code blocks.
- If you are not fully sure, say **Assumption:** clearly.

FOCUS:
- Only give what is needed to solve the problem.
- Prefer **syntax + minimal explanation** over long theory.
"""

app = Flask(__name__)

# Simple in-memory last question tracking for learning mode
last_question = {"text": None}

HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8" />
    <title>Tosca LLM Assistant</title>
    <style>
        body { font-family: system-ui, -apple-system, BlinkMacSystemFont, sans-serif; background: #111827; color: #e5e7eb; margin: 0; }
        .container { max-width: 900px; margin: 0 auto; padding: 16px; }
        h1 { font-size: 1.5rem; margin-bottom: 0.25rem; }
        .subtitle { font-size: 0.9rem; color: #9ca3af; margin-bottom: 1rem; }
        #chat-box { border: 1px solid #374151; border-radius: 8px; padding: 12px; height: 480px; overflow-y: auto; background: #020617; }
        .msg { margin-bottom: 12px; white-space: pre-wrap; }
        .user { color: #a5b4fc; }
        .assistant { color: #e5e7eb; }
        .role { font-weight: bold; margin-right: 4px; }
        form { display: flex; gap: 8px; margin-top: 12px; }
        textarea { flex: 1; padding: 8px; border-radius: 6px; border: 1px solid #4b5563; background: #030712; color: #e5e7eb; resize: vertical; min-height: 60px; }
        button { padding: 8px 16px; border-radius: 6px; border: none; background: #2563eb; color: white; font-weight: 600; cursor: pointer; }
        button:disabled { background: #4b5563; cursor: default; }
        .note { font-size: 0.8rem; color: #9ca3af; margin-top: 4px; }
        code { background: #111827; padding: 2px 4px; border-radius: 4px; }
    </style>
</head>
<body>
<div class="container">
    <h1>Tosca LLM Assistant</h1>
    <div class="subtitle">
        Local Tricentis Tosca assistant (PDF + syntax + learning).<br>
        Use <code>teach: ...</code> to correct wrong answers.
    </div>

    <div id="chat-box"></div>

    <form id="chat-form">
        <textarea id="message" placeholder="Ask a Tosca question or use 'teach: ...' to correct."></textarea>
        <button type="submit">Send</button>
    </form>
    <div class="note">
        - Examples: "How do I use REGEX buffer extraction?" • "Show syntax for RANDOMREGEX" • "teach: The correct syntax is ..."
    </div>
</div>

<script>
const chatBox = document.getElementById('chat-box');
const form = document.getElementById('chat-form');
const messageInput = document.getElementById('message');
const button = form.querySelector('button');

function appendMessage(role, text) {
    const div = document.createElement('div');
    div.className = 'msg ' + role;
    const roleSpan = document.createElement('span');
    roleSpan.className = 'role';
    roleSpan.textContent = role === 'user' ? 'You:' : 'Assistant:';
    div.appendChild(roleSpan);

    // Render markdown-ish line breaks
    const textSpan = document.createElement('span');
    textSpan.innerText = " " + text;
    div.appendChild(textSpan);

    chatBox.appendChild(div);
    chatBox.scrollTop = chatBox.scrollHeight;
}

form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const msg = messageInput.value.trim();
    if (!msg) return;

    appendMessage('user', msg);
    messageInput.value = '';
    button.disabled = true;

    try {
        const resp = await fetch('/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: msg })
        });
        const data = await resp.json();
        appendMessage('assistant', data.reply || '(no reply)');
    } catch (err) {
        appendMessage('assistant', 'Error: ' + err);
    } finally {
        button.disabled = false;
        messageInput.focus();
    }
});
</script>
</body>
</html>
"""

@app.route("/", methods=["GET"])
def index():
    return render_template_string(HTML_PAGE)

@app.route("/chat", methods=["POST"])
def chat():
    global last_question
    data = request.get_json()
    msg = (data.get("message") or "").strip()
    if not msg:
        return jsonify({"reply": "Please enter a question."})

    # Learning mode
    if msg.lower().startswith("teach:"):
        if not last_question["text"]:
            return jsonify({"reply": "No previous question to attach correction to."})
        correct_answer = msg[len("teach:"):].strip()
        if not correct_answer:
            return jsonify({"reply": "Please provide a correction after 'teach:'."})
        doc_id = add_feedback(last_question["text"], correct_answer)
        return jsonify({"reply": f"✅ Learned correction as {doc_id}. I will use this for similar questions."})

    # Normal question
    last_question["text"] = msg
    context = get_context(msg)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "system", "content": f"Relevant Tosca Documentation:\\n{context}"},
        {"role": "user", "content": msg},
    ]

    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "max_tokens": 250,
        "temperature": 0.15,
    }

    try:
        resp = requests.post(API_URL, json=payload, timeout=120)
        if not resp.ok:
            return jsonify({"reply": f"Server error: {resp.status_code}\n{resp.text}"})
        data = resp.json()
        answer = data["choices"][0]["message"]["content"]
        return jsonify({"reply": answer})
    except Exception as e:
        return jsonify({"reply": f"Request error: {e}"})


if __name__ == "__main__":
    # accessible from browser on same machine
    app.run(host="0.0.0.0", port=5050, debug=False)

