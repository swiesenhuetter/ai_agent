import json

from openai.types.chat import (
    ChatCompletionMessageToolCallUnion,
    ChatCompletionToolUnionParam,
)
from pymupdf import FileDataError

from pdf_reader import read_pdf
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
    }
]


def execute_tool_call(tool_call: ChatCompletionMessageToolCallUnion) -> str:
    if tool_call.type != "function":
        return f"Tool '{tool_call.custom.name}' is not supported."

    function = tool_call.function
    if function.name not in {"city_temperature", "read_pdf"}:
        return f"Tool '{function.name}' is not supported."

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

    pdf_path = arguments.get("pdf_path")
    if not isinstance(pdf_path, str) or not pdf_path.strip():
        return "A non-empty PDF path is required."
    try:
        return read_pdf(pdf_path)
    except (OSError, ValueError, FileDataError) as error:
        return f"Could not read PDF: {error}"