# AI Agent

A small command-line chat assistant that can use either a hosted or a local
OpenAI-compatible chat-completions backend. It can look up city temperatures,
extract text from local PDFs, and answer questions from a local knowledge base
of your own documents (RAG).

## Features

- Switch between configured providers with the `/model` command.
- Send chat messages to the selected backend using the OpenAI Python SDK.
- Handle the `city_temperature` function call and fetch the current temperature for
  a city from wttr.in.
- Read text from a local PDF using PyMuPDF, then pass the extracted text back to
  the model so it can answer questions about the document.
- Search a local knowledge base by meaning and by keyword, and show the file and
  page of every passage the model received.
- Show how much of the model's context each request uses.
- Fetch current temperature by coordinates using Open-Meteo (available as a
  standalone helper).

## Requirements

- Python 3.10 or newer
- A configured hosted provider or a reachable local OpenAI-compatible server
- For the knowledge base: an Ollama server with the `bge-m3` embedding model and
  the chat model named in `backends.py`

Install the Python dependencies:

```bash
python -m pip install -r requirements.txt
```

## Configuration

The hosted provider reads `DEEPSEEK_BASE_URL` and `DEEPSEEK_API_KEY` from the
environment or a local `.env` file. Add your own provider values locally; do
not commit API keys or other credentials. The repository's `.gitignore`
excludes `.env`.

The local provider's OpenAI-compatible endpoint and both provider model names
are configured in `backends.py`. Adjust the local endpoint to match your
reachable server. No endpoint or credential values need to be added to this
README.

### Ollama server settings

These are environment variables of the Ollama container. After changing them in
the compose file, apply them with `docker compose up -d` (a restart is not
enough).

- `OLLAMA_CONTEXT_LENGTH`: the most tokens a request can use. Each search adds
  about 2,500 tokens, so 8192 is tight; 16384 or 32768 works well.
- `OLLAMA_KEEP_ALIVE`: how long a model stays loaded after its last use. The
  default is 5 minutes; a value such as `2h` avoids the slow first answer.

## Knowledge base

1. Put your documents (PDF or text files such as Markdown) in `data/`.
2. Add their paths, relative to `data/`, to `SOURCES` in `rag/index.py`.
3. Build the index. Repeat this whenever the documents or `SOURCES` change:

   ```bash
   python -m rag.index
   ```

Then ask in the chat, using the `local` provider. The model chooses its own
search terms and can search several times. You can also search without the chat:

```bash
python -m rag.search "S2F22 remote command"          # add --full for whole passages
python -m rag.chunking "SECS-GEM/SECS_II_Reference.md" # write the chunks to data/chunks/
```

### Limits

- **Local only:** `search_knowledge` and `read_pdf` are offered only to the
  `local` provider, and switching provider starts a new conversation, so document
  text is not sent to the hosted provider.
- **Searches:** at most 4 per question (`MAX_SEARCHES` in `tools.py`), 5 passages
  each. A passage is sent only once per question.
- **Accuracy:** the printed sources are the passages the model really received,
  but the model can still misread or add details. Check important facts on the
  page shown. Page numbers count the pages of the PDF file.
- **PDF text only:** tables can lose their layout, and images are ignored.

## Run

```bash
python connect.py
```

Type a message to chat. Enter `/model` to choose another configured provider,
or `exit` or `quit` to leave.

To ask about a PDF, place it in the local `data/` directory and provide its
path relative to `data/` (or an absolute path within `data/`). Paths outside
that directory, traversal paths, and symlink targets outside it are rejected.
PyMuPDF extracts text locally; scanned/image-only PDFs do not produce
extractable text. This tool sends the whole document to the local model, so a
long PDF may not fit into its context; use the knowledge base for those.

## Project files

- `connect.py` — command-line chat loop, provider selection, chat requests,
  and handling of tool calls.
- `backends.py` — provider settings, client initialization, and model lookup.
- `tools.py` — the tools offered to the model (city temperature, PDF reading,
  knowledge search), which provider may use them, and the search limits.
- `rag/chunking.py` — splits text into overlapping chunks and finds their pages.
- `rag/index.py` — embeds the chunks of all `SOURCES` and stores them in
  `data/index.db`.
- `rag/search.py` — finds the best chunks by combining vector and keyword search.
- `knowledge.py` — standalone embedding experiment.
- `temperature.py` — current-temperature helpers using wttr.in by city and
  Open-Meteo by coordinates.
- `pdf_reader.py` — extracts page text from local PDF files using PyMuPDF.
- `requirements.txt` — Python package dependencies.
