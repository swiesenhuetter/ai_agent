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

## Lab diary

### 2027-01-02: From embedding experiment to a local RAG chat

**Goal.** Ask questions about SECS/GEM documents in natural language, without
sending them to a hosted provider, and learn how RAG works along the way.

**Starting point.** The chat could only read one whole PDF at a time, and only if
given the file name. SEMI E5 alone is roughly 100,000 tokens, far too much for
the model's context. `knowledge.py` had shown that `bge-m3` can compare texts by
meaning.

#### What we built

```
once:      documents -> chunks -> vectors -> data/index.db
question:  LLM picks search terms -> vector + keyword search -> 5 passages -> answer
```

| Step | Decision | Why |
|---|---|---|
| Chunking | Whole lines, about 1500 characters, 15% overlap | Works for any text. Splitting by heading gave 555 mostly tiny chunks; joining request/reply pairs would only work for SECS |
| Storage | One SQLite file with text, page and vector | No database server needed; 631 chunks are searched directly with NumPy |
| Search | Vector and keyword rankings combined (reciprocal rank fusion) | Embeddings find meaning but confuse codes |
| Chat | Search as a tool the LLM can call repeatedly | It can try other words when the first search fails |
| Privacy | Document tools only for the `local` provider | The standards must not reach the hosted provider |

#### What we observed

- **Codes need keyword search.** For "what is S2F22 for?", vector search alone had
  no matching passage in the top 5. With keywords added, the right one came first.
- **One background word can spoil a search.** A Linktest question found nothing in
  SEMI E37 as long as it contained "SECS/GEM", because in our index that term
  occurs only in the INSPHERE manuals. Without it, 4 of 5 results came from E37.
- **It is easy to ask "the wrong way".** A plain search expects the user to know the
  right term. This is why the LLM now chooses the search terms.
- **The model alone knows little here.** Without documents, `qwen4` answered "I don't
  know" to four of five test questions and partly invented the fifth. With
  documents, three were right and one mostly right; the S2F22 answer had the right
  purpose but invented message fields.
- **Stricter rules helped, but not completely.** The invented fields did not return in
  the retests, but small errors remained, including a wrong passage number.

#### Performance (Ollama on Strix Halo, 128 GB unified memory)

- Reading: about 1,100 tokens/s. Writing: about 50 tokens/s. Writing, including
  the model's hidden thinking, usually takes most of the time.
- Each search adds about 2,500 tokens. One question used 6 searches and filled 97%
  of a 16,384-token context. We therefore limited it to 4 searches per question and
  stopped sending passages twice.
- The context limit was raised from 8,192 to 16,384 and then 32,768. At 16,384,
  writing speed was unchanged and the model stayed fully on the GPU.
- The first question after a pause is slow, because Ollama unloads models after
  5 minutes.

#### Lessons

1. Look at the chunks and search results before blaming the LLM.
2. Trust the source list printed by the program, not the model's own claims about
   its sources. Check important values on the page shown.
3. Keep questions that failed: they are the best test cases.
4. The index does not update itself. Run `python -m rag.index` after every change.

#### Open points

- Collect about 10 real questions with known answers and measure the search.
- Add more sources: SEMI E30, the other SEMI references, the `secsgem` Python code,
  and the SecsToHost.Net API help (`.chm`, needs converting first).
- Tables in PDFs lose their layout, and images are ignored.
- Warn at chat start when documents are newer than the index.
