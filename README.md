# Tosca LLM

Local Tricentis Tosca assistant built on top of a Llama model, with:

- PDF-based Tosca documentation
- Tosca syntax dataset
- RAG-style retrieval
- CLI chat + browser chat (Flask)
- Learning mode using `teach:` corrections

The actual model file (`.gguf`) is **not** stored in this repo. You run a llama.cpp server separately and point this project to it.

