import logging
import sys
import os
import re
from typing import Any

from langchain.agents import create_agent
from langchain.agents.middleware import after_agent, AgentState, ModelRetryMiddleware
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.runtime import Runtime
from langchain.messages import AIMessage, AnyMessage
from langgraph.types import Overwrite
from langchain.agents.middleware import ModelRetryMiddleware

from agent.llm import llm
from agent.prompt import SYSTEM_PROMPT
from agent.tools import (
    validate_user, 
    search_trains,
    check_seat_availability, 
    create_booking,
    process_payment,
    update_booking_status,
    send_notification,
    cancel_booking,
    update_booking
)
from netra import Netra, ConversationType, SpanType, UsageModel


_agent = create_agent(
    model=llm,
    system_prompt=SYSTEM_PROMPT,
    tools=[
        validate_user,
        search_trains,
        check_seat_availability,
        create_booking,
        process_payment,
        update_booking_status,
        send_notification,
        cancel_booking,
        update_booking
    ],
    checkpointer=InMemorySaver(),
    middleware=[
        ModelRetryMiddleware(
            max_delay=10,
        )
    ]
)

def get_response(prompt: str, thread_id: str):
    prev_messages = _agent.get_state({
        "configurable": {"thread_id": thread_id}
    }).values.get("messages", [])
    prev_len = len(prev_messages)
    response = _agent.invoke({
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ]
    }, {
        "configurable": {
            "thread_id": thread_id
        }
    })

    trace_conversation(thread_id, response["messages"][prev_len:])
    return response["messages"][-1].content

def trace_conversation(thread_id: str, messages: list[AnyMessage] | None = None):
    if messages is None:
        messages = _agent.get_state({
            "configurable": {
                "thread_id": thread_id
            }
        }).values["messages"]
    
    assert messages is not None, "Messages should not be None"

    with Netra.start_span("BookingAgent", as_type=SpanType.AGENT) as agent_span:
        Netra.set_session_id(thread_id)
        Netra.set_user_id("Demo")
        Netra.set_tenant_id("Meridian")

        tool_calls = {}

        Netra.add_conversation(
            conversation_type=ConversationType.INPUT,
            content=SYSTEM_PROMPT,
            role="System"
        )

        agent_span.set_attribute("gen_ai.system.role", "system")
        agent_span.set_attribute("gen_ai.system.content", SYSTEM_PROMPT)

        previous_human_message = None

        for i, message in enumerate(messages):
            if message.type == "human":
                Netra.add_conversation(
                    conversation_type=ConversationType.INPUT,
                    content=message.content,
                    role="User"
                )
                agent_span.set_attribute(f"gen_ai.prompt.{i}.role", "user")
                agent_span.set_attribute(f"gen_ai.prompt.{i}.content", message.text)
                previous_human_message = message
            elif message.type == "ai":
                if message.content:
                    Netra.add_conversation(
                        conversation_type=ConversationType.OUTPUT,
                        content=message.content,
                        role="Ai"
                    )

                    agent_span.set_attribute(f"gen_ai.completion.{i}.content", message.text)
                    agent_span.set_attribute(f"gen_ai.completion.{i}.role", "assistant")
                    
                    with Netra.start_span("Agent Response", as_type=SpanType.GENERATION) as response_span:
                        response_span.set_model("gpt-4.1")

                        input_usage = 0
                        output_usage = 0
                        if hasattr(message, 'usage_metadata') and message.usage_metadata:
                            input_usage = message.usage_metadata.get("input_tokens", 0)
                            output_usage = message.usage_metadata.get("output_tokens", 0)

                        i_usage = UsageModel(model="gpt-4.1", units_used=input_usage, usage_type="input")
                        o_usage = UsageModel(model="gpt-4.1", units_used=output_usage, usage_type="output")

                        response_span.set_usage([i_usage, o_usage])
                        response_span.set_attribute("completion", message.text)

                        if previous_human_message:
                            response_span.set_attribute(f"gen_ai.prompt.{i}.role", "user")
                            response_span.set_attribute(f"gen_ai.prompt.{i}.content", previous_human_message.text)
                        response_span.set_attribute(f"gen_ai.completion.{i}.content", message.text)
                        response_span.set_attribute(f"gen_ai.completion.{i}.role", "assistant")
                        
                if hasattr(message, "tool_calls"):
                    for tool_call in message.tool_calls:
                        tool_calls[tool_call["id"]] = {
                            "name": tool_call["name"],
                            "args": tool_call["args"]
                        }

                        Netra.add_conversation(
                            conversation_type=ConversationType.INPUT,
                            content=f"""{tool_call["name"]}({tool_call["args"]})""",
                            role="Tool Call"
                        )
            elif message.type == "tool":
                if message.tool_call_id in tool_calls:
                    tool_calls[message.tool_call_id]["output"] = message.content

                    with Netra.start_span(tool_calls[message.tool_call_id]["name"], as_type=SpanType.TOOL) as tool_span:
                        tool_span.set_attribute("tool.name", tool_calls[message.tool_call_id]["name"])
                        tool_span.set_attribute("tool.args", str(tool_calls[message.tool_call_id]["args"]))
                        tool_span.set_attribute("tool.output", str(message.content))

                Netra.add_conversation(
                    conversation_type=ConversationType.OUTPUT,
                    content=message.content,
                    role="Tool Output"
                )

                agent_span.set_attribute(f"gen_ai.completion.{i}.role", "tool")
                agent_span.set_attribute(f"gen_ai.completion.{i}.tool_call_id", message.tool_call_id)
                agent_span.set_attribute(f"gen_ai.completion.{i}.name", tool_calls[message.tool_call_id]["name"])
                agent_span.set_attribute(f"gen_ai.completion.{i}.content", str(message.content))



if __name__ == "__main__":
    # Test script for the agent
    logging.basicConfig(level=logging.INFO)
    from core.metrics import setup_metrics, shutdown_metrics
    setup_metrics()
    from db.init_db import init_db
    init_db()
    
    try:
        print("\n--- TEST: Train Booking Agent Call ---")
        resp = get_response("Hello, I am user_001. I'd like to book a seat on the Eurostar Express (TRAIN_101) for 2026-04-10 from London St Pancras to Paris Gare du Nord.", "test_rail_thread_01")
        print(f"Final Response: {resp}")
    finally:
        shutdown_metrics()
