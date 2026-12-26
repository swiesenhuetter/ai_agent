# AI Agent

A small command-line chat assistant that can use either a hosted or a local
OpenAI-compatible chat-completions backend. It can look up city temperatures
and extract text from local PDFs when asked.

## Features

- Switch between configured providers with the `/model` command.
- Send chat messages to the selected backend using the OpenAI Python SDK.
- Handle the `city_temperature` function call and fetch the current temperature for
  a city from wttr.in.
- Read text from a local PDF using PyMuPDF, then pass the extracted text back to
  the model so it can answer questions about the document.
- Fetch current temperature by coordinates using Open-Meteo (available as a
  standalone helper).

## Requirements

- Python 3.10 or newer
- A configured hosted provider or a reachable local OpenAI-compatible server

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
extractable text. Extracted text is sent to the selected model backend as part
of the conversation, so only use this feature with documents you are
comfortable sharing with that backend.

## Project files

- `connect.py` — command-line chat loop, provider selection, chat requests,
  and handling of tool calls.
- `backends.py` — provider settings, client initialization, and model lookup.
- `tools.py` — function schemas provided to the model for city-temperature
  lookups and PDF reading.
- `temperature.py` — current-temperature helpers using wttr.in by city and
  Open-Meteo by coordinates.
- `pdf_reader.py` — extracts page text from local PDF files using PyMuPDF.
- `requirements.txt` — Python package dependencies.
