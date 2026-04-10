import json
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from netra import Netra

from agent.agent import get_response
from agent.llm import llm


INTENT_SEQUENCE = [
	"book_ticket",
	"confirm_payment",
	"cancel_booking",
	"reschedule_booking",
	"check_availability",
	"booking_status",
]


def _save_conversation_log(payload: dict[str, Any], thread_prefix: str) -> str:
	backend_root = Path(__file__).resolve().parents[2]
	logs_dir = backend_root / "logs"
	logs_dir.mkdir(parents=True, exist_ok=True)

	timestamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
	file_name = f"auto_conversation_{thread_prefix}_{timestamp}.json"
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


def _generate_user_message(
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

	generation_prompt = f"""
You are simulating a railway booking user interacting with a booking agent.

Goal:
- Produce ONE realistic user message for turn {turn} in thread {thread_index}.
- The message intent must be: {intent}.
- Keep it concise (1-2 lines), natural, and self-contained.

Data hints for realism:
- Known user IDs: USR001, USR002, USR003
- Train IDs: TR1001, TR1002, TR1003
- Common classes: 3AC, 2AC, SLEEPER
- Example routes: Delhi-Mumbai, Delhi-Lucknow, Mumbai-Goa

Additional scenario guidance:
{optional_prompt or "No extra guidance"}

Recent thread context:
{history_excerpt or "No previous turns in this thread."}

Respond as strict JSON only:
{{"message": "<user message>"}}
""".strip()

	llm_response = llm.invoke(generation_prompt)
	raw_content = getattr(llm_response, "content", "")
	if isinstance(raw_content, list):
		raw_content = "\n".join(str(item) for item in raw_content)
	raw_content = str(raw_content).strip()

	payload = _extract_json_payload(raw_content)
	if payload and isinstance(payload.get("message"), str) and payload["message"].strip():
		return payload["message"].strip()

	# Fallback keeps the run progressing if the generator returns non-JSON.
	return (
		f"I am USR001 and I need help with intent {intent}. "
		"Please guide me through the next step."
	)


def run_auto_conversation(
	n_turns: int,
	thread_count: int,
	prompt: Optional[str] = None,
	thread_prefix: Optional[str] = None,
) -> dict[str, Any]:
	if n_turns < 1:
		raise ValueError("n_turns must be at least 1")
	if thread_count < 1:
		raise ValueError("thread_count must be at least 1")

	prefix = thread_prefix or f"auto-{uuid.uuid4().hex[:8]}"
	all_threads: list[dict[str, Any]] = []
	intents_seen: set[str] = set()

	for thread_index in range(thread_count):
		thread_id = f"{prefix}-{thread_index + 1}"
		turns: list[dict[str, Any]] = []

		for turn in range(1, n_turns + 1):
			intent = INTENT_SEQUENCE[(thread_index + turn - 1) % len(INTENT_SEQUENCE)]
			intents_seen.add(intent)

			user_message = _generate_user_message(
				intent=intent,
				turn=turn,
				thread_index=thread_index + 1,
				optional_prompt=prompt,
				history=turns,
			)

			Netra.set_session_id(thread_id)
			agent_response = get_response(user_message, thread_id)

			turns.append(
				{
					"turn": turn,
					"intent": intent,
					"user_message": user_message,
					"agent_response": agent_response,
				}
			)

		all_threads.append(
			{
				"thread_id": thread_id,
				"turns": turns,
			}
		)

	result = {
		"thread_count": thread_count,
		"turns_per_thread": n_turns,
		"prompt": prompt,
		"intents_covered": sorted(intents_seen),
		"threads": all_threads,
	}

	result["log_file"] = _save_conversation_log(result, prefix)
	return result
