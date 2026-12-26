# AI Agent

A small command-line chat assistant that can use either a hosted or a local
OpenAI-compatible chat-completions backend. It also exposes a city-temperature
function that the assistant can call when answering a question.

## Features

- Switch between configured providers with the `/model` command.
- Send chat messages to the selected backend using the OpenAI Python SDK.
- Handle the `city_temperature` function call and fetch the current temperature for
  a city from wttr.in.
- Fetch current temperature by coordinates using Open-Meteo (available as a
  standalone helper).

## Requirements

- Python 3.10 or newer
- A configured hosted provider or a reachable local OpenAI-compatible server

Install the Python dependencies:

```bash
python -m pip install openai python-dotenv requests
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

## Project files

- `connect.py` — command-line chat loop, provider selection, chat requests,
  and handling of the temperature tool call.
- `backends.py` — provider settings, client initialization, and model lookup.
- `tools.py` — the function schema provided to the model for city-temperature
  lookups.
- `temperature.py` — current-temperature helpers using wttr.in by city and
  Open-Meteo by coordinates.
