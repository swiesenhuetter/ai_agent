import json
import os
from openai import OpenAI
from openai.types.chat import (
    ChatCompletion,
    ChatCompletionMessageParam as ChatMsgParam,
    ChatCompletionMessageToolCallUnion,
)

from temperature import city_temperature
from tools import tools
from backends import PROVIDERS, initialize_provider_client, get_model_for_provider


def _create_completion(provider: str, messages: list[ChatMsgParam]) -> ChatCompletion:
    client = initialize_provider_client(provider)
    provider_model = get_model_for_provider(client, provider)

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


def chat(provider: str, messages: list[ChatMsgParam]) -> str | None:
    """Return the assistant's text or handle its first tool call."""
    response = _create_completion(provider, messages)
    if not response.choices:
        return None

    message = response.choices[0].message
    if message.tool_calls:
        return _handle_tool_call(message.tool_calls[0])
    return message.content


def _select_provider(current_provider: str) -> str:
    names = list(PROVIDERS)
    print("Available providers:")
    for i, name in enumerate(names, start=1):
        marker = " (current)" if name == current_provider else ""
        print(f"  {i}. {name}{marker}")

    choice = input("Select number: ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(names):
        selected_provider = names[int(choice) - 1]
        print(f"Switched to {selected_provider}")
        return selected_provider

    print("Invalid selection, keeping current.")
    return current_provider


if __name__ == "__main__":
    messages: list[ChatMsgParam] = [
        {"role": "system", "content": "You are helpful assistant."},
        {"role": "user", "content": "Introduce yourself in one sentence."},
    ]

    current_provider = "local"  # Change to "deepseek" if you want to use the Deepseek provider

    while True:
        user_input = input("User: ")
        if user_input.lower() in ["exit", "quit"]:
            break

        if user_input.strip() == "/model":
            current_provider = _select_provider(current_provider)
            continue

        messages.append({"role": "user", "content": user_input})

        while True:
            chat_response = chat(current_provider, messages)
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