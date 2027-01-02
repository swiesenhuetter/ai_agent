# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

Requires Python 3.10+. A virtualenv lives in `.venv` (Windows: `.venv\Scripts\python.exe`).

```bash
python -m pip install -r requirements.txt
python connect.py       # interactive chat; /model switches provider, exit/quit leaves
python -m rag.index     # rebuild the knowledge base index (about 30 s, needs the Ollama server)
python -m rag.search "S2F22 remote command"   # search without the chat; --full prints whole chunks
python temperature.py   # manual check of the weather helpers (live network calls)
python knowledge.py     # embedding experiment (needs the Ollama server)
```

There is no test suite, linter, or build step configured.

## Architecture

A command-line chat agent that talks to OpenAI-compatible chat-completions backends, with function calling.

- `connect.py` runs the input loop. `chat()` is the agent loop: it calls the model, executes any requested tools, appends the results, and repeats until the model replies without tool calls.
- `chat()` works on a copy of `messages`, and only the final assistant text is added to the persistent history. Tool calls and their results (including extracted PDF text) are therefore not visible to the model on later turns.
- `tools.py` holds both the tool schemas (`tools`) and the dispatcher (`execute_tool_call`). Adding a tool means adding its schema and a dispatch branch; the code after the last `if function.name` branch assumes `read_pdf`.
- Document contents must never reach the hosted provider. `LOCAL_ONLY_TOOLS` lists the tools that `tools_for()` offers only to `local`, `execute_tool_call` enforces the same list, and `connect.py` starts a new conversation when the provider changes. Add any new tool that returns document text to that set.
- `chat()` creates a `SearchState` per question. It limits the model to `MAX_SEARCHES` searches, after which `tools_for()` stops offering `search_knowledge`, and prevents the same passage from being sent twice. Passage numbers keep counting for the whole process so citations stay unambiguous.
- Tool failures are meant to be returned to the model as strings, not raised. `execute_tool_call` catches the expected exceptions for each tool.
- `backends.py` defines `PROVIDERS`. Despite its name, `api_key_env` holds the key value itself, not an environment variable name. `deepseek` reads `DEEPSEEK_BASE_URL` and `DEEPSEEK_API_KEY` from `.env`; `local` is an Ollama server with a hardcoded host. The default provider is set in the `__main__` block of `connect.py`.
- `pdf_reader.py` restricts reads to the gitignored `data/` directory, rejecting `..`, outside paths, and symlinks that resolve outside. Preserve this check, since paths come from the model.
- `rag/` is the knowledge base: `chunking.py` (text to chunks), `index.py` (chunks to `bge-m3` vectors in `data/index.db`), `search.py` (question to chunks). The index is not updated automatically; rerun `rag.index` after changing `SOURCES`, the documents, or the chunking.
- Chunking is deliberately generic: whole lines packed to about 1500 characters with 15% overlap, no rules for a document type or for SECS/GEM. Keep it that way. `page_ranges()` depends on the `Page N:` lines that `read_pdf()` writes.
- `search.py` merges vector and FTS5 keyword rankings with reciprocal rank fusion, because embeddings alone confuse message codes such as `S1F14` and `S14F17`. `simplify()` makes `S2F22` and `S2,F22` match.
- `knowledge.py` is a standalone script, not connected to the agent. It computes `bge-m3` embeddings through the native `ollama` client and compares them by cosine similarity. It has its own hardcoded Ollama host, separate from `backends.py`.

Modules import each other as top-level names (`from tools import ...`), so run everything from the repository root, and modules in `rag/` with `python -m rag.<name>`.
