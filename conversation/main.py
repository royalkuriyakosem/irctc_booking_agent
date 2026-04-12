import argparse
import asyncio
import inspect
import json
import os
import re
import uuid
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import httpx
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import ModelRetryMiddleware
from langchain_litellm import ChatLiteLLM
from langchain_openai import ChatOpenAI


load_dotenv()
load_dotenv(Path(__file__).resolve().parent / ".env")
load_dotenv(Path(__file__).resolve().parent.parent / ".env")


INTENT_SEQUENCE = [
    # "book_ticket",
    # "confirm_payment",
    # "cancel_booking",
    # "reschedule_booking",
    # "check_availability",
    # "food_request",
    "safety_complaint",
    # "lost_item_report"
]

with open("../backend/app/db/db.json", "r", encoding="utf-8") as f:
    db = json.load(f)

@dataclass
class RunConfig:
    base_url: str
    timeout: int
    turns: int
    threads: int
    prompt: Optional[str]
    thread_prefix: str


# def _build_llm() -> ChatLiteLLM:
#     litellm_key = os.getenv("LITELLM_API_KEY")
#     if not litellm_key:
#         raise ValueError("LITELLM_API_KEY is not set. Please configure it in your .env.")

#     return ChatLiteLLM(
#         api_key=litellm_key,
#         model=os.getenv("LITELLM_MODEL", "litellm_proxy/gpt-4.1"),
#         api_base=os.getenv("LITELLM_API_BASE", "https://llm.keyvalue.systems"),
#         temperature=0.7,
#     )


def _build_llm() -> ChatOpenAI:
    openai_key = os.getenv("OPENAI_API_KEY")
    if not openai_key:
        raise ValueError("OPENAI_API_KEY is not set. Please configure it in your .env.")

    return ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o"),
        temperature=0.7,
    )

llm = _build_llm()
generator_agent = create_agent(
    model=llm,
    middleware=[
        ModelRetryMiddleware(
            max_delay=5,
        )
    ],
)


def _save_conversation_log(payload: dict[str, Any], thread_prefix: str) -> str:
    conversation_root = Path(__file__).resolve().parent
    logs_dir = conversation_root / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    file_name = f"auto_requests_{thread_prefix}_{timestamp}.json"
    log_path = logs_dir / file_name

    with log_path.open("w", encoding="utf-8") as file:
        json.dump(payload, file, indent=2)

    return str(log_path)


def _extract_json_payload(text: str) -> dict[str, Any] | None:
    try:
        payload = json.loads(text)
        if isinstance(payload, dict):
            return payload
    except json.JSONDecodeError:
        pass

    code_block_match = re.search(r"```json\s*(\{.*?\})\s*```", text, re.DOTALL)
    if not code_block_match:
        return None

    try:
        payload = json.loads(code_block_match.group(1))
        if isinstance(payload, dict):
            return payload
    except json.JSONDecodeError:
        return None

    return None


def _build_generation_prompt(
    intent: str,
    turn: int,
    thread_index: int,
    optional_prompt: Optional[str],
    history: list[dict[str, Any]],
) -> str:
    history_excerpt = ""
    if history:
        lines = []
        for item in history[-4:]:
            lines.append(f"User: {item['user_message']}")
            lines.append(f"Agent: {item['agent_response']}")
        history_excerpt = "\n".join(lines)

    return f"""
You are simulating a user interacting with a booking agent.

Goal:
- Produce ONE realistic user message for turn {turn} in thread {thread_index}.
- The message should be based on the intent '{intent}', but also respond the the agent's previous message and the overall conversation history. Do not mention the intent as is.
- Keep it concise (1-2 lines), natural, and self-contained.

Additional scenario guidance:
{optional_prompt or "No extra guidance"}

Recent thread context:
{history_excerpt or "No previous turns in this thread."}

Useful Data:
{json.dumps(db, indent=2)}

Respond as strict JSON only:
{{"message": "<user message>"}}
""".strip()


def _extract_agent_text(agent_result: Any) -> str:
    if not isinstance(agent_result, dict):
        return ""

    messages = agent_result.get("messages")
    if not isinstance(messages, list) or not messages:
        return ""

    last_message = messages[-1]
    content = getattr(last_message, "content", "")
    if isinstance(content, list):
        return "\n".join(str(item) for item in content).strip()
    return str(content).strip()


def _generate_user_message(
    intent: str,
    turn: int,
    thread_index: int,
    optional_prompt: Optional[str],
    history: list[dict[str, Any]],
) -> str:
    generation_prompt = _build_generation_prompt(
        intent=intent,
        turn=turn,
        thread_index=thread_index,
        optional_prompt=optional_prompt,
        history=history,
    )

    agent_result = generator_agent.invoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": generation_prompt,
                }
            ]
        }
    )
    raw_content = _extract_agent_text(agent_result)

    payload = _extract_json_payload(raw_content)
    if payload and isinstance(payload.get("message"), str) and payload["message"].strip():
        print(payload["message"])
        return payload["message"].strip()

    return (
        f"I am USR001 and I need help with intent {intent}. "
        "Please guide me through the next step."
    )


