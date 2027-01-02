# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

Requires Python 3.10+. A virtualenv lives in `.venv` (Windows: `.venv\Scripts\python.exe`).

```bash
python -m pip install -r requirements.txt
python connect.py       # interactive chat; /model switches provider, exit/quit leaves
python temperature.py   # manual check of the weather helpers (live network calls)
python knowledge.py     # embedding experiment (needs the Ollama server and numpy)
```

There is no test suite, linter, or build step configured.

## Architecture

A command-line chat agent that talks to OpenAI-compatible chat-completions backends, with function calling.

- `connect.py` runs the input loop. `chat()` is the agent loop: it calls the model, executes any requested tools, appends the results, and repeats until the model replies without tool calls.
- `chat()` works on a copy of `messages`, and only the final assistant text is added to the persistent history. Tool calls and their results (including extracted PDF text) are therefore not visible to the model on later turns.
- `tools.py` holds both the tool schemas (`tools`) and the dispatcher (`execute_tool_call`). Adding a tool means changing three places there: the schema list, the allowed-name set in `execute_tool_call`, and its dispatch branch. The code after the `city_temperature` branch assumes `read_pdf`.
- Tool failures are meant to be returned to the model as strings, not raised. `read_pdf` follows this; `city_temperature` currently does not catch request errors, so they end the chat session.
- `backends.py` defines `PROVIDERS`. Despite its name, `api_key_env` holds the key value itself, not an environment variable name. `deepseek` reads `DEEPSEEK_BASE_URL` and `DEEPSEEK_API_KEY` from `.env`; `local` is an Ollama server with a hardcoded host. The default provider is set in the `__main__` block of `connect.py`.
- `pdf_reader.py` restricts reads to the gitignored `data/` directory, rejecting `..`, outside paths, and symlinks that resolve outside. Preserve this check, since paths come from the model and extracted text is sent to the selected backend.
- `knowledge.py` is a standalone script, not connected to the agent. It computes `bge-m3` embeddings through the native `ollama` client and compares them by cosine similarity. It has its own hardcoded Ollama host, separate from `backends.py`.

Modules import each other as top-level names (`from tools import ...`), so run scripts from the repository root rather than as a package.
