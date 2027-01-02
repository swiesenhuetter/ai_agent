import itertools
import json
import sqlite3
from dataclasses import dataclass, field

from openai.types.chat import (
    ChatCompletionMessageToolCallUnion,
    ChatCompletionToolUnionParam,
)
from ollama import ResponseError
from pymupdf import FileDataError

from pdf_reader import read_pdf
from rag.search import search
from temperature import city_temperature


tools: list[ChatCompletionToolUnionParam] = [
    {
        "type": "function",
        "function": {
            "name": "city_temperature",
            "description": "Get temperature for a city. Don't use this tool for any other questions.",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string"}
                },
                "required": ["city"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_pdf",
            "description": "Extract the text from a local PDF file so you can answer questions about it.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pdf_path": {
                        "type": "string",
                        "description": "Path inside the local data/ directory, relative to data/ or absolute."
                    }
                },
                "required": ["pdf_path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_knowledge",
            "description": (
                "Search the user's local technical documents (SECS/GEM standards, HSMS, "
                "SecsToHost.Net and SWIFT manuals) and get the 5 best passages. "
                "Use it for every question on these topics, even if you think you know the answer. "
                "Search with a few specific technical terms or message codes, not the whole question, "
                "and leave out the general topic. If the passages don't answer the question, "
                "search again with other terms."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Specific search terms"}
                },
                "required": ["query"]
            }
        }
    }
]

# These tools return confidential documents, so only the local model may use them.
LOCAL_ONLY_TOOLS = {"search_knowledge", "read_pdf"}

# Numbers the passages 1, 2, 3, ... across all searches, so [7] always means one passage.
passage_numbers = itertools.count(1)

# Sent to the model together with the passages it found.
ANSWER_RULES = """Rules for your answer:
- State only facts that are written in the passages, and put the passage number after each, like [2].
- Leave out everything else, even if you believe it is true. A short answer is fine.
- If you conclude something that no passage says directly, start that sentence with "Conclusion:".
- If the passages don't answer the question, search again or say that you didn't find it."""


MAX_SEARCHES = 4  # per question


@dataclass
class SearchState:
    """What has been searched for the current question. Create a new one per question."""

    searches: int = 0
    sent: dict[str, int] = field(default_factory=dict)  # passage text -> its number


def tools_for(provider: str, state: SearchState) -> list[ChatCompletionToolUnionParam]:
    """Return the tools that the given provider may use right now."""
    blocked = set() if provider == "local" else set(LOCAL_ONLY_TOOLS)
    if state.searches >= MAX_SEARCHES:
        blocked.add("search_knowledge")
    return [tool for tool in tools if tool["function"]["name"] not in blocked]


def search_knowledge(query: str, state: SearchState) -> str:
    """Return the best passages with their sources, as text for the model."""
    state.searches += 1
    print(f"  [search {state.searches} of {MAX_SEARCHES}: {query}]")
    parts = []
    for result in search(query):
        if result.text in state.sent:
            number = state.sent[result.text]
            print(f"     [{number}] already sent")
            parts.append(f"[{number}] Found again, see the passage above.")
            continue
        number = state.sent[result.text] = next(passage_numbers)
        print(f"     [{number}] {result.location}")
        parts.append(f"[{number}] Source: {result.location}\n{result.text}")
    parts.append(ANSWER_RULES)
    if state.searches >= MAX_SEARCHES:
        parts.append("This was the last search. Answer now, using the passages you have.")
    return "\n\n".join(parts)


def execute_tool_call(
    tool_call: ChatCompletionMessageToolCallUnion, provider: str, state: SearchState
) -> str:
    if tool_call.type != "function":
        return f"Tool '{tool_call.custom.name}' is not supported."

    function = tool_call.function
    if function.name not in {tool["function"]["name"] for tool in tools_for(provider, state)}:
        return f"Tool '{function.name}' is not available."

    try:
        arguments = json.loads(function.arguments)
    except json.JSONDecodeError as error:
        return f"Tool arguments are invalid JSON: {error.msg}"
    if not isinstance(arguments, dict):
        return "Tool arguments must be a JSON object."

    if function.name == "city_temperature":
        city = arguments.get("city")
        if not city:
            return "City name not provided."

        try:
            temperature = city_temperature(city)
        except (OSError, ValueError) as error:  # requests' exceptions are OSErrors
            return f"Could not get temperature for {city}: {error}"
        return f"The current temperature in {city} is {temperature}."

    if function.name == "search_knowledge":
        query = arguments.get("query")
        if not isinstance(query, str) or not query.strip():
            return "A non-empty search query is required."
        try:
            return search_knowledge(query, state)
        except (OSError, sqlite3.Error, ResponseError) as error:
            return f"Could not search the documents: {error}"

    pdf_path = arguments.get("pdf_path")
    if not isinstance(pdf_path, str) or not pdf_path.strip():
        return "A non-empty PDF path is required."
    try:
        return read_pdf(pdf_path)
    except (OSError, ValueError, FileDataError) as error:
        return f"Could not read PDF: {error}"