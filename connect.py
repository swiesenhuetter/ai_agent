import json
import os
from dotenv import load_dotenv
from openai import OpenAI
from openai.types.chat import (
    ChatCompletion,
    ChatCompletionMessageParam as ChatMsgParam,
    ChatCompletionMessageToolCallUnion,
)

from temperature import city_temperature
from tools import tools


load_dotenv()

client = OpenAI(
    api_key=os.getenv("PROVIDER_API_KEY"),
    base_url=os.getenv("PROVIDER_BASE_URL"),
)


def _create_completion(messages: list[ChatMsgParam]) -> ChatCompletion:
    provider_model = os.getenv("PROVIDER_MODEL")
    if provider_model is None:
        raise RuntimeError("PROVIDER_MODEL is not configured")

    return client.chat.completions.create(
        model=provider_model,
        messages=messages,
        tools=tools,
        stream=False,
    )


def _handle_tool_call(tool_call: ChatCompletionMessageToolCallUnion) -> str:
    if tool_call.type != "function":
        return f"Tool '{tool_call.custom.name}' is not supported."

    function = tool_call.function
    if function.name != "city_temperature":
        return f"Tool '{function.name}' is not supported."

    city = json.loads(function.arguments).get("city")
    if not city:
        return "City name not provided."

    temperature = city_temperature(city)
    return f"The current temperature in {city} is {temperature}."


def chat(messages: list[ChatMsgParam]) -> str | None:
    """Return the assistant's text or handle its first tool call."""
    response = _create_completion(messages)
    if not response.choices:
        return None

    message = response.choices[0].message
    if message.tool_calls:
        return _handle_tool_call(message.tool_calls[0])
    return message.content


if __name__ == "__main__":
    messages: list[ChatMsgParam] = [
        {"role": "system", "content": "You are helpful assistant."},
        {"role": "user", "content": "Introduce yourself in one sentence."},
    ]
    while True:
        user_input = input("User: ")
        if user_input.lower() in ["exit", "quit"]:
            break

        messages.append({"role": "user", "content": user_input})

        while True:
            chat_response = chat(messages)
            if chat_response is not None:
                print(f"Assistant: {chat_response}")
                messages.append({"role": "assistant", "content": chat_response})
                break
            else:
                print("No response from the assistant.")

            if chat_response is not None:
                print(f"Assistant: {chat_response}")
                messages.append({"role": "assistant", "content": chat_response})
            else:
                print("No response from the assistant.")

    print(messages)