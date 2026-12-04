"""Adapters that turn an agent's raw output into the common trajectory format."""

import json

from eval_kit.trajectory.step import Step

# Name given to the step where a LangGraph graph paused for a human (interrupt()).
INTERRUPT = "__interrupt__"


def _parse_result(content):
    """Decode a tool result sent as JSON text.

    Args:
        content: The raw content of a tool message.

    Returns:
        The decoded value (usually a dict) if `content` is valid JSON,
        otherwise `content` unchanged.
    """
    try:
        return json.loads(content)
    except (json.JSONDecodeError, TypeError):
        return content


def from_langchain_messages(messages) -> list[Step]:
    """Rebuild the trajectory of a LangChain agent from its messages.

    A tool call and its result live in two different messages: the call in an
    AIMessage (`tool_calls`, each with a "name", "args" and "id"), the result in
    a later ToolMessage (`content`, linked to its call by `tool_call_id`).
    The function first indexes every result by call id, then walks the calls
    in order and pairs each one with its result.

    LangChain is not imported: messages are read through their attributes, so
    the engine stays independent from the framework.

    Args:
        messages: The `messages` list returned by a LangChain agent.

    Returns:
        One Step per tool call, in the order the agent made them. A call with
        no matching result gets `result=None`.
    """
    results = {}
    for message in messages:
        if hasattr(message, "tool_call_id"):
            results[message.tool_call_id] = _parse_result(message.content)

    steps = []
    for message in messages:
        for call in getattr(message, "tool_calls", None) or []:
            steps.append(
                Step(
                    tool=call["name"],
                    arguments=call["args"],
                    result=results.get(call["id"]),
                )
            )
    return steps


def from_langgraph_updates(chunks) -> list[Step]:
    """Rebuild the path of a LangGraph graph from its streamed updates.

    Run the graph with `graph.stream(..., stream_mode="updates")`: each chunk is
    {node name: what the node wrote}, or {"__interrupt__": (Interrupt, ...)} when
    the graph paused for a human. Give the chunks of every stream call of the
    thread in order (the first run, then each resume): the path continues.

    LangGraph is not imported: an interrupt is read through its `value` attribute.

    Args:
        chunks: The chunks of one or several stream calls, in order.

    Returns:
        One Step per executed node (tool = node name, arguments = {}, result =
        the node's update) and one Step "__interrupt__" per pause (result = the
        values shown to the human).
    """
    steps = []
    for chunk in chunks:
        for node, update in chunk.items():
            if node == INTERRUPT:
                values = [getattr(i, "value", i) for i in (update or ())]
                steps.append(Step(tool=INTERRUPT, arguments={}, result=values))
            else:
                steps.append(Step(tool=node, arguments={}, result=update))
    return steps