async def _generate_user_message_async(
    intent: str,
    turn: int,
    thread_index: int,
    optional_prompt: Optional[str],
    history: list[dict[str, Any]],
) -> str:
    # Prefer native async invocation; fallback to a worker thread if unavailable.
    ainvoke = getattr(generator_agent, "ainvoke", None)
    if callable(ainvoke):
        generation_prompt = _build_generation_prompt(
            intent=intent,
            turn=turn,
            thread_index=thread_index,
            optional_prompt=optional_prompt,
            history=history,
        )

        maybe_response = ainvoke(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": generation_prompt,
                    }
                ]
            }
        )
        agent_result = await maybe_response if inspect.isawaitable(maybe_response) else maybe_response
        raw_content = _extract_agent_text(agent_result)

        payload = _extract_json_payload(raw_content)
        if payload and isinstance(payload.get("message"), str) and payload["message"].strip():
            print(payload["message"])
            return payload["message"].strip()

        return (
            f"I am USR001 and I need help with intent {intent}. "
            "Please guide me through the next step."
        )

    return await asyncio.to_thread(
        _generate_user_message,
        intent,
        turn,
        thread_index,
        optional_prompt,
        history,
    )


async def _send_prompt(
    client: httpx.AsyncClient,
    base_url: str,
    timeout: int,
    thread_id: str,
    prompt: str,
) -> tuple[bool, str, str]:
    endpoint = f"{base_url.rstrip('/')}/chat"
    payload = {
        "prompt": prompt,
        "thread_id": thread_id,
    }

    try:
        response = await client.post(endpoint, json=payload, timeout=timeout)
    except httpx.RequestError as exc:
        return False, thread_id, f"Connection error while calling /chat: {exc}"

    if response.status_code >= 400:
        return False, thread_id, f"Backend returned HTTP {response.status_code}: {response.text}"

    try:
        body = response.json()
    except ValueError:
        return False, thread_id, "Backend returned a non-JSON response"

    next_thread_id = str(body.get("thread_id") or thread_id)
    assistant_text = body.get("response") or body.get("error") or "No response text returned by backend"
    return True, next_thread_id, str(assistant_text)


async def _run_single_thread(
    client: httpx.AsyncClient,
    config: RunConfig,
    thread_index: int,
) -> tuple[int, dict[str, Any], set[str]]:
    thread_id = f"{config.thread_prefix}-{thread_index + 1}"
    turns: list[dict[str, Any]] = []
    intents_used: set[str] = set()

    for turn in range(1, config.turns + 1):
        intent = INTENT_SEQUENCE[(thread_index + turn - 1) % len(INTENT_SEQUENCE)]
        intents_used.add(intent)

        user_message = await _generate_user_message_async(
            intent=intent,
            turn=turn,
            thread_index=thread_index + 1,
            optional_prompt=config.prompt,
            history=turns,
        )

        ok, thread_id, assistant_text = await _send_prompt(
            client=client,
            base_url=config.base_url,
            timeout=config.timeout,
            thread_id=thread_id,
            prompt=user_message,
        )

        turns.append(
            {
                "turn": turn,
                "intent": intent,
                "user_message": user_message,
                "agent_response": assistant_text,
                "success": ok,
            }
        )

    thread_payload = {
        "thread_id": thread_id,
        "turns": turns,
    }
    return thread_index, thread_payload, intents_used


async def run_auto_conversation(config: RunConfig) -> dict[str, Any]:
    all_threads: list[dict[str, Any] | None] = [None] * config.threads
    intents_seen: set[str] = set()

    async with httpx.AsyncClient() as client:
        tasks = [
            _run_single_thread(client=client, config=config, thread_index=thread_index)
            for thread_index in range(config.threads)
        ]
        results = await asyncio.gather(*tasks)

    for thread_index, thread_payload, thread_intents in results:
        all_threads[thread_index] = thread_payload
        intents_seen.update(thread_intents)

    ordered_threads: list[dict[str, Any]] = [thread for thread in all_threads if thread is not None]

    result = {
        "thread_count": config.threads,
        "turns_per_thread": config.turns,
        "prompt": config.prompt,
        "intents_covered": sorted(intents_seen),
        "threads": ordered_threads,
    }
    result["log_file"] = _save_conversation_log(result, config.thread_prefix)
    return result


def _print_summary(result: dict[str, Any]) -> None:
    total_turns = 0
    success_count = 0
    for thread in result["threads"]:
        for turn in thread["turns"]:
            total_turns += 1
            if turn["success"]:
                success_count += 1

    print("Auto conversation complete")
    print(f"Threads: {result['thread_count']}")
    print(f"Turns per thread: {result['turns_per_thread']}")
    print(f"Successful turns: {success_count}/{total_turns}")
    print(f"Log file: {result['log_file']}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Automatic conversation runner via backend /chat")
    parser.add_argument("-n", "--turns", type=int, default=6, help="Number of turns per thread")
    parser.add_argument("-m", "--threads", type=int, default=3, help="Number of threads")
    parser.add_argument("--base-url", default="http://localhost:8000", help="Base URL of backend API")
    parser.add_argument("--timeout", type=int, default=30, help="Request timeout in seconds")
    parser.add_argument("--prompt", default=None, help="Optional extra scenario guidance")
    parser.add_argument(
        "--thread-prefix",
        default=f"auto-{uuid.uuid4().hex[:8]}",
        help="Prefix used to generate thread ids",
    )
    args = parser.parse_args()

    if args.turns < 1:
        raise ValueError("turns must be at least 1")
    if args.threads < 1:
        raise ValueError("threads must be at least 1")

    config = RunConfig(
        base_url=args.base_url,
        timeout=args.timeout,
        turns=args.turns,
        threads=args.threads,
        prompt=args.prompt,
        thread_prefix=args.thread_prefix,
    )

    result = asyncio.run(run_auto_conversation(config))
    _print_summary(result)


if __name__ == "__main__":
    main()
