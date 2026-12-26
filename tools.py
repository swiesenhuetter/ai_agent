import json

from openai.types.chat import (
    ChatCompletionMessageToolCallUnion,
    ChatCompletionToolUnionParam,
)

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
                        "description": "Path to the PDF file, relative to the current directory or absolute."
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

    arguments = json.loads(function.arguments)
    if function.name == "city_temperature":
        city = arguments.get("city")
        if not city:
            return "City name not provided."

        temperature = city_temperature(city)
        return f"The current temperature in {city} is {temperature}."

    pdf_path = arguments.get("pdf_path")
    if not isinstance(pdf_path, str) or not pdf_path.strip():
        return "A non-empty PDF path is required."
    return read_pdf(pdf_path)