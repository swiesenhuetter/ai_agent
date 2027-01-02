import os
from openai import OpenAI
from openai.types.chat import (
    ChatCompletionAssistantMessageParam,
    ChatCompletion,
    ChatCompletionMessageParam as ChatMsgParam,
    ChatCompletionMessageToolCallUnionParam,
)

from tools import SearchState, execute_tool_call, tools_for
from backends import PROVIDERS, initialize_provider_client, get_model_for_provider
from rag.index import client as ollama_client


def _create_completion(
    provider: str, messages: list[ChatMsgParam], state: SearchState
) -> ChatCompletion:
    client = initialize_provider_client(provider)
    provider_model = get_model_for_provider(client, provider)

    return client.chat.completions.create(
        model=provider_model,
        messages=messages,
        tools=tools_for(provider, state),
        stream=False,
    )


def _print_context(provider: str, response: ChatCompletion) -> None:
    """Show how many tokens the last request used, and the limit if it is known."""
    if response.usage is None:
        return
    limit = ""
    if provider == "local":
        try:
            for model in ollama_client.ps().models:  # the models loaded right now
                if model.model == PROVIDERS[provider]["model"] and model.context_length:
                    limit = f" of {model.context_length:,}"
        except Exception:  # only a display: never let it break the chat
            pass
    print(
        f"  [context: {response.usage.total_tokens:,}{limit} tokens"
        f" = {response.usage.prompt_tokens:,} read + {response.usage.completion_tokens:,} written]"
    )


def chat(provider: str, messages: list[ChatMsgParam]) -> str | None:
    """Return the assistant's text, handling any requested tools first."""
    conversation = list(messages)
    state = SearchState()  # new for every question
    while True:
        response = _create_completion(provider, conversation, state)
        _print_context(provider, response)
        if not response.choices:
            return None

        message = response.choices[0].message
        if not message.tool_calls:
            return message.content

        tool_call_params: list[ChatCompletionMessageToolCallUnionParam] = []
        for tool_call in message.tool_calls:
            if tool_call.type == "function":
                tool_call_params.append({
                    "id": tool_call.id,
                    "type": "function",
                    "function": {
                        "name": tool_call.function.name,
                        "arguments": tool_call.function.arguments,
                    },
                })
            else:
                tool_call_params.append({
                    "id": tool_call.id,
                    "type": "custom",
                    "custom": {
                        "name": tool_call.custom.name,
                        "input": tool_call.custom.input,
                    },
                })

        assistant_message: ChatCompletionAssistantMessageParam = {
            "role": "assistant",
            "content": message.content,
            "tool_calls": tool_call_params,
        }
        conversation.append(assistant_message)
        for tool_call in message.tool_calls:
            conversation.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": execute_tool_call(tool_call, provider, state),
            })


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
    start_messages: list[ChatMsgParam] = [
        {"role": "system", "content": "You are helpful assistant."},
        {"role": "user", "content": "Introduce yourself in one sentence."},
    ]
    messages = list(start_messages)

    current_provider = "local"  # Change to "deepseek" if you want to use the Deepseek provider

    while True:
        user_input = input("User: ")
        if user_input.lower() in ["exit", "quit"]:
            break

        if user_input.strip() == "/model":
            previous_provider = current_provider
            current_provider = _select_provider(current_provider)
            if current_provider != previous_provider:
                # Earlier answers may quote local documents, so don't pass them on.
                messages = list(start_messages)
                print("Started a new conversation.")
            continue

        messages.append({"role": "user", "content": user_input})

        chat_response = chat(current_provider, messages)
        if chat_response is not None:
            print(f"Assistant: {chat_response}")
            messages.append({"role": "assistant", "content": chat_response})
        else:
            print("No response from the assistant. Please try again.")
            messages.pop()  # Drop the unanswered message so a retry isn't a duplicate

    print(messages)