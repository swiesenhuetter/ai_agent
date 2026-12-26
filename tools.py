from openai.types.chat import ChatCompletionToolUnionParam


tools: list[ChatCompletionToolUnionParam] = [{
    "type": "function",
    "function": {
        "name": "city_temperature",
        "description": "Get temperature for a city, Don't use this tool for any other questions.",
        "parameters": {
            "type": "object",
            "properties": {
                "city": {"type": "string"}
            },
            "required": ["city"]
        }
    }
}]