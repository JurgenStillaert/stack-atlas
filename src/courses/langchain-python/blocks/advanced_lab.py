"""Small offline systems used in the advanced studios. Imported by learner code."""

from contextlib import contextmanager
from tempfile import TemporaryDirectory
from pathlib import Path
import sqlite3
from typing import Annotated, TypedDict
from operator import add

from langchain.agents.middleware import ModelRequest, ModelResponse
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain.tools import tool
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.types import interrupt


class ScriptModel(GenericFakeChatModel):
    """The test script supplies tool calls explicitly."""

    def bind_tools(self, tools, **kwargs):
        return self


@tool
def find_record(record: str) -> str:
    """Read a record by its public label."""
    return "found:" + record


@tool
def annotate_record(record: str) -> str:
    """Attach a staff annotation to a record."""
    return "annotated:" + record


def model_request(role, messages, tool_names):
    catalog = {t.name: t for t in (find_record, annotate_record)}
    return ModelRequest(
        model=ScriptModel(messages=iter(["unused"])),
        messages=[HumanMessage(content=m) for m in messages],
        tools=[catalog[name] for name in tool_names],
        system_message=SystemMessage(content="Desk policy"),
        runtime=Runtime(context={"role": role}),
    )


def inspect_hook(middleware, request):
    """Execute one middleware hook and observe exactly what its handler receives."""
    calls = []
    def handler(forwarded):
        calls.append({
            "messages": [m.content for m in forwarded.messages],
            "tools": [t.name for t in forwarded.tools],
            "policy": forwarded.system_message.content,
        })
        return ModelResponse(result=[AIMessage(content="ok")])
    middleware.wrap_model_call(request, handler)
    return calls


class LogState(TypedDict):
    events: Annotated[list[str], add]
    decision: str


def log_graph(saver, review=False):
    def step(state):
        if review:
            decision = interrupt({"latest": state["events"][-1]})
            return {"decision": decision}
        return {"decision": "saved"}
    graph = StateGraph(LogState)
    graph.add_node("step", step)
    graph.add_edge(START, "step")
    graph.add_edge("step", END)
    return graph.compile(checkpointer=saver)


def thread(name):
    return {"configurable": {"thread_id": name}}


@contextmanager
def database():
    """A fresh file for one exercise. Reopen connections inside this scope."""
    with TemporaryDirectory() as directory:
        yield str(Path(directory) / "desk.sqlite")


@contextmanager
def transaction(path):
    """Commit or roll back, then close the database connection."""
    db = sqlite3.connect(path)
    try:
        with db:
            yield db
    finally:
        db.close()


@contextmanager
def open_log(path, review=False):
    with SqliteSaver.from_conn_string(path) as saver:
        yield log_graph(saver, review)


def trajectory(records):
    """Materialize anonymized wire fixtures as native LangChain messages."""
    messages = []
    for row in records:
        if row[0] == "call":
            messages.append(AIMessage(content="", tool_calls=[
                {"name": row[2], "args": {"record": row[3]}, "id": row[1]}]))
        elif row[0] == "result":
            messages.append(ToolMessage(content=row[2], tool_call_id=row[1], status=row[3]))
        else:
            messages.append(AIMessage(content=row[1]))
    return messages


class DeskOrder(TypedDict):
    order: str
    current: str
    requested: str
    event_id: str
    status: str


def approval_graph(saver, decide):
    def approval(state):
        decision = interrupt({"order": state["order"], "proposed": state["requested"]})
        return decide(state, decision)
    graph = StateGraph(DeskOrder)
    graph.add_node("review", approval)
    graph.add_edge(START, "review")
    graph.add_edge("review", END)
    return graph.compile(checkpointer=saver)


@contextmanager
def open_approval(path, decide):
    with SqliteSaver.from_conn_string(path) as saver:
        yield approval_graph(saver, decide)
