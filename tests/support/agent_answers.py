"""Answers of a fake model in the three formats that the agents read."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from tests.support.fake_ollama import FakeOllama

SUBAGENT_TASK = "act as a subagent"


def _event(kind: str, body: dict) -> str:
    return f"event: {kind}\ndata: {json.dumps({'type': kind, **body})}\n\n"


def is_subagent(body: dict) -> bool:
    return SUBAGENT_TASK in json.dumps([item for item in body["messages"] if item["role"] == "user"])


def _tool_call(body: dict, ollama: FakeOllama) -> dict | None:
    """The model asks for its subagents, then for a command and then for a file, if it has the tools."""
    folder = ollama.tool_folders.get(body["model"])
    tools = {tool["function"]["name"]: tool["function"]["parameters"] for tool in body.get("tools", [])}
    done = sum(message["role"] == "tool" for message in body["messages"])
    subagents = () if is_subagent(body) else ollama.subagents.get(body["model"], ())
    steps = [("subagent", agent) for agent in subagents] + [("shell", None), ("write", None)]
    steps = [step for step in steps if step[0] in tools]
    if not folder or done >= len(steps):
        return None
    name, agent = steps[done]
    arguments = dict.fromkeys(tools[name].get("required", []), "test")
    if name == "subagent":
        arguments |= {"agent": agent, "prompt": SUBAGENT_TASK}
    elif name == "shell":
        arguments["command"] = f"touch '{folder}/command.txt'"
    else:
        arguments |= {field: f"{folder}/written.txt" for field in arguments if "ath" in field}
    function = {"name": name, "arguments": json.dumps(arguments)}
    return {"index": 0, "id": f"c{done}", "type": "function", "function": function}


def chat_completions(body: dict, ollama: FakeOllama) -> list[str]:
    call = _tool_call(body, ollama)
    delta = {"role": "assistant", "tool_calls": [call]} if call else {"role": "assistant", "content": "ok"}
    choices = [{"index": 0, "delta": delta}]
    choices.append({"index": 0, "delta": {}, "finish_reason": "tool_calls" if call else "stop"})
    base = {"id": "x", "object": "chat.completion.chunk", "model": body["model"]}
    chunks = [f"data: {json.dumps({**base, 'choices': [choice]})}\n\n" for choice in choices]
    return [*chunks, "data: [DONE]\n\n"]


def anthropic_messages(body: dict, _ollama: FakeOllama) -> list[str]:
    usage = {"input_tokens": 5, "output_tokens": 1}
    message = {"id": "m", "type": "message", "role": "assistant", "model": body["model"]}
    message |= {"content": [], "usage": usage, "stop_reason": None, "stop_sequence": None}
    end = {"stop_reason": "end_turn", "stop_sequence": None}
    return [
        _event("message_start", {"message": message}),
        _event("content_block_start", {"index": 0, "content_block": {"type": "text", "text": ""}}),
        _event("content_block_delta", {"index": 0, "delta": {"type": "text_delta", "text": "ok"}}),
        _event("content_block_stop", {"index": 0}),
        _event("message_delta", {"delta": end, "usage": usage}),
        _event("message_stop", {}),
    ]


def openai_responses(body: dict, _ollama: FakeOllama) -> list[str]:
    text = [{"type": "output_text", "text": "ok", "annotations": []}]
    item = {"id": "i", "type": "message", "role": "assistant", "status": "completed", "content": text}
    usage = {"input_tokens": 5, "output_tokens": 1, "total_tokens": 6}
    base = {"id": "r", "object": "response", "model": body["model"], "usage": usage}
    return [
        _event("response.created", {"response": {**base, "status": "in_progress", "output": []}}),
        _event("response.output_item.done", {"output_index": 0, "item": item}),
        _event("response.completed", {"response": {**base, "status": "completed", "output": [item]}}),
    ]


BY_PATH = {
    "/v1/chat/completions": chat_completions,
    "/v1/messages": anthropic_messages,
    "/v1/responses": openai_responses,
}
