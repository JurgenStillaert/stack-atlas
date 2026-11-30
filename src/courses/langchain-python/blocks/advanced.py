"""Advanced and expert LangChain studios. These definitions load without an LLM runtime."""

from textwrap import dedent

from ..authoring import case, chapter, lesson, question


DOC = "https://docs.langchain.com/"
OSS = DOC + "oss/python/"
CUSTOM = OSS + "langchain/middleware/custom#dynamically-selecting-tools"
CONTEXT = OSS + "langchain/context-engineering#messages"
GRAPH = OSS + "langgraph/graph-api"
CHECKPOINT = OSS + "langgraph/checkpointers"
INTERRUPT = OSS + "langgraph/interrupts"
HANDOFF = OSS + "langchain/multi-agent/handoffs#basic-implementation"
PATTERNS = OSS + "langchain/multi-agent#performance-comparison"
UNIT = OSS + "langchain/test/unit-testing"
TRACE = DOC + "langsmith/view-traces#details-view"
EVAL = DOC + "langsmith/evaluate-llm-application"
USAGE = OSS + "langchain/models#token-usage"
MIGRATION = OSS + "migrate/langchain-v1"


def code(value):
    return dedent(value).strip() + "\n" if value.strip() else ""


def studio(identifier, title, objective, notes, example, task, source, signature, starter,
           hints, solution, cases, alternative, mistake, kind="lesson", rubric=None,
           *, example_explanation, task_steps, editor_placeholder=None):
    def program(body):
        return "def solve(" + signature + "):\n" + "\n".join(
            "    " + line if line else "" for line in code(body).splitlines()) + "\n"
    return lesson(identifier, title, objective, notes, code(example), task, source,
                  program(starter) if starter else "", hints, program(solution), cases,
                  program(alternative), program(mistake), kind=kind, rubric=rubric,
                  example_explanation=example_explanation, task_steps=task_steps,
                  editor_placeholder=editor_placeholder)


def q(identifier, prompt, options, answer, why, target):
    return question(identifier, prompt, options, answer, why, target)


TOOLS = ["find_record", "annotate_record"]
REQUEST_EXAMPLE = """
from blocks.advanced_lab import model_request

r = model_request("guest", ["old", "new"], ["find_record", "annotate_record"])
preview = r.override(messages=r.messages[-1:], tools=r.tools[:1])
print([m.content for m in preview.messages], [t.name for t in preview.tools])
print(len(r.messages), len(r.tools))
"""
tool_scope = studio(
    "scope-model-tools", "Choose the tools a caller can use",
    "Show a guest the lookup tool and show a staff member every tool offered for this request.",
    [
        "A tool is a named Python action an agent may ask to run. This desk offers a search tool, find_record, and a staff-only writing tool, annotate_record. The registry is the collection of tools the application knows about. A single request may start with only some of those tools.",
        "A ModelRequest groups the information for one model call. Its tools field contains tool objects with a name attribute. Its runtime.context holds facts the application supplies, including the signed-in user's role. A short function that inspects or changes a request on the way to the model is called middleware. Here its job is to choose the tools to show. The service performing a write also needs to check the caller's permission."
    ],
    REQUEST_EXAMPLE, "Implement solve(role, names). Use blocks.advanced_lab.model_request(role, [], names) to inspect the offered tools. Staff see all offered names. Every other role sees find_record only if offered. Preserve order.", CUSTOM,
    "role, names", """
from blocks.advanced_lab import model_request

request = model_request(role, [], names)
allowed = []
for tool in request.tools:
    # TODO: Use the request's role and this tool's name to decide whether to append it.
    pass
return allowed
""",
    ["Where did the caller's role originate?", "A request can offer fewer tools than the full registry.", "Visit request.tools in order and retain reads or tools allowed to staff."],
    """from blocks.advanced_lab import model_request
r = model_request(role, [], names)
return [t.name for t in r.tools if r.runtime.context["role"] == "staff" or t.name == "find_record"]""",
    [case("Guest", ["guest", TOOLS], ["find_record"], "Remove annotation from a guest's request."),
     case("Changed order", ["staff", TOOLS[::-1]], TOOLS[::-1], "Preserve the original tool order."),
     case("No read tool offered", ["other", ["annotate_record"]], [], "Filter the offer without adding missing tools.")],
    """return list(names) if role == "staff" else [name for name in names if name == "find_record"]""",
    "return names",
    example_explanation="The guest request starts with two notes and two tools. override makes a copy containing the newest note and the first tool. The first print shows ['new'] and ['find_record']. The next print shows 2 2 because the original collections still contain both entries. The exercise replaces the example's position-based selection with a role check.",
    task_steps=[
        "Create the request with the supplied role and offered names. Look up the verified role in its runtime context.",
        "Visit each offered tool in order. Add its name if staff may use it or if it is the public lookup tool.",
        "Return your list. Try a guest with only annotate_record available and check that the result is empty."
    ],
)

trim_context = studio(
    "trim-step-context", "Keep the newest notes for one call", "Send only the requested number of recent notes while keeping the desk's standing instruction.",
    [
        "A model's context is the material it can use for one call. A long conversation may contain more notes than the current task needs. A window of size two means sending the two most recent notes, in their original order.",
        "The request stores ordinary messages and a system message in separate places. The system message contains the desk's standing instruction. Limiting the ordinary messages keeps that instruction available. Here every note stands alone. A tool conversation needs its related tool requests and results kept together."
    ],
    """
from blocks.advanced_lab import model_request

request = model_request("guest", ["booked", "packed", "sent"], [])
recent = request.override(messages=request.messages[-2:])
print([m.content for m in recent.messages])
print(recent.system_message.content)
""", "Implement solve(notes, keep). Return a dictionary with policy ('Desk policy') and messages (the newest keep notes, in order). A window of zero returns an empty message list. All keep values are nonnegative.", CONTEXT,
    "notes, keep", """
from blocks.advanced_lab import model_request

request = model_request("guest", notes, [])
# TODO: Select the newest keep ordinary messages, including the zero-window case.
selected = []
return {"policy": request.system_message.content, "messages": [m.content for m in selected]}
""",
    ["Predict notes[-0:] for a nonempty list.", "The system instruction lives outside request.messages.", "Use a conditional for an empty window before slicing."],
    """from blocks.advanced_lab import model_request
r = model_request("guest", notes, [])
view = r.override(messages=r.messages[-keep:] if keep else [])
return {"policy": view.system_message.content, "messages": [m.content for m in view.messages]}""",
    [case("Window", [["a", "b", "c"], 2], {"policy":"Desk policy","messages":["b","c"]}, "Keep the most recent notes in chronological order."),
     case("Zero", [["secret"], 0], {"policy":"Desk policy","messages":[]}, "A zero-length window contains no notes.")],
    "start = max(0, len(notes) - keep)\nreturn {'policy': 'Desk policy', 'messages': notes[start:]}",
    "return {'policy': 'Desk policy', 'messages': notes[-keep:]}",
    example_explanation="There are three successive notes, 'booked', 'packed' and 'sent'. Taking the last two keeps ['packed', 'sent']. The second print shows Desk policy because copying a smaller messages list leaves the separate system message in place.",
    task_steps=[
        "Build a request for the supplied notes. Choose an empty list when keep is zero.",
        "For a positive keep, select that many messages from the end. Use the content field to turn each message into a string.",
        "Return messages and policy in a dictionary. Try a window larger than the history and a window of zero."
    ],
)

HOOK_REFERENCE = """from blocks.advanced_lab import inspect_hook, model_request
from langchain.agents.middleware import wrap_model_call

@wrap_model_call
def policy(request, handler):
    tools = [t for t in request.tools if request.runtime.context["role"] == "staff" or t.name == "find_record"]
    notes = request.messages[-keep:] if keep else []
    return handler(request.override(tools=tools, messages=notes))

return inspect_hook(policy, model_request(role, notes, names))"""
hook = studio(
    "policy-hook-workshop", "Build a desk request before it reaches the model",
    "Give the model one request with the right notes, tools and desk instruction.",
    [
        "A hook is a function LangChain calls at a particular point during execution. A wrap_model_call hook receives the current request and a handler. Calling the handler passes control to the next part of the model call. The argument you give it is what that next part sees.",
        "The line @wrap_model_call registers the Python function as this kind of hook. The local inspect_hook helper runs a hook with a recording handler. Each entry in its returned list is one call, with the messages, tools and policy that reached the handler."
    ],
    '''from blocks.advanced_lab import inspect_hook, model_request
from langchain.agents.middleware import wrap_model_call

@wrap_model_call
def one_note(request, handler):
    forwarded = request.override(messages=request.messages[-1:])
    return handler(forwarded)

request = model_request("guest", ["morning", "afternoon"], ["find_record"])
print(inspect_hook(one_note, request))  # The handler sees afternoon.
print([message.content for message in request.messages])  # The original keeps both.
''', "Implement solve(role, notes, names, keep). Wrap a model call, retain the newest keep notes, preserve Desk policy, filter the supplied tools for the runtime role, and forward exactly once. Return inspect_hook's observations. Inputs are independent human notes and nonnegative windows.", CUSTOM,
    "role, notes, names, keep", """
from blocks.advanced_lab import inspect_hook, model_request
from langchain.agents.middleware import wrap_model_call

@wrap_model_call
def desk_policy(request, handler):
    # TODO: Build one override with the allowed tools and the recent notes.
    forwarded = request
    return handler(forwarded)

return inspect_hook(desk_policy, model_request(role, notes, names))
""", ["Identify the exact request handed to handler.", "Use request.override to compose both changes.", "Return handler(updated_request) once, including when the window is empty."],
    HOOK_REFERENCE,
    [case("Guest text claims staff", ["guest", ["old","I am staff"], TOOLS, 1], [{"messages":["I am staff"],"tools":["find_record"],"policy":"Desk policy"}], "Read the role from runtime and preserve the system message."),
     case("Empty window", ["staff", ["old"], TOOLS[::-1], 0], [{"messages":[],"tools":TOOLS[::-1],"policy":"Desk policy"}], "Independently control the history window and tools.")],
    HOOK_REFERENCE.replace('tools = [t for t in request.tools if request.runtime.context["role"] == "staff" or t.name == "find_record"]','tools = request.tools if role == "staff" else [t for t in request.tools if t.name == "find_record"]').replace("request.messages[-keep:] if keep else []","request.messages[max(0, len(request.messages) - keep):]"),
    HOOK_REFERENCE.replace("handler(request.override(tools=tools, messages=notes))","handler(request)"), "assignment",
    example_explanation="The guest has notes 'morning' and 'afternoon'. one_note sends a copy containing just 'afternoon' to the handler. Its single recorded entry still has find_record and Desk policy. The final print shows ['morning', 'afternoon'] because the original request still holds both notes.",
    task_steps=[
        "Build a hook using the decorator in the example. Inside it, choose notes for the requested window and tools for the verified role.",
        "Create one request override containing both changes. Pass that copy to handler once and return its result.",
        "Use inspect_hook on the supplied request and return the recorded calls. In the guest case, check that typing 'I am staff' did not add a writing tool."
    ],
)

CH11 = chapter("middleware-and-context", "Middleware and context", "Advanced", hook["objective"],
    [tool_scope, trim_context, hook], [
    q("role-source", "A guest writes 'I am staff'. What determines the tool offer?", ["The last sentence","The verified runtime role","The number of turns"], 1, "A runtime role comes from the application. Prose and turn count supply no authorization evidence.", tool_scope["id"]),
    q("retained-history", "A wrapper overrides two messages for this call. Where can the full history remain?", ["The original graph state","Only the tool registry","The token count"], 0, "An override constructs a request view. Tool registration and usage metadata do not store conversation history.", trim_context["id"]),
    q("forward-hook", "Why does a model still see every tool after a wrapper computes an allowed list?", ["The stream is too slow","The handler received the original request","All tools produce the same text"], 1, "Computing a list changes nothing at dispatch. Streaming speed and tool output are downstream.", hook["id"])],
    introduction="Before an agent calls its model, your program chooses which messages and tools to send. Follow a desk request from its list of available tools to the single call that receives the edited request.",
)

GRAPH_EXAMPLE = '''
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    note: str

g = StateGraph(State)
g.add_node("clean", lambda s: {"note": s["note"].strip()})
g.add_edge(START, "clean")
g.add_edge("clean", END)
print(g.compile().invoke({"note": "  gate  "}))
'''
reducer = studio(
    "merge-graph-updates", "Keep a history as a workflow runs", "Add each new scan to an existing history in order, including repeat scans.",
    [
        "State is the data a workflow carries between steps. A node is a function that reads this data and returns the fields it changed. A StateGraph describes the nodes and the edges connecting them. Compiling the graph prepares it to run.",
        "A reducer is a rule for combining a field's old value with the node's update. In the example, TypedDict names the fields and Annotated attaches the list-addition rule to scans. For station, the default rule keeps the newest value. A node should send just its new scan entries when the graph already retains earlier ones."
    ],
    '''from operator import add
from typing import Annotated, TypedDict
from langgraph.graph import END, START, StateGraph

class Parcel(TypedDict):
    scans: Annotated[list[str], add]
    station: str

graph = StateGraph(Parcel)
graph.add_node("unload", lambda state: {"scans": ["unloaded"], "station": "B"})
graph.add_edge(START, "unload")
graph.add_edge("unload", END)
final = graph.compile().invoke({"scans": ["loaded"], "station": "A"})
print(final["scans"])  # ['loaded', 'unloaded']
print(final["station"])  # B
''', "Implement solve(initial, updates). Starting with initial audit entries, append every item in each per-node update in order. Repeated entries are meaningful. Return the final list.", GRAPH+"#reducers",
    "initial, updates", """
history = list(initial)
for update in updates:
    # TODO: Merge this new batch into the accumulated history.
    pass
return history
""",
    ["Inspect a node that emits an empty delta.", "Choose an additive reducer for history.", "Extend the existing list exactly once per update."],
    "history = list(initial)\nfor delta in updates:\n    history.extend(delta)\nreturn history",
    [case("Multiple updates", [["begin"], [["red"],[],["red"]]], ["begin","red","red"], "Merge the delta without dropping prior entries or removing repeats."),
     case("No node updates", [["only"], []], ["only"], "Retain initial state when there are no updates.")],
    "from itertools import chain\nreturn list(chain(initial, *updates))", "return updates[-1] if updates else initial",
    example_explanation="The parcel enters with scans ['loaded'] and station 'A'. The unload node produces ['unloaded'] and 'B'. List addition joins the scans, so the first line is ['loaded', 'unloaded']. Replacing station gives B on the second line.",
    task_steps=[
        "Copy the initial entries to form your running history.",
        "Visit the update lists in order. Add every entry in the current list once, including repeats.",
        "Return the accumulated list. Test an empty update between two identical scans and inspect their order."
    ],
)

route = studio(
    "route-a-state", "Choose the next workflow step", "Decide whether a record should finish, be checked again or go to a person.",
    [
        "An edge tells a graph which step comes next. A conditional edge makes that choice by calling a function on the current state. The function can return a route name such as 'manual'; the graph connects that name to the appropriate next step.",
        "Here a checker can accept a record, spend another attempt, or send an unresolved case to a person. Order matters when two conditions are true at once. A success on the last attempt still finishes the job."
    ],
    """
def shipping_route(state):
    if state["weight"] >= 10:
        return "inspect"
    return "standard"

for weight in [7, 12]:
    print(weight, shipping_route({"weight": weight}))
""", "Implement solve(accepted, attempts, limit). Return 'finish' on acceptance, 'manual' when attempts has reached or exceeded limit, and 'retry' otherwise.", GRAPH+"#conditional-edges",
    "accepted, attempts, limit", """
# TODO: Handle a successful check before inspecting the remaining attempts.
if attempts >= limit:
    return "manual"
return "retry"
""",
    ["Which observation makes additional attempts unnecessary?", "Acceptance takes precedence on a boundary.", "Use >= for a previously exhausted budget."],
    "if accepted:\n    return 'finish'\nreturn 'retry' if attempts < limit else 'manual'",
    [case("Late success", [True,3,3],"finish","Test acceptance before exhaustion."),case("Still open",[False,1,2],"retry","Retry unresolved records with remaining budget."),case("Over limit",[False,4,2],"manual","Exhausted records require the manual route.")],
    "return 'finish' if accepted else ('manual' if attempts >= limit else 'retry')",
    "return 'manual' if attempts >= limit else 'retry'",
    example_explanation="The sample decides whether to send a parcel for weighing. At weight 7 the recorded route is 'standard'. At weight 12 it is 'inspect' because the threshold is 10. Both routes come from the same small function, which is the part a conditional edge calls.",
    task_steps=[
        "First handle a record whose accepted flag is true. It can finish even if the attempt count has reached the limit.",
        "For an unresolved record, compare attempts with limit to choose manual review or another try.",
        "Return the exact route name. Check both success on the final attempt and an unresolved record already over budget."
    ],
)

BOUNDED = '''from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    used: int
    status: str

def step(s):
    used = s["used"] + 1
    if outcomes[used - 1]:
        status = "accepted"
    elif used >= min(limit, len(outcomes)):
        status = "manual"
    else:
        status = "retry"
    return {"used": used, "status": status}

if not outcomes or limit <= 0:
    return {"used": 0, "status": "manual"}
g = StateGraph(State)
g.add_node("try", step)
g.add_edge(START, "try")
g.add_conditional_edges("try", lambda s: s["status"], {"retry":"try", "manual":END, "accepted":END})
return g.compile().invoke({"used":0, "status":"retry"}, {"recursion_limit":limit + 3})'''
bounded = studio("bounded-graph-workshop","Build a verifier that knows when to stop","Check one observation at a time and stop on success or when the available attempts run out.",
    [
        "A retry repeats a step after an unsuccessful check. The budget is the maximum number of observations the workflow may consume. State needs both a counter for used observations and a status describing the next action.",
        "START marks where execution begins and END marks completion. A conditional edge can return to the same node while its status is 'retry'. A recursion limit is a separate framework safety limit on the number of steps. Choose a limit that allows the planned workflow to finish normally."
    ],
    GRAPH_EXAMPLE, "Implement solve(outcomes, limit) for a list of booleans and a nonnegative budget. Consume at most limit values. Return {'used': count, 'status': 'accepted' or 'manual'}. Stop immediately on success, even on the last permitted step. Implement a StateGraph and use Check to exercise its boundaries.", GRAPH+"#conditional-edges",
    "outcomes, limit","""
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    used: int
    status: str

# TODO: Handle an empty list or zero budget. Then define a node that consumes one observation.
graph = StateGraph(State)
# TODO: Connect the node to START, to itself on retry, and to END when finished.
return {"used": 0, "status": "manual"}
""",["Sketch the stop conditions before adding a looping edge.","Carry a counter in the state. Guard empty inputs before entering the graph.","Map both terminal routes to END and the retry route back to the check node."],
    BOUNDED, [case("Stop after success",[[False,True,True],3],{"used":2,"status":"accepted"},"Stop consuming values once accepted."),case("Bounded retries",[[False,False,True],2],{"used":2,"status":"manual"},"Apply the budget before reading another value."),case("No inputs",[[],3],{"used":0,"status":"manual"},"A graph with no observations should take no steps."),case("No budget",[[True],0],{"used":0,"status":"manual"},"Check the budget before entering the loop.")],
    "values = outcomes[:limit]\nfor used, ok in enumerate(values, 1):\n    if ok:\n        return {'used':used, 'status':'accepted'}\nreturn {'used':len(values), 'status':'manual'}",
    "return {'used':len(outcomes), 'status':'accepted' if any(outcomes) else 'manual'}","assignment",
    example_explanation="In the example the graph starts with {'note': '  gate  '}. Its single clean node removes the outer spaces, then the edge to END stops execution. The result is {'note': 'gate'}. Your verifier follows the same build-compile-invoke sequence, adding a route back to its check node when another observation is available.",
    task_steps=[
        "Handle a zero budget or empty outcomes list before entering the graph. These cases use zero checks and go to manual review.",
        "Define state with used and status. Write a node that reads the next boolean observation, updates the count and chooses accepted, retry or manual.",
        "Connect START to your node. Route retry back to the node and the terminal statuses to END. Compile and run with the initial state.",
        "Check [False, True, True] with budget 3. Success on the second observation should leave the third value unused."
    ],
)
CH12 = chapter("langgraph-workflows","LangGraph workflows","Advanced",bounded["objective"],[reducer,route,bounded],[
    q("delta","An additive log contains A. A node returns [A,B]. What is stored?",["A,B","A,A,B","B"],1,"The reducer concatenates the entire delta with the old list. Replacement would produce the first answer.",reducer["id"]),
    q("last-try","A validator succeeds on its final permitted attempt. Which edge wins here?",["Retry","Manual review","Finish"],2,"The success predicate already holds. Retrying spends work and manual review discards the accepted result.",route["id"]),
    q("stop-condition","Which design gives a user a manual-review result after two failures?",["A conditional edge with a state counter","Only raising the recursion limit","A fixed cycle without state"],0,"A counter supplies application-level termination. Raising an execution limit or cycling unconditionally supplies no manual-review outcome.",bounded["id"])],
    introduction="A workflow is a sequence of steps your program controls. LangGraph represents the steps as functions, the paths between them as edges, and their shared data as state. Build a verifier that remembers its progress and knows when to stop.",
)

LOG_EXAMPLE = '''
from blocks.advanced_lab import database, open_log, thread

with database() as path:
    with open_log(path) as graph:
        graph.invoke({"events":["checked in"]}, thread("north"))
    with open_log(path) as fresh_graph:
        print(fresh_graph.get_state(thread("north")).values["events"])
'''
threads = studio("read-checkpoint-threads","Read two saved conversations","Reopen the local database and recover the correct event history for each conversation.",
    [
        "A checkpoint is a saved copy of a graph's progress. A thread is a sequence of checkpoints for one conversation or job. Its thread_id tells the graph which sequence to read or update. Two people can share the same app while keeping separate histories.",
        "SQLite stores records in a local file. database() supplies that file's path, open_log(path) opens a graph backed by the file, and thread(name) makes the configuration containing the thread ID. Closing a with block closes its connection. The file stays available for a new connection inside the outer database block."
    ], LOG_EXAMPLE,
    "Implement solve(rows, requested). Each row is [thread_id, event]. Record it with graph.invoke({'events':[event]}, thread(id)). Reopen the graph and return one history per requested ID in order. A missing thread yields [].",CHECKPOINT+"#get-state",
    "rows, requested","""
from blocks.advanced_lab import database, open_log, thread

histories = []
with database() as path:
    with open_log(path) as writer:
        # TODO: Save each event to the thread named in its row.
        pass
    with open_log(path) as reader:
        # TODO: Read one latest history per requested ID, in the requested order.
        pass
return histories
""",
    ["What value identifies a checkpoint stream?","Get the snapshot using the same thread ID as the writer.","Read snapshot.values.get('events', []) on the reopened graph."],
    '''from blocks.advanced_lab import database, open_log, thread
with database() as path:
    with open_log(path) as graph:
        for key, event in rows:
            graph.invoke({"events":[event]}, thread(key))
    with open_log(path) as reader:
        return [reader.get_state(thread(k)).values.get("events", []) for k in requested]''',
    [case("Interleaved threads",[[["a","red"],["b","blue"],["a","amber"]],["b","a","x"]],[["blue"],["red","amber"],[]],"Read each requested thread's own checkpoint."),case("Fresh database",[[],["missing"]],[[]],"A new thread has no events.")],
    "return [[event for label,event in rows if label == k] for k in requested]",
    "return [[event for key,event in rows] for k in requested]",
    example_explanation="The first graph records 'checked in' for thread 'north' and closes. The second graph opens the same file and reads the latest saved state for 'north'. It prints ['checked in'] because the event survived the replacement of both graph and connection.",
    task_steps=[
        "Open one database and a writing graph. For each [ID, event] row, invoke it with a one-element events list on that ID's thread.",
        "Close the writing graph. Open a reading graph against the same path and visit requested IDs in their supplied order.",
        "Read the events from each snapshot's values. Add [] for an unknown ID and return the ordered list of histories."
    ],
)

RESUME_EXAMPLE = '''
from blocks.advanced_lab import database, open_log, thread
from langgraph.types import Command

with database() as path:
    with open_log(path, review=True) as app:
        paused = app.invoke({"events":["inspect lot 7"]}, thread("A"))
        print(paused["__interrupt__"][0].value)
    with open_log(path, review=True) as app:
        print(app.invoke(Command(resume="release"), thread("A"))["decision"])
'''
pause = studio("inspect-pending-work","Read a question waiting for review","Display the question a paused job is asking and tell whether its work is still pending.",
    [
        "A graph can ask a person for input halfway through a task. Calling interrupt inside a node saves its progress and returns a question to the caller. The question's data is called the payload. It can contain an order number or a description that a reviewer needs to see.",
        "The lab exposes pending questions in the invocation result under __interrupt__. Each entry's value holds its payload. The checkpoint also has a next field listing scheduled work. A nonempty next field indicates a step still waiting to finish."
    ],
    RESUME_EXAMPLE,"Implement solve(id, events) for a nonempty event list. Use open_log(path, review=True). Pause on these events and return {'question': the interrupt payload, 'pending': whether the checkpoint has a next step}.",INTERRUPT+"#resuming-interrupts",
    "id, events","""
from blocks.advanced_lab import database, open_log, thread

with database() as path, open_log(path, review=True) as app:
    config = thread(id)
    paused = app.invoke({"events": events}, config)
    # TODO: Read the interrupt payload and find out whether this thread still has a next step.
    return {"question": None, "pending": False}
""",
    ["Look at the outer result on a paused run.","An interrupt record exposes its value. The snapshot has a next tuple.","The log graph asks about the latest event."],
    '''from blocks.advanced_lab import database, open_log, thread
with database() as path, open_log(path, review=True) as app:
    config = thread(id)
    result = app.invoke({"events":events}, config)
    return {"question":result["__interrupt__"][0].value,"pending":bool(app.get_state(config).next)}''',
    [case("Newest event",["a",["old","new"]],{"question":{"latest":"new"},"pending":True},"Read .value on the pending interrupt and leave the node suspended."),case("One event",["b",["weigh"]],{"question":{"latest":"weigh"},"pending":True},"The newest event becomes the proposed action.")],
    "return {'question': {'latest': events[-1]}, 'pending': True}",
    "return {'question': {'latest': events[0]}, 'pending': False}",
    example_explanation="Thread 'A' receives the event 'inspect lot 7'. Its first call prints {'latest': 'inspect lot 7'}, the pending question. A later call supplies Command(resume='release') to answer it, so the second print is release. The exercise takes its reading between these two actions, while the question is still pending.",
    task_steps=[
        "Open a log with review=True and create the configuration for the supplied ID.",
        "Invoke it with all supplied events. Read the first interrupt's value for the displayed question.",
        "Inspect the same thread's saved next field to determine whether work remains. Return question and pending before answering the interrupt."
    ],
)

RECOVER = '''from blocks.advanced_lab import database, open_log, thread
from langgraph.types import Command
with database() as path:
    with open_log(path, review=True) as writer:
        for key, event in jobs:
            writer.invoke({"events":[event]}, thread(key))
    with open_log(path, review=True) as worker:
        worker.invoke(Command(resume=decision), thread(selected))
    with open_log(path, review=True) as reader:
        result = {}
        for key, _ in jobs:
            snapshot = reader.get_state(thread(key))
            result[key] = [snapshot.values["events"][-1], snapshot.values.get("decision", "pending")]
        return result'''
recover = studio("recover-one-workflow","Continue one selected job after a restart","Answer one waiting job and show that the other jobs are still waiting.",
    [
        "A worker is the running program that executes a graph. When it stops, its local variables disappear. A new worker can reopen the checkpoint file and use the same thread ID to find the unfinished job.",
        "Command(resume=value) supplies the answer to a waiting interrupt. The resumed node receives that value and completes its work. The review screen therefore needs to carry the selected job's thread ID as well as the human decision."
    ],
    RESUME_EXAMPLE,"Implement solve(jobs, selected, decision). Jobs are [unique thread ID, event] pairs, selected is one of them, and decision is a nonempty reviewer answer. Pause all jobs, close and reopen the graph, resume only selected, then reopen and read back {id: [event, decision_or_'pending']}.",CHECKPOINT+"#threads",
    "jobs, selected, decision","""
from blocks.advanced_lab import database, open_log, thread
from langgraph.types import Command

result = {}
with database() as path:
    with open_log(path, review=True) as writer:
        # TODO: Submit each job on its own thread.
        pass
    with open_log(path, review=True) as worker:
        # TODO: Resume the selected thread using the supplied decision.
        pass
    with open_log(path, review=True) as reader:
        # TODO: Read back every original thread and build the result.
        pass
return result
""",["Identify what persists after a worker is replaced.","Recreate the graph against the same SQLite path.","Inspect each thread separately after Command(resume=decision)."],
    RECOVER,[case("Resume second",[[["A","ship"],["B","hold"]],"B","reject"],{"A":["ship","pending"],"B":["hold","reject"]},"Carry the selected ID when dispatching the resume command."),case("Three threads",[[["A","1"],["B","2"],["C","3"]],"A","approve"],{"A":["1","approve"],"B":["2","pending"],"C":["3","pending"]},"Reopen the original file and inspect all parked threads.")],
    "return {key:[event, decision if key == selected else 'pending'] for key,event in jobs}",
    "return {key:[event, decision] for key,event in jobs}","assignment",
    example_explanation="The writer leaves an unanswered review for thread 'A'. A fresh open_log call reopens the file, and the resume command still reaches A. The prints are {'latest': 'inspect lot 7'} and release. With several threads, every ID except the selected one should still have its original unanswered review.",
    task_steps=[
        "Use the first graph connection to submit each [ID, event] as a separate thread and leave the reviews waiting.",
        "Open a second connection to the same file. Invoke Command(resume=decision) with the selected thread's configuration.",
        "Open a third connection for reading. For each original thread collect its latest event and its decision, using 'pending' when there is no decision.",
        "Try selecting B from two jobs. Inspect A's row as well as B's to test isolation."
    ],
)
CH13 = chapter("persistence-and-recovery","Persistence and recovery","Advanced",recover["objective"],[threads,pause,recover],[
    q("disk-saver","A replacement worker sees no events. The old worker used an in-memory saver. What persists across this restart?",["The graph name","Nothing in that saver","Every thread with the same ID"],1,"A thread ID names records inside a saver. Reusing a name cannot reconstruct discarded process memory.",threads["id"]),
    q("payload","Which value belongs on a waiting review screen?",["The interrupt's .value","The installed package version","The final answer"],0,"The payload contains the proposal. A version has no proposal and the final answer requires a decision.",pause["id"]),
    q("resume-target","The database holds three paused threads. What selects the intended one?",["The latest submission time","The list order","The original thread_id in the invocation config"],2,"Checkpoints are addressed by thread. Position and time do not identify the intended review.",recover["id"])],
    introduction="A workflow sometimes pauses while someone reviews a request. Learn how a saved record called a checkpoint lets a replacement worker reopen the right conversation and continue where it stopped.",
)

DECISION = '''if decision["action"] == "reject":
    return {"current": current, "status": "rejected"}
value = decision["value"] if decision["action"] == "edit" else proposed
return {"current":value, "status":"applied"}'''
decision = studio("interpret-approval","Apply a reviewer's decision","Work out which label an order should have after an approval, rejection or edit.",
    [
        "A proposal is the change the agent would like to make. Current is the value stored before anyone reviews it. A decision contains an action describing what the reviewer chose. Approval uses the proposal, rejection retains the current value, and an edit supplies a replacement.",
        "When a graph pauses for review, a small decision-handling function can turn the answer into a state update. The example's function only handles an edit. The exercise expands that behavior to all three actions."
    ],
    '''from blocks.advanced_lab import database, open_approval, thread
from langgraph.types import Command

def review(state, answer):
    return {"current": answer["value"], "status": "reviewed"}

with database() as path, open_approval(path, review) as app:
    config = thread("edit-9")
    waiting = app.invoke({"order":"A","current":"shelf 1","requested":"shelf 2",
                          "event_id":"edit-9","status":"waiting"}, config)
    print(waiting["__interrupt__"][0].value)  # What the reviewer sees.
    answer = {"action":"edit","value":"shelf 3"}
    updated = app.invoke(Command(resume=answer), config)
    print(updated["current"])  # The human changed the proposal.
''',"Implement solve(current, proposed, decision). decision.action is approve, reject or edit. An edit also contains value. Return {current, status}; status is 'rejected' for a rejection or 'applied' otherwise.",INTERRUPT+"#review-and-edit-state",
    "current, proposed, decision","""
action = decision["action"]
# TODO: Select the resulting value and status for reject, approve and edit.
return {"current": current, "status": "waiting"}
""",
    ["Which actions can change current?","A replacement comes from the reviewer only on edit.","Build the status and resulting value together."], DECISION,
    [case("Reject",["east","west",{"action":"reject"}],{"current":"east","status":"rejected"},"Preserve the stored value on rejection."),case("Correct the proposal",["old","alpha",{"action":"edit","value":"beta"}],{"current":"beta","status":"applied"},"Take the reviewed value on edit."),case("Approve",["a","b",{"action":"approve"}],{"current":"b","status":"applied"},"Apply the original proposal on approval.")],
    "action = decision['action']\nvalue = {'reject':current,'approve':proposed,'edit':decision.get('value')}[action]\nreturn {'current':value,'status':'rejected' if action == 'reject' else 'applied'}",
    "return {'current': proposed, 'status':'applied'}",
    example_explanation="Order A currently has 'shelf 1' and the proposal is 'shelf 2'. The first print is {'order': 'A', 'proposed': 'shelf 2'}, which is what the reviewer sees. The reviewer enters 'shelf 3'. On resume the review function returns this replacement, so the second print is shelf 3.",
    task_steps=[
        "Read the action in the decision dictionary. On reject, combine the original current value with status 'rejected'.",
        "For approve use proposed. For edit use the reviewer's value. Set status to 'applied' for either of these actions.",
        "Return a dictionary with current and status. Test using different strings for current, proposed and the edited value so each branch is visible."
    ],
)

dedup = studio("idempotent-order-events","Recognize a repeated delivery","Recognize a repeat of an earlier operation and preserve two different changes that happen to use the same label.",
    [
        "An operation ID is a unique name for one requested change. A delivery is one attempt to tell the worker about that operation. If the worker's acknowledgment gets lost, the same operation can arrive twice. Repeating a delivery should leave the effect unchanged; this property is called idempotence.",
        "A primary key makes a database accept only one record with that key. In SQLite, INSERT OR IGNORE keeps an existing row when an insert duplicates its primary key. This is a durable way to remember which operations have already taken effect."
    ],
    '''import sqlite3
with sqlite3.connect(":memory:") as db:
    db.execute("create table seen (event text primary key)")
    db.executemany("insert or ignore into seen values (?)", [("r1",), ("r1",), ("r2",)])
    print(db.execute("select count(*) from seen").fetchone()[0])''',
    "Implement solve(rows). Each [id, label] is an accepted delivery. Keep the first accepted label per operation ID. Return the ordered list of stored labels. Different IDs may carry the same label.",INTERRUPT+"#side-effects-called-before-interrupt-must-be-idempotent",
    "rows","""
seen = set()
labels = []
for operation_id, label in rows:
    # TODO: Record this label only on the first delivery of its operation ID.
    pass
return labels
""",["What distinguishes a retry from a second genuine edit?","Record the operation ID when its first effect commits.","Track seen IDs and append the label once."],
    "ledger = {}\nfor event,label in rows:\n    ledger.setdefault(event,label)\nreturn list(ledger.values())",
    [case("Replay and similar edits",[[["x","A"],["x","A"],["y","A"]]],["A","A"],"Deduplicate IDs, preserving distinct requests that share a label."),case("Conflicting replay",[[["y","old"],["y","new"]]],["old"],"First committed payload wins for an existing ID.")],
    "seen = set()\nout = []\nfor event, label in rows:\n    if event not in seen:\n        out.append(label)\n        seen.add(event)\nreturn out",
    "return [label for event,label in rows]",
    example_explanation="The example sends IDs r1, r1 and r2 into an initially empty table. The first r1 inserts a row, the repeated r1 is ignored, and r2 inserts a second row. The count printed at the end is 2. Two different IDs can still represent two genuine changes to the same label.",
    task_steps=[
        "Start a collection for operation IDs you have already processed and a list for stored labels.",
        "For each [id, label], append the label only on the first delivery of that ID. Remember the ID at that point.",
        "Return labels in commit order. Test two different IDs carrying the same label and a repeated ID carrying a changed label."
    ],
)

LEDGER_REF = '''from blocks.advanced_lab import database, transaction
with database() as path:
    with transaction(path) as db:
        db.execute("create table decisions(id text primary key, status text, value text)")
    for key, proposed, decision in deliveries:
        with transaction(path) as db:
            action = decision["action"]
            value = decision.get("value", proposed)
            db.execute("insert or ignore into decisions values (?,?,?)", (key,action,value))
    with transaction(path) as db:
        history = [row[0] for row in db.execute("select value from decisions where status != 'reject' order by rowid")]
    return {"current":history[-1] if history else initial, "history":history}'''
ledger = studio("replay-review-workshop","Recover the history of reviewed changes","Rebuild the order's current label and its history from the first decision on each change.",
    [
        "A ledger is a record of what was decided, stored in the order decisions were made. A transaction groups database work so a decision is either recorded completely or left unapplied. A new connection can read the committed decisions after a worker restarts.",
        "Write each operation's first decision to the ledger, including a rejection. Later recover the applied-label history from the approved and edited entries. Keeping the reason for skipping a change prevents a later delivery from accidentally reversing a rejection."
    ],
    """
from blocks.advanced_lab import database, transaction

with database() as path:
    with transaction(path) as db:
        db.execute("create table receipts (id text primary key, action text)")
        db.execute("insert into receipts values (?, ?)", ("ticket-4", "reject"))
    with transaction(path) as db:
        db.execute("insert or ignore into receipts values (?, ?)", ("ticket-4", "approve"))
    with transaction(path) as db:
        print(db.execute("select id, action from receipts").fetchall())
""","Implement solve(initial, deliveries). Each delivery contains [id, proposal, decision], with decision shaped as in the approval lesson. Process through fresh connections to one SQLite file. Return {current, history} where history lists applied labels in commit order. Preserve first decisions even if a later replay changes them.",INTERRUPT+"#side-effects-called-before-interrupt-must-be-idempotent",
    "initial, deliveries","""
from blocks.advanced_lab import database, transaction

with database() as path:
    with transaction(path) as db:
        # TODO: Create a decisions table whose primary key identifies one operation.
        pass
    for operation_id, proposal, decision in deliveries:
        # TODO: Write the first decision for this ID in a fresh transaction.
        pass
    # TODO: Read committed decisions in order and build current and history.
return {"current": initial, "history": []}
""",["Record a rejection too: a later approval with the same ID has already been decided.","Use one durable unique operation ID per decision.","Reconstruct history from accepted and edited rows ordered by first delivery."],
    LEDGER_REF,[case("Multiple decisions and replay",["old",[["1","x",{"action":"reject"}],["1","x",{"action":"approve"}],["2","y",{"action":"edit","value":"z"}],["2","y",{"action":"approve"}]]],{"current":"z","history":["z"]},"Deduplicate every decision before deriving applied labels."),case("Same label, different requests",["a",[["x","b",{"action":"approve"}],["y","b",{"action":"approve"}]]],{"current":"b","history":["b","b"]},"A repeated value with a different ID is a distinct commit."),case("No change",["a",[]],{"current":"a","history":[]},"Fall back to the initial label for an empty ledger.")],
    "seen = set()\nhistory = []\nfor key, proposed, decision in deliveries:\n    if key in seen:\n        continue\n    seen.add(key)\n    if decision['action'] != 'reject':\n        history.append(decision.get('value',proposed))\nreturn {'current':history[-1] if history else initial,'history':history}",
    LEDGER_REF.replace("id text primary key","id text"),"assignment",
    example_explanation="The first connection stores ('ticket-4', 'reject'). The next connection receives an approval for the same ID. Its insert encounters the existing primary key, so reopening the database still prints [('ticket-4', 'reject')]. The exercise uses the same first-decision rule while building the ordered label history.",
    task_steps=[
        "Create one SQLite file and a decisions table with a unique operation ID. Use a fresh transaction for each delivery.",
        "Store each first decision with its action and selected label. For an edit use the reviewer's value, and keep rejections in the ledger.",
        "After reopening, select only applied labels in first-delivery order. Set current from the last applied label or from initial if there were none.",
        "Replay a rejection with a conflicting approval. Inspect both the returned history and the current label."
    ],
)
CH14 = chapter("human-approval","Human approval","Advanced",ledger["objective"],[decision,dedup,ledger],[
    q("edit-action","A reviewer changes a proposed label from B to C. Which value is committed?",["A, the original","B, the proposal","C, the reviewed value"],2,"Editing supplies a replacement. A rejection would retain A and an approval would choose B.",decision["id"]),
    q("dedup-key","Two independent requests both set label A. What distinguishes them?",["The operation IDs","The labels","The machine hostname"],0,"A distinct operation ID identifies a distinct request. A label or worker may repeat.",dedup["id"]),
    q("replayed-reject","After rejecting request 42 a worker receives approve(42). What preserves the decision?",["Saving approvals only","A durable record for its rejection","Counting labels"],1,"Recording every terminal decision closes the operation ID. An approval-only log or a label count loses that fact.",ledger["id"])],
    introduction="An approval workflow asks a person before changing a stored value. Follow one change from proposal to decision, then handle a delivery that arrives twice without applying the same change twice.",
)

HANDOFF_EXAMPLE = '''
from langgraph.types import Command
move = Command(update={"active":"returns"}, goto="returns")
print(move.update, move.goto)
'''
handoff = studio("handoff-with-context","Send a ticket to a specialist","Give the selected specialist the ticket ID and the extra fields that specialist needs.",
    [
        "A specialist is a part of an application that handles a narrow task, such as delivery tracking. A handoff transfers responsibility for a request to that specialist. The payload is the data passed along with the transfer.",
        "A LangGraph Command can describe both the state update and the next destination. goto identifies the destination and update describes the new state. Build the payload from fields that the destination needs. A delivery lookup needs a tracking reference and has little use for private staff notes."
    ],
    HANDOFF_EXAMPLE,"Implement solve(ticket, destination). Return {owner, payload}. Always include ticket['id'] in payload. For 'delivery' also include 'tracking' when present. For 'returns' also include 'item' when present. Omit all other fields. Destinations are delivery or returns.",HANDOFF,
    "ticket, destination","""
payload = {"id": ticket["id"]}
# TODO: Copy the destination's optional field only when the ticket contains it.
return {"owner": destination, "payload": payload}
""",
    ["What does the destination actually consume?","Construct the payload from permitted keys.","A missing optional field should be omitted."],
    '''from langgraph.types import Command
field = "tracking" if destination == "delivery" else "item"
payload = {k:ticket[k] for k in ("id",field) if k in ticket}
move = Command(update={"payload":payload}, goto=destination)
return {"owner":move.goto, "payload":move.update["payload"]}''',
    [case("Narrow delivery context",[{"id":"T1","item":"lid","private":"staff","tracking":"R9"},"delivery"],{"owner":"delivery","payload":{"id":"T1","tracking":"R9"}},"Select the destination's permitted fields."),case("Incomplete return",[{"id":"T2","tracking":"z"},"returns"],{"owner":"returns","payload":{"id":"T2"}},"Omit absent optional fields.")],
    "keys = {'delivery':{'id','tracking'},'returns':{'id','item'}}[destination]\nreturn {'owner':destination,'payload':{k:v for k,v in ticket.items() if k in keys}}",
    "return {'owner': destination,'payload':ticket}",
    example_explanation="The Command sets active to 'returns' and goto to 'returns'. Reading its two fields prints {'active': 'returns'} and returns. The command describes both the state change and destination. In the exercise the payload also contains selected fields from a ticket.",
    task_steps=[
        "Build a fresh payload with the ticket ID. Identify the one extra field needed by the destination.",
        "For delivery, copy tracking when present. For returns, copy item when present. Leave unrelated fields in the original ticket.",
        "Return owner and payload together. Check a returns ticket that contains tracking but has no item."
    ],
)

owner = studio("continue-a-specialist","Keep a follow-up with the same specialist","List who handles each conversation turn, including turns with no new transfer.",
    [
        "A conversation turn is one incoming request being handled. The active owner is the specialist responsible for that turn. A follow-up such as 'the blue one' often makes sense only to the specialist who asked the previous question.",
        "Keep the active owner as state between turns. An explicit handoff updates that state before the new turn is served. A missing or empty handoff leaves the current specialist in charge."
    ],"""
active = "desk"
for turn in [{"handoff": "returns"}, {}]:
    if turn.get("handoff"):
        active = turn["handoff"]
    print(active)
""",
    "Implement solve(initial, turns). Each turn contains a nullable 'handoff'. If it names a specialist, transfer before serving this turn. Return the owner who served each turn in order.",HANDOFF,
    "initial, turns","""
active = initial
served = []
for turn in turns:
    # TODO: Update active if this turn names another specialist.
    served.append(active)
return served
""",
    ["Trace two consecutive turns after a transfer.","Carry active ownership beyond one turn.","Only assign a new active owner when the handoff has a value."],
    "active = initial\nserved = []\nfor turn in turns:\n    active = turn.get('handoff') or active\n    served.append(active)\nreturn served",
    [case("Follow-up after transfer",["desk",[{"handoff":"returns"},{},{"handoff":"desk"},{}]],["returns","returns","desk","desk"],"Persist the latest owner through plain follow-ups."),case("No new turns",["returns",[]],[],"Report only the turns that occurred.")],
    "out = []\nfor turn in turns:\n    out.append(turn.get('handoff') or (out[-1] if out else initial))\nreturn out",
    "return [t.get('handoff') or initial for t in turns]",
    example_explanation="The example starts at 'desk', transfers explicitly to 'returns', then handles a turn with no handoff. It prints returns twice. The second turn keeps the name stored by the first transfer, so a follow-up remains with the same specialist.",
    task_steps=[
        "Initialize the active owner from initial and prepare an empty list of served turns.",
        "Walk through turns in order. When a handoff names a specialist, change the active owner before recording who served this turn.",
        "Append one owner for each turn, including ordinary follow-ups. An empty turns list should produce an empty result."
    ],
)

choose = studio("compare-routing-workshop","Compare three ways to route requests","Choose the simplest design that sends every sample request to the right team within its call limit.",
    [
        "A fixed workflow follows rules written in code. A single routing agent asks one model to choose the team. A handoff design lets one specialist transfer to another. Each design has already handled the same sample requests. You will compare their recorded behavior.",
        "A reference label is the known correct team for a request. A prediction is what a design selected. The call cap limits how often it may consult a model for any one request. A design qualifies only if the records cover the whole dataset and each row meets both requirements."
    ],
    '''labels = ["returns","delivery"]
predictions = ["returns","returns"]
print([i for i, (p, y) in enumerate(zip(predictions, labels)) if p != y])''',
    "Implement solve(labels, runs, cap). runs maps each available design to [[prediction, calls], ...] in dataset order. Require a result for every label, exact agreement and calls <= cap for every case. Return the first eligible design in fixed, single, handoff order or None. In your notebook, name one case or budget change that would reverse the choice.",PATTERNS,
    "labels, runs, cap","""
for name in ("fixed", "single", "handoff"):
    rows = runs.get(name)
    # TODO: Check dataset coverage, per-case accuracy and per-case call count here.
    # TODO: Return this name when every requirement holds.
return None
""",["Reject incomplete coverage before comparing paired rows.","Pass both correctness and call budget per case.","Test candidates in the team's documented preference order."],
    "for name in ('fixed','single','handoff'):\n    rows = runs.get(name)\n    if rows is not None and len(rows) == len(labels):\n        if all(p == y and n <= cap for (p,n), y in zip(rows,labels)):\n            return name\nreturn None",
    [case("A follow-up needs a specialist",[["R","D"],{"fixed":[["R",0],["R",0]],"single":[["R",1]],"handoff":[["R",2],["D",1]]},2],"handoff","An incomplete design has not demonstrated coverage."),case("Simplest qualifies",[["D"],{"single":[["D",1]],"fixed":[["D",0]]},2],"fixed","Apply the complexity preference after checking acceptance."),case("Cap disqualifies",[["D"],{"handoff":[["D",3]]},2],None,"Apply the cap separately to each observed request.")],
    "rank={'fixed':0,'single':1,'handoff':2}\neligible=[name for name,rows in runs.items() if len(rows)==len(labels) and [r[0] for r in rows]==labels and all(r[1]<=cap for r in rows)]\nreturn min(eligible,key=rank.get,default=None)",
    "return next(iter(runs),None)","assignment",
    example_explanation="The two expected labels are returns and delivery, but the recorded predictions are returns and returns. Comparing each pair gives a mismatch only at zero-based index 1, so the print is [1]. In the assignment you also inspect the number of calls used for each prediction.",
    task_steps=[
        "Inspect candidates in the team's order of increasing complexity: fixed, single, handoff.",
        "Check that the candidate has one row per reference label. Compare each prediction with its label and each call count with cap.",
        "Return the first qualifying candidate, or None if every design fails. Use your notebook to name the case or the budget change that would alter your choice."
    ],
)
CH15 = chapter("multi-agent-coordination","Multi-agent coordination","Advanced",choose["objective"],[handoff,owner,choose],[
    q("select-context","Which handoff payload fits a delivery specialist?",["The complete account export","The ticket ID and tracking reference","The system's full history"],1,"The specialist needs the delivery identifiers. Full exports and history add unrelated private data.",handoff["id"]),
    q("persist-owner","A specialist asks a clarification. A follow-up says 'the blue one'. Who owns it?",["The active specialist","Always the initial router","All available agents"],0,"Active ownership preserves the meaning of the prior clarification. Broadcasting or resetting discards that context.",owner["id"]),
    q("compare-designs","An elaborate handoff and a fixed graph both pass the same cases under budget. What does the stated preference choose?",["The most calls","The longest trace","The fixed graph"],2,"Both qualify. Complexity is the tie-breaker; call count and trace length alone do not establish better routing.",choose["id"])],
    [q("block3-forward","A hook creates a filtered copy but passes the original to handler. What reaches the model?",["Filtered tools","Original tools","No request"],1,"Dispatch follows the handler's argument. Creating a copy in a local variable cannot change that argument.",hook["id"]),
     q("block3-log","An additive audit field starts at [X]. What should the node emit to add Y exactly once?",["[X,Y]","[Y]","[]"],1,"An additive reducer already retains X. Re-emitting it duplicates it and an empty delta adds nothing.",reducer["id"]),
     q("block3-restart","A paused workflow must resume tomorrow on a new process. What pair is needed?",["The last output and model name","A durable checkpoint store and original thread ID","A prompt and longer timeout"],1,"The checkpoint reconstructs execution and the ID selects its history. Output and configuration alone cannot recover the suspended step.",recover["id"]),
     q("block3-replay","A review endpoint receives a commit twice after a lost acknowledgment. Which operation is replay-safe?",["Append unconditionally","Suppress updates sharing a value","Insert by unique operation ID in a transaction"],2,"A durable unique key identifies one operation. Repeated values can belong to different operations.",ledger["id"]),
     q("block3-handoff","New requirements include multi-turn specialist ownership. Which evidence supports changing the architecture?",["A longer tool list","A held-out follow-up fails with the fixed design and passes with the handoff","A different model name"],1,"The labeled follow-up directly measures the new behavior. Names and registry sizes do not establish a functional improvement.",choose["id"])],
    introduction="One desk may direct a request to several specialists. Decide who should handle a turn, which details that specialist needs, and whether using several agents earns its extra complexity on the actual requests.",
)

TEST_EXAMPLE = '''
from blocks.advanced_lab import ScriptModel, find_record
from langchain.agents import create_agent
from langchain.messages import AIMessage

call = {"name":"find_record","args":{"record":"R4"},"id":"C1"}
model = ScriptModel(messages=iter([AIMessage(content="",tool_calls=[call]), "done"]))
agent = create_agent(model, tools=[find_record])
messages = agent.invoke({"messages":[("user","Find R4")]})["messages"]
print([(m.type, m.content) for m in messages])
'''
calls = studio("assert-tool-arguments","Read the tool request behind a reply","List the tools the model asked to use and the record it requested each time.",
    [
        "A scripted model returns messages chosen in advance, making a test repeatable without a provider account. The trajectory is the ordered sequence of messages the agent produced while handling one request. It can show intermediate tool requests even when the final reply looks correct.",
        "A model requests a tool through an AIMessage containing tool_calls. Each call names a tool, gives it arguments, and has a call ID. In this lab the argument called record identifies the record being looked up. trajectory(rows) turns the lab's compact lists into real LangChain messages."
    ],
    TEST_EXAMPLE,"Implement solve(rows). Return [[tool_name, record_arg], ...] in call order using blocks.advanced_lab.trajectory(rows). Ignore tool results and final text.",UNIT+"#test-a-tool-calling-loop",
    "rows","""
from blocks.advanced_lab import trajectory

requests = []
for message in trajectory(rows):
    # TODO: For each tool call on this message, collect its name and record argument.
    pass
return requests
""",
    ["Which message starts a tool invocation?","Read .tool_calls on AI messages.","Visit each call's name and args['record']."],
    "from blocks.advanced_lab import trajectory\nreturn [[c['name'], c['args']['record']] for m in trajectory(rows) for c in getattr(m,'tool_calls',[])]",
    [case("Two distinct requests",[[["call","a","find_record","N"],["result","a","none","success"],["call","b","annotate_record","M"],["final","ok"]]],[["find_record","N"],["annotate_record","M"]],"Read arguments from call messages in order."),case("Direct response",[[["final","ok"]]],[],"A plain answer carries no tool invocation.")],
    "return [[r[2],r[3]] for r in rows if r[0]=='call']","return [r[1] for r in rows if r[0]=='final']",
    example_explanation="The example scripts a find_record call for R4 followed by a final message 'done'. The printed sequence contains ('human', 'Find R4'), ('ai', ''), ('tool', 'found:R4') and ('ai', 'done'). The empty AI text still contains a structured call, which is where the record argument lives.",
    task_steps=[
        "Convert the supplied rows with trajectory(rows). A call row holds its ID, tool name and record; a result row holds an ID, text and status.",
        "Inspect AI messages for tool_calls. For each call append [name, record argument] to your output in request order.",
        "Return the list. Try a trajectory containing only a final message and confirm it yields no tool calls."
    ],
)

status = studio("pair-tool-outcomes","Match tool results to their requests","Identify which tool requests succeeded, failed or are still waiting for a result.",
    [
        "A tool result is a ToolMessage reporting what happened when the requested action ran. Its tool_call_id identifies the original request, and its status records success or error. A request without a matching result is still pending.",
        "A single step may request more than one tool. The second action could finish first. Joining the messages means matching a result and request using their shared ID, so the completion order cannot swap their statuses."
    ],
    """
from blocks.advanced_lab import trajectory

rows = [
    ["call", "A", "find_record", "north"],
    ["call", "B", "find_record", "south"],
    ["result", "B", "missing", "error"],
    ["result", "A", "found", "success"],
]
messages = trajectory(rows)
outcomes = {m.tool_call_id: m.status for m in messages if m.type == "tool"}
for identifier in ["A", "B", "C"]:
    print(identifier, outcomes.get(identifier, "pending"))
""","Implement solve(rows). Using the trajectory fixture format from the previous lesson, return {call_id: 'success', 'error' or 'pending'} for requested calls only. Result IDs are unique. A result may appear after another call's result.",UNIT+"#test-a-tool-calling-loop",
    "rows","""
from blocks.advanced_lab import trajectory

messages = trajectory(rows)
outcomes = {}
# TODO: Add each requested call ID with an initial pending status.
# TODO: Join each tool result to its request by ID and replace that status.
return outcomes
""",
    ["Which identifier survives parallel execution?","Build an outcome map from ToolMessage.tool_call_id.","Leave unmatched requests pending."],
    "from blocks.advanced_lab import trajectory\nms=trajectory(rows)\nresults={m.tool_call_id:m.status for m in ms if m.type=='tool'}\nreturn {c['id']:results.get(c['id'],'pending') for m in ms for c in getattr(m,'tool_calls',[])}",
    [case("Out-of-order results",[[["call","A","find_record","1"],["call","B","find_record","2"],["result","B","bad","error"],["result","A","ok","success"]]],{"A":"success","B":"error"},"Join responses by tool_call_id."),case("Pending request",[[["call","A","find_record","1"]]],{"A":"pending"},"An absent result is still pending.")],
    "out={r[1]:'pending' for r in rows if r[0]=='call'}\nfor r in rows:\n    if r[0]=='result' and r[1] in out:\n        out[r[1]]=r[3]\nreturn out",
    "return {r[1]:'success' for r in rows if r[0]=='call'}",
    example_explanation="The sample requests A and B, then receives B's error before A's success. It builds a lookup from result IDs to statuses, so printing in request order produces A success and B error. A lookup for C prints C pending because no result names C.",
    task_steps=[
        "Read all requested call IDs and give each an initial 'pending' status.",
        "Visit the tool results. Match tool_call_id to an existing request ID and update that request's status.",
        "Return one entry per requested call. Test a late first result, an error and a request whose result has yet to arrive."
    ],
)

audit = studio("trajectory-test-workshop","Test a lookup from request to answer","Catch a wrong lookup, a missing result or a blank final reply and name the first failure.",
    [
        "A regression is behavior that previously worked and fails after a change. A regression test describes the evidence a working agent must produce, so you can run the same checks after each change.",
        "For this lookup there are three links in the chain: a request for the right record, a successful matching result, and a final answer. Check them in that order. Reporting the earliest broken link gives the person debugging the agent a specific place to start."
    ],TEST_EXAMPLE,
    "Implement solve(record, rows). Return 'request' unless exactly one call is find_record(record). Then return 'result' if its ID lacks a successful tool result. Then return 'answer' unless the last row is a nonblank final answer. Return 'pass' if all hold. Compare your test with an assertion on final text alone.",UNIT+"#test-a-tool-calling-loop",
    "record, rows","""
from blocks.advanced_lab import trajectory

messages = trajectory(rows)
# TODO: Verify the exact lookup and record argument before inspecting later steps.
# TODO: Match a successful result to that call's ID.
# TODO: Check the last answer and return the first failing stage, or pass.
return None
""",["Describe the causal order from outgoing call to final answer.","Use an exact list of calls to catch an extra invocation.","Join by ID and check the last message only after the successful result."],
    """from blocks.advanced_lab import trajectory
messages = trajectory(rows)
calls = [c for m in messages for c in getattr(m,'tool_calls',[])]
if len(calls)!=1 or calls[0]['name']!='find_record' or calls[0]['args']['record']!=record:
    return 'request'
if not any(m.type=='tool' and m.tool_call_id==calls[0]['id'] and m.status=='success' for m in messages):
    return 'result'
return 'pass' if rows[-1][0]=='final' and rows[-1][1].strip() else 'answer'""",
    [case("Correct trajectory",["Q",[["call","u","find_record","Q"],["result","u","found","success"],["final","done"]]],"pass","Accept a complete causal chain."),case("Plausible answer, wrong ID",["Z",[["call","u","find_record","Q"],["final","done"]]],"request","Compare the actual call's record argument before reading the answer."),case("Result for a different call",["Q",[["call","u","find_record","Q"],["result","v","ok","success"],["final","done"]]],"result","Match the successful result to the outgoing call ID."),case("Blank final answer",["Q",[["call","u","find_record","Q"],["result","u","ok","success"],["final","  "]]],"answer","Require a nonblank final answer after the lookup.")],
    """calls=[r for r in rows if r[0]=='call']
if len(calls)!=1 or calls[0][2:]!=['find_record',record]: return 'request'
if not any(r[0]=='result' and r[1]==calls[0][1] and r[3]=='success' for r in rows): return 'result'
if rows[-1][0]!='final' or not rows[-1][1].strip(): return 'answer'
return 'pass'""","return 'pass' if rows and rows[-1][0]=='final' else 'answer'","assignment",
    example_explanation="The scripted model asks find_record for R4 and later returns 'done'. Between those messages, the real tool emits 'found:R4'. The four-message sequence meets this exercise's contract for R4. Changing the tool argument to R8 could leave the scripted final word 'done' unchanged, while a request-level check would immediately report 'request'.",
    task_steps=[
        "Collect the tool calls from the supplied trajectory. Return 'request' unless there is exactly one find_record call with the supplied record argument.",
        "Find a successful result whose tool_call_id matches that request. If none exists, return 'result'.",
        "Inspect the final row for a nonblank final answer. Report 'answer' on failure or 'pass' when all three checks succeed. Change a single ID while keeping the final text to verify your test."
    ],
)
CH16 = chapter("testing-agent-behavior","Testing agent behavior","Expert",audit["objective"],[calls,status,audit],[
    q("tool-args","The final answer is scripted. What establishes that the right record was requested?",["Its spelling","The AIMessage tool name and args","The model class"],1,"Arguments capture outgoing behavior. Neither wording nor the class identifies the record.",calls["id"]),
    q("result-join","Two lookups finished in reverse order. How should their results be matched?",["By result length","By result position","By tool_call_id"],2,"The ID links a result to an invocation. Timing and content length can vary independently.",status["id"]),
    q("fault-order","Wrong lookup arguments are followed by no result. Which failure does our regression contract report?",["request","answer","pass"],0,"The first divergence is the tool request; downstream outputs cannot establish its correctness.",audit["id"])],
    introduction="A plausible reply can hide a broken tool call. Use a repeatable, scripted model to inspect what an agent requested, match each result with its request and write a test for the entire sequence.",
)

TRACE_EXAMPLE = '''
from langchain_core.runnables import RunnableLambda
from langchain_core.tracers.context import collect_runs

clean = RunnableLambda(str.strip).with_config(run_name="clean")
label = RunnableLambda(str.upper).with_config(run_name="label")
with collect_runs() as collected:
    print((clean | label).invoke(" north "))
root = collected.traced_runs[0]
print([child.name for child in root.child_runs])
'''
span = studio("trace-one-request","Follow one request through a trace","Find the work performed for one request when several requests share a log.",
    [
        "A run is one execution of a component, such as a search function. A trace groups the runs involved in answering a request. A span is the record for an individual run. Its parent ID identifies the run that called it. The outermost run is the root.",
        "When two users' requests overlap, their spans may appear interleaved in an export. A child, grandchild and later descendants all belong to their ancestor's request. The worked example uses collect_runs to record this structure locally."
    ],
    TRACE_EXAMPLE,"Implement solve(root, rows). Rows contain [run_id, parent_id_or_None, name] in start order, with parents preceding children. Return all span names in the selected subtree, including root, in start order. An unknown root yields [].",TRACE,
    "root, rows","""
included = set()
names = []
for run_id, parent_id, name in rows:
    # TODO: Test ancestry through previously included parents before storing this span.
    pass
return names
""",
    ["Look for a grandchild alongside an unrelated request.","Maintain a set of IDs already belonging to this subtree.","Include a row when it is the root or its parent has been included."],
    "inside=set()\nnames=[]\nfor id,parent,name in rows:\n    if id==root or parent in inside:\n        inside.add(id)\n        names.append(name)\nreturn names",
    [case("Interleaved descendants",["a",[["a",None,"ask"],["b",None,"other"],["c","a","search"],["d","b","noise"],["e","c","rank"]]],["ask","search","rank"],"Follow parent links transitively and skip the other request."),case("Missing request",["x",[["a",None,"ask"]]],[],"A different root cannot satisfy the request.")],
    "parents={id:p for id,p,name in rows}\ndef belongs(id):\n    while id is not None:\n        if id==root: return True\n        id=parents.get(id)\n    return False\nreturn [name for id,p,name in rows if belongs(id)]",
    "return [name for id,p,name in rows if id==root or p==root]",
    example_explanation="The runnable clean strips the spaces from ' north '. The runnable label uppercases the result, so the first line is NORTH. The pipe operator joins these callables into a sequence. The local collector records the sequence as a root with children named 'clean' and 'label', which the second print shows in execution order.",
    task_steps=[
        "Start with an empty set of span IDs belonging to the selected root and an empty list of names.",
        "Read each [run ID, parent ID, name] in start order. Include a row when it is the root itself or its parent has already been included.",
        "When you include a row, remember its ID so its own children can qualify. Return the names and try an unrelated root interleaved with a grandchild."
    ],
)

diverge = studio("locate-first-divergence","Find the first step that went wrong","Identify the earliest missing or incorrect value in the record of a failed answer.",
    [
        "A known-good trace is a record of the values a working system produced for a particular request. A divergence is the first point where a new run differs from that record. Each stage uses the previous stage's output as input.",
        "Here clean normalizes the question, search retrieves evidence IDs, and answer produces a reply. Comparing the stages in execution order helps distinguish a missing source from a later mistake using a source."
    ],
    """
good = {"clean": "east", "search": ["P2"], "answer": "Gate 2"}
actual = {"clean": "east", "search": [], "answer": "unknown"}
for stage in ["clean", "search", "answer"]:
    if good[stage] != actual[stage]:
        print(stage)
        break
""","Implement solve(expected, observed). Both are dictionaries with clean, search, answer. Traverse in that order. Return the first missing or different stage; return None on agreement.",TRACE,
    "expected, observed","""
for stage in ("clean", "search", "answer"):
    # TODO: Return this stage if its observation is missing or differs from the reference.
    pass
return None
""",
    ["Can an incorrect retrieval yield a plausible final sentence?","Visit stages in the specified order.","Check presence before comparing the value."],
    "for stage in ('clean','search','answer'):\n    if stage not in observed or expected[stage] != observed[stage]:\n        return stage\nreturn None",
    [case("Root cause before final output",[{"clean":"a","search":["1"],"answer":"east"},{"clean":"a","search":[],"answer":"unknown"}],"search","Compare the retrieved IDs before blaming the final answer."),case("Missing first span",[{"clean":"b","search":[],"answer":"?"},{"search":[],"answer":"?"}],"clean","A missing expected observation is itself a divergence."),case("Agreement",[{"clean":"c","search":[],"answer":"?"},{"clean":"c","search":[],"answer":"?"}],None,"Matching observations should produce no fault.")],
    "return next((s for s in ['clean','search','answer'] if s not in observed or observed[s]!=expected[s]), None)",
    "return 'answer' if expected['answer']!=observed.get('answer') else None",
    example_explanation="Both runs clean the question to 'east'. The known-good search found ['P2'], while the observed search returned []. The print is search because that mismatch occurs before the resulting wrong answer 'unknown'. Fixing answer formatting would leave the missing evidence unaddressed.",
    task_steps=[
        "Compare the clean observations first, then search, then answer.",
        "At each stage check whether the observation exists before comparing its value. Return that stage's name for the first missing or unequal value.",
        "Return None if all stages agree. Change only search and answer in a sample and check that search is reported."
    ],
)

replay = studio("replay-retrieval-workshop","Reproduce a failed document answer","Repeat a lookup locally to decide whether the search or the final citation caused an incorrect answer.",
    [
        "A replay runs the same input through a small repeatable version of the system. It gives you expected evidence that you can compare against a saved trace. In this desk lookup, a document has an ID and a label. A citation is the ID the answer points to.",
        "A RunnableLambda wraps a Python function so LangChain can invoke it as a step. The pipe operator connects steps. The replay cleans labels by stripping spaces and folding case, returns all matching IDs in source order, then cites the first match. An unrecognized label yields no citation."
    ],
    """
from langchain_core.runnables import RunnableLambda

documents = [("P4", "North"), ("P7", "South")]
clean = RunnableLambda(lambda text: text.strip().casefold())
search = RunnableLambda(lambda key: [pid for pid, label in documents if label.casefold() == key])
print((clean | search).invoke(" NORTH "))
""","Implement solve(query, docs, observed). Each document is [id,label]. Build a local Runnable pipeline: clean query and labels with strip().casefold(), collect all exact matches, then cite the first ID or None. observed contains ids and cite. Return {'fault': 'search', 'answer' or None, 'ids': expected_ids, 'cite': expected_cite}. Identify the earliest mismatching stage.",
    TRACE,"query, docs, observed","""
from langchain_core.runnables import RunnableLambda

# TODO: Build and invoke a clean-then-search sequence on query.
expected_ids = []
# TODO: Derive the citation and locate the first mismatch in the observed trace.
return {"fault": None, "ids": expected_ids, "cite": None}
""",["Reproduce the lookup on a normalized query.","Compute the citation from the reproduced evidence.","Compare ids first, then cite. Preserve duplicate labels with distinct IDs."],
    '''from langchain_core.runnables import RunnableLambda
clean = RunnableLambda(lambda value: value.strip().casefold())
search = RunnableLambda(lambda q: [id for id, label in docs if label.strip().casefold()==q])
ids = (clean | search).invoke(query)
cite = ids[0] if ids else None
fault = "search" if ids!=observed["ids"] else "answer" if cite!=observed["cite"] else None
return {"fault":fault,"ids":ids,"cite":cite}''',
    [case("Search dropped evidence",[" EAST ",[["p","East"],["q"," east"]],{"ids":[],"cite":None}],{"fault":"search","ids":["p","q"],"cite":"p"},"Normalize at both search boundaries and preserve document order."),case("Unsupported citation",["west",[["p","WEST"]],{"ids":["p"],"cite":"other"}],{"fault":"answer","ids":["p"],"cite":"p"},"When evidence is correct, inspect the answer's chosen citation."),case("Unknown",["hill",[],{"ids":[],"cite":None}],{"fault":None,"ids":[],"cite":None},"An empty evidence set requires a null citation.")],
    """ids=[]
for key,label in docs:
    if query.strip().casefold()==label.strip().casefold(): ids.append(key)
cite=next(iter(ids),None)
fault=None
if observed['cite']!=cite: fault='answer'
if observed['ids']!=ids: fault='search'
return {'ids':ids,'cite':cite,'fault':fault}""",
    "return {'fault':None,'ids':observed['ids'],'cite':observed['cite']}","assignment",
    example_explanation="The sample sends ' NORTH ' to a pipeline with two steps. The first converts it to 'north'. The second finds the label 'North' on document P4 and returns ['P4']. If a recorded trace retrieved [] for that question, search is the first stage to inspect.",
    task_steps=[
        "Build a local sequence that strips and case-folds the query, then compares it with each cleaned document label.",
        "Keep matching document IDs in input order. Use the first match as the expected citation or None when the list is empty.",
        "Compare expected IDs with observed['ids'] first. If those match, compare citations. Return the earliest fault along with the expected IDs and citation.",
        "Try a correct evidence list with the wrong citation, then a question absent from the documents."
    ],
)
CH17 = chapter("tracing-and-debugging","Tracing and debugging","Expert",replay["objective"],[span,diverge,replay],[
    q("root-trace","A span from another request occurs between two calls. What establishes trace membership?",["Start time alone","Parent lineage to the root","Shared model name"],1,"Interleaving is possible. Parent lineage identifies membership; a time or model name can repeat.",span["id"]),
    q("divergent-span","Search produced no evidence before a wrong answer. Which value should be compared first?",["The first differing search input/output","Only final punctuation","The session theme"],0,"A missing passage can explain the answer. Punctuation and display settings cannot explain the absent evidence.",diverge["id"]),
    q("correct-evidence","Search returned the exact expected IDs but the answer cites a different source. Which stage failed?",["Normalization","Index loading","Answer generation"],2,"The recorded retrieval satisfied its contract. The citation was selected afterward.",replay["id"])],
    introduction="A trace records the steps behind one answer. Start with a single request, find the first step whose data went wrong, then replay a small search locally to check your diagnosis.",
)

EVAL_EXAMPLE = '''
from uuid import uuid4
from langsmith import Client, evaluate
from langsmith.schemas import Example

row = Example(id=uuid4(), dataset_id=uuid4(), inputs={"text":"parcel"}, outputs={"label":"delivery"})
def exact(outputs, reference_outputs):
    return outputs.get("label") == reference_outputs["label"]
client = Client(auto_batch_tracing=False)
result = list(evaluate(lambda inputs: {"label":"returns"}, data=[row], client=client,
                       evaluators=[exact], upload_runs=False, disable_evaluator_tracing=True,
                       max_concurrency=0))
print(result[0]["evaluation_results"]["results"][0].score)
'''
score = studio("score-labeled-examples","Check a prediction against a known label","Score a predicted team using the expected team name, even if its spacing or capitalization differs.",
    [
        "A dataset is a collection of named examples. Each example contains inputs that an application receives and reference outputs that describe what a correct answer should be. The target is the application being tested. An evaluator is a separate function that judges the target's output.",
        "For this routing task each prediction includes a team name called a label. Your evaluator accepts harmless differences in case and surrounding spaces. The example runs the LangSmith SDK locally with a client whose background tracing worker is disabled and with run uploads disabled."
    ],
    EVAL_EXAMPLE,"Implement solve(outputs, reference_outputs). A nonempty reference label is provided. Return True when the prediction has a string label equal to the reference after stripping whitespace and case folding. A missing or non-string prediction returns False.",EVAL+"#define-an-evaluator",
    "outputs, reference_outputs","""
predicted = outputs.get("label")
# TODO: Reject missing or non-string predictions, then compare normalized labels.
return False
""",
    ["The explanation field is outside this evaluator's contract.","Validate prediction type before normalizing.","Compare only the two normalized labels."],
    "pred = outputs.get('label')\nreturn isinstance(pred,str) and pred.strip().casefold()==reference_outputs['label'].strip().casefold()",
    [case("Formatting variation",[{"label":"  RETURNS","why":"a receipt"},{"label":"returns"}],True,"Normalize labels and disregard extra prose."),case("Missing label",[{"why":"delivery"},{"label":"delivery"}],False,"A missing output should be a failed example."),case("Invalid type",[{"label":123},{"label":"123"}],False,"A non-string label violates the output contract.")],
    "label=outputs.get('label')\nif isinstance(label,str):\n    return label.casefold().strip()==reference_outputs['label'].casefold().strip()\nreturn False",
    "return outputs == reference_outputs",
    example_explanation="The local example's input is 'parcel' and its reference label is 'delivery'. The target deliberately predicts 'returns'. The evaluator compares these label values, so the final printed score is False. The SDK may also print a generated experiment name. Your exercise extends that simple comparison to handle formatting differences and malformed predictions.",
    task_steps=[
        "Read the predicted label with a safe dictionary lookup. Return False if it is missing or is not a string.",
        "Strip whitespace from both labels and apply casefold. Compare the normalized strings.",
        "Return the boolean comparison. Check a correctly labeled output containing an extra explanation and an output with no label."
    ],
)

paired = studio("pair-experiment-results","Compare the same cases across two runs","Name the cases that improved, regressed or lack a result when you compare two versions.",
    [
        "An experiment is one recorded evaluation run. Pairing two experiments means comparing their outcomes for the same example ID. A regression is a formerly passing example that now fails. An improvement is a formerly failing example that now passes.",
        "Workers can finish in different orders. The dataset ID for each example stays stable, so use it to pair the results. A missing observation needs its own category because it tells you that a comparison could not be made."
    ],
    '''before = {"A":True,"B":False}
after = {"B":True,"A":False}
print([(k,before[k],after[k]) for k in ["A","B"]])''',
    "Implement solve(ids, before, after). Return {'improved': [...], 'regressed': [...], 'missing': [...]}. A case missing from either run belongs only in missing. Keep dataset order. Omit unchanged rows.",DOC+"langsmith/evaluation-concepts#offline-evaluations",
    "ids, before, after","""
report = {"improved": [], "regressed": [], "missing": []}
for example_id in ids:
    # TODO: Match both runs by this ID and put changed or missing outcomes in the right list.
    pass
return report
""",
    ["Pair observations on the same example ID.","Check membership in both maps before comparing values.","Classify false→true and true→false separately."],
    "report={'improved':[],'regressed':[],'missing':[]}\nfor key in ids:\n    if key not in before or key not in after: report['missing'].append(key)\n    elif before[key]!=after[key]: report['improved' if after[key] else 'regressed'].append(key)\nreturn report",
    [case("Paired and missing",[["B","A","C","D"],{"A":True,"B":False,"C":True},{"B":True,"A":False,"C":True}],{"improved":["B"],"regressed":["A"],"missing":["D"]},"Align on IDs and put missing observations in their own list."),case("Unchanged failure",[["x"],{"x":False},{"x":False}],{"improved":[],"regressed":[],"missing":[]},"A persistent failure is neither a regression nor an improvement.")],
    "both=[i for i in ids if i in before and i in after]\nreturn {'improved':[i for i in both if after[i] and not before[i]],'regressed':[i for i in both if before[i] and not after[i]],'missing':[i for i in ids if i not in both]}",
    "return {'improved':[i for i in ids if after.get(i)],'regressed':[],'missing':[]}",
    example_explanation="The before mapping stores A then B and the after mapping stores B then A. Asking both maps about A and then B prints [('A', True, False), ('B', False, True)]. A regressed and B improved, even though both experiments have one passing case.",
    task_steps=[
        "Prepare improved, regressed and missing lists. Traverse ids in dataset order.",
        "If either run lacks the current ID, append it only to missing. Otherwise compare the two booleans.",
        "Record false-to-true changes as improvements and true-to-false changes as regressions. Leave unchanged cases out of the report."
    ],
)

evaluate = studio("evaluate-releases-workshop","Evaluate two releases on the same requests","Score both releases locally and identify cases that lost a passing result.",
    [
        "A release is one version of an application. A held-out dataset contains examples set aside for testing the release. Scoring the same held-out cases twice lets you ask whether the new release broke specific requests, even if its total score stayed the same.",
        "In LangSmith, an Example stores the target's inputs and the evaluator's reference answer separately. Here both targets replay recorded predictions by example ID. A score of True contributes one pass. A missing prediction counts as a failure. Running with uploads disabled keeps these examples on the learner's machine."
    ],
    EVAL_EXAMPLE,"Implement solve(rows, baseline, candidate). Rows are [unique case_id, reference_label]; run maps contain predicted labels or omit IDs. Score exact, case-sensitive equality and count missing predictions as failures. Return integer baseline and candidate pass counts plus regressed IDs in dataset order. Use the offline LangSmith evaluator for both releases (an empty dataset yields all zeros).",EVAL+"#run-the-evaluation",
    "rows, baseline, candidate","""
from langsmith import Client, evaluate
from langsmith.schemas import Example
from uuid import uuid4

client = Client(auto_batch_tracing=False)
# TODO: Build the local dataset and evaluate both prediction maps without uploading any runs.
# TODO: Pair the two sets of scores by case ID and report the regressions in dataset order.
return {"baseline": 0, "candidate": 0, "regressed": []}
""",["Keep reference outputs out of the target function.","Configure data as local Example objects and disable uploads.","Join scores by case ID before reporting true→false transitions."],
    '''from uuid import uuid4
from langsmith import Client, evaluate
from langsmith.schemas import Example
dataset = uuid4()
client = Client(auto_batch_tracing=False)
samples = [Example(id=uuid4(), dataset_id=dataset, inputs={"id":key}, outputs={"label":label}) for key,label in rows]
def scores(release):
    def target(inputs):
        return {"label":release.get(inputs["id"])}
    def exact(outputs, reference_outputs):
        return outputs["label"] == reference_outputs["label"]
    if not samples: return {}
    results = evaluate(target, data=samples, evaluators=[exact], client=client,
                       upload_runs=False, disable_evaluator_tracing=True, max_concurrency=0)
    return {r["example"].inputs["id"]:bool(r["evaluation_results"]["results"][0].score) for r in results}
before, after = scores(baseline), scores(candidate)
return {"baseline":sum(before.values()),"candidate":sum(after.values()),
        "regressed":[key for key,label in rows if before[key] and not after[key]]}''',
    [case("Same score, displaced failure",[[["X","a"],["Y","b"]],{"X":"a","Y":"c"},{"Y":"b","X":"b"}],{"baseline":1,"candidate":1,"regressed":["X"]},"Use paired observations even when aggregate scores tie."),case("Omitted prediction",[[["X","b"]],{"X":"b"},{}],{"baseline":1,"candidate":0,"regressed":["X"]},"Count a missing prediction as an observed failure."),case("No data",[[],{},{}],{"baseline":0,"candidate":0,"regressed":[]},"Handle an empty evaluation without starting an experiment.")],
    "before=[i for i,label in rows if baseline.get(i)==label]\nafter=[i for i,label in rows if candidate.get(i)==label]\nreturn {'baseline':len(before),'candidate':len(after),'regressed':[i for i in before if i not in after]}",
    "return {'baseline':len(baseline),'candidate':len(candidate),'regressed':[]}","assignment",
    example_explanation="The worked example creates a local dataset with one row and reference label 'delivery'. Its target returns 'returns', so the exact-label evaluator prints False. Replacing that target with one that returns 'delivery' would score True on exactly the same row. Your assignment repeats that comparison across a whole dataset and reports which IDs lost a pass.",
    task_steps=[
        "Make a local Example per [case ID, label] row. Put the ID in inputs and the expected label in outputs. Handle an empty dataset directly.",
        "Build one target per release using its prediction map. Supply an exact, case-sensitive label evaluator and run locally with Client(auto_batch_tracing=False), upload_runs=False and disable_evaluator_tracing=True.",
        "Collect each release's boolean scores by case ID. Count the passes and list previously passing IDs that now fail, in the original row order.",
        "Test two releases with the same number of passes but different failed IDs."
    ],
)
CH18 = chapter("evaluation-with-langsmith","Evaluation with LangSmith","Expert",evaluate["objective"],[score,paired,evaluate],[
    q("target-label","What should a prediction target receive?",["Reference answer","The evaluator's verdict","Example inputs"],2,"Evaluators receive reference outputs. Exposing the label or verdict to the target would contaminate its prediction.",score["id"]),
    q("paired-join","Two concurrent experiments return rows in opposite orders. Which join is valid?",["First row to first row","By example ID","By predicted label"],1,"The example ID is stable across runs. Predictions may change and completion order is incidental.",paired["id"]),
    q("flat-score","Both release scores are 18/20. Which comparison can reveal a regression?",["Per-example pass transitions","Experiment name length","Number of examples only"],0,"A gain can cancel a regression in the total. Counts and names cannot identify the affected example.",evaluate["id"])],
    introduction="Evaluation is a repeatable comparison between a program's predictions and known answers. Make a small labeled dataset, score one prediction, then look for individual cases that got worse after a release.",
)

USAGE_EXAMPLE = '''
from langchain_core.messages import AIMessage
m = AIMessage(content="Available", usage_metadata={"input_tokens":80,"output_tokens":6,"total_tokens":86})
print(m.usage_metadata["input_tokens"], m.usage_metadata["output_tokens"])
'''
meter = studio("price-a-model-run","Calculate the cost of a model call","Use measured input and output token counts and their separate prices to calculate a run's cost.",
    [
        "A token is a unit a model uses to read or generate text. A run can have input tokens for the request and output tokens for the reply. AIMessage.usage_metadata is the part of a reply that can report those counts.",
        "A rate card gives a price for each unit. Here prices are fictional whole credits per token, with separate rates for input and output. Missing usage means the price is unknown. Measured zero input and output tokens means the known price is zero."
    ],
    USAGE_EXAMPLE,"Implement solve(usage, rates). usage is either None or a dictionary with input_tokens and output_tokens. rates is [input credits per token, output credits per token]. Return the integer cost, or None when usage is missing.",USAGE,
    "usage, rates","""
if usage is None:
    return None
input_rate, output_rate = rates
# TODO: Calculate the separate input and output charges before adding them.
return 0
""",
    ["How is a missing measurement different from measured zero usage?","Apply the two prices to their own token classes.","Ignore total_tokens when charging separate rates."],
    "if usage is None: return None\nreturn usage['input_tokens']*rates[0]+usage['output_tokens']*rates[1]",
    [case("Asymmetric rates",[{"input_tokens":12,"output_tokens":3,"total_tokens":15},[1,4]],24,"Multiply input and output counts by their respective prices."),case("No measurement",[None,[1,5]],None,"Keep an absent measurement unknown."),case("Measured zero",[{"input_tokens":0,"output_tokens":0},[2,3]],0,"A measured empty run has zero cost.")],
    "if usage is None: return None\nreturn sum(usage[field]*price for field,price in zip(('input_tokens','output_tokens'),rates))",
    "return 0 if usage is None else (usage['input_tokens']+usage['output_tokens'])*rates[0]",
    example_explanation="The example creates an AIMessage whose usage record lists 80 input tokens and 6 output tokens. It prints 80 6. At practice rates of 1 input credit and 4 output credits, that same message would cost 104 credits: the answer's six tokens contribute 24 credits to the 80 input credits.",
    task_steps=[
        "If usage is None, return None so an unmeasured call stays distinguishable from a free call.",
        "Read input_tokens and output_tokens. Multiply each count by its own supplied rate.",
        "Add the two charges and return them. Try different input and output rates so charging all tokens at one rate is visible."
    ],
)

tail = studio("measure-tail-latency","Measure the slow end of a workload","Find the observed request time at the team's chosen 95th-percentile position.",
    [
        "Latency is elapsed time from starting a request to receiving its result. Sorting request times reveals slow cases that an average can hide. The 95th percentile, written p95, is a measure near the slow end of a workload.",
        "This team uses the nearest-rank rule. For n observed times, sort from fastest to slowest and take the observation at position ceil(0.95 * n), counting the first observation as position one. ceil rounds a number up to the next integer when needed."
    ],
    '''from math import ceil
ms = sorted([40,12,15,19])
print(ms[ceil(0.95 * len(ms)) - 1])''',
    "Implement solve(milliseconds). Return nearest-rank p95 of the supplied nonnegative integer latencies. Return None for an empty sample.",TRACE,
    "milliseconds","""
from math import ceil

if not milliseconds:
    return None
ordered = sorted(milliseconds)
# TODO: Compute the nearest-rank p95 and translate its rank to a Python list index.
return None
""",
    ["A percentile is an order statistic.","Convert the one-based rank into a zero-based index.","For exactly 20 observations use the nineteenth smallest."],
    "from math import ceil\nif not milliseconds: return None\nreturn sorted(milliseconds)[ceil(0.95*len(milliseconds))-1]",
    [case("Small sample",[[90,1,2,3]],90,"Tail latency is the upper order statistic."),case("Twenty samples",[list(range(20,0,-1))],19,"Convert nearest rank to a zero-based position."),case("Empty",[[]],None,"No sample means no percentile.")],
    "n=len(milliseconds)\nreturn sorted(milliseconds)[(95*n-1)//100] if n else None",
    "return max(milliseconds,default=None)",
    example_explanation="Sorting the sample [40, 12, 15, 19] gives [12, 15, 19, 40]. With four observations, ceil(0.95 * 4) is 4. Python index 3 accesses the fourth observation, so the example prints 40. For 20 observations the chosen rank is 19, which can differ from the maximum.",
    task_steps=[
        "Return None for an empty list because it contains no observed latency.",
        "Sort the supplied measurements. Compute the one-based nearest rank, then convert it to a zero-based list index.",
        "Return the observed value at that index. Test with latencies 1 through 20 and check that the result is 19."
    ],
)

select_release = studio("release-budget-workshop","Choose a model within the team's limits","Choose the lowest-cost release that has enough correct answers and meets the time limit.",
    [
        "A workload is the collection of requests used to compare models. Quality here is the number of correct answers on that workload. Latency is measured in milliseconds and cost in integer credits. A release must have a complete run of the required size before those measurements can be compared.",
        "A threshold is a requirement such as at least three correct answers or a p95 no greater than 25 ms. Apply the quality, latency and measurement requirements to each release. Among the qualifying releases, the team prefers the lowest total cost."
    ],
    '''from math import ceil

# Two models served the same three held-out tickets.
for name, outcomes in {"pocket": [(True,15,1),(True,14,1),(False,13,1)],
                       "desk": [(True,20,2),(True,18,2),(True,19,3)]}.items():
    hits = sum(passed for passed, ms, cost in outcomes)
    rank = ceil(.95 * len(outcomes))
    p95 = sorted(ms for passed, ms, cost in outcomes)[rank - 1]
    credits = sum(cost for passed, ms, cost in outcomes)
    print(name, hits, p95, credits, "eligible" if hits == 3 and p95 <= 25 else "excluded")
# A cheaper run can miss a required quality threshold.
''',"Implement solve(runs, count, min_correct, max_p95). Each run maps a name to rows [passed, ms, cost_or_None]. Require exactly count rows, known costs, at least min_correct passes, and p95 <= max_p95. count is positive. Return the minimum-total-cost eligible name; break ties lexicographically. Return None when all fail.",DOC+"langsmith/cost-tracking#token-and-cost-breakdowns",
    "runs, count, min_correct, max_p95","""
from math import ceil

eligible = []
for name, observations in runs.items():
    # TODO: Reject incomplete runs and runs with a missing cost.
    # TODO: Test quality and p95, then keep the cost and name for a qualifying run.
    pass
# TODO: Select the lowest eligible cost, using the name to break ties.
return None
""",["Check comparable samples and missing costs before ranking.","Evaluate the p95 and quality constraints independently.","Rank eligible (total_cost, name) pairs."],
    """from math import ceil
candidates=[]
for name, rows in runs.items():
    if len(rows)!=count or any(cost is None for passed,ms,cost in rows): continue
    p95=sorted(ms for passed,ms,cost in rows)[ceil(.95*count)-1]
    if sum(passed for passed,ms,cost in rows)>=min_correct and p95<=max_p95:
        candidates.append((sum(cost for passed,ms,cost in rows),name))
return min(candidates)[1] if candidates else None""",
    [case("Trade-off",[{"fast":[[True,5,4],[True,8,3]],"cheap":[[True,4,1],[True,60,1]],"unpriced":[[True,1,None],[True,1,1]],"partial":[[True,1,1]]},2,2,12],"fast","Enforce the per-workload constraints before comparing cost."),case("Cost tie",[{"b":[[True,5,2]],"a":[[True,5,2]]},1,1,5],"a","Use lexicographic order at equal cost."),case("Quality miss",[{"z":[[False,1,0]]},1,1,10],None,"A fast free failure cannot satisfy the quality gate.")],
    """def eligible(rows):
    if len(rows)!=count or any(r[2] is None for r in rows): return False
    rank=(95*count-1)//100
    return sum(r[0] for r in rows)>=min_correct and sorted(r[1] for r in rows)[rank]<=max_p95
names=[k for k,v in runs.items() if eligible(v)]
return min(names,key=lambda k:(sum(r[2] for r in runs[k]),k),default=None)""",
    "return min(runs, key=lambda k:len(runs[k]),default=None)","assignment",
    example_explanation="Both models serve three requests. The printed row 'pocket 2 15 3 excluded' means pocket earned two correct answers, had p95 of 15 ms and cost 3 credits. The row 'desk 3 20 7 eligible' costs more but meets the requirement of three correct answers and stays within 25 ms.",
    task_steps=[
        "For each candidate, check the number of observations and whether every cost is known. Discard incomplete runs.",
        "Count correct answers and compute nearest-rank p95. Keep a candidate only if both thresholds are met, including equality.",
        "Sum each eligible candidate's costs. Choose the lowest total and break a tie by name. Return None if there is no candidate.",
        "Check a cheap run with one slow request, an incomplete run and a tie between two qualifying runs."
    ],
)
CH19 = chapter("quality-latency-and-cost","Quality, latency, and cost","Expert",select_release["objective"],[meter,tail,select_release],[
    q("usage-unknown","A provider returns no usage metadata. How does this lab record cost?",["Zero","The average of yesterday","Unknown"],2,"Absent telemetry cannot establish zero cost or a specific estimate.",meter["id"]),
    q("p95-rank","What is the nearest rank of p95 in 20 measurements?",["19th smallest","20th smallest","Mean of 19 and 20"],0,"ceil(0.95 × 20) is 19. This contract uses an observed rank without interpolation.",tail["id"]),
    q("budget-choice","The cheapest run meets quality but exceeds p95. Which action follows the brief?",["Pick it anyway","Exclude it before cost ranking","Drop its slowest request"],1,"The latency limit is a deployment constraint. Dropping data changes the workload and choosing anyway violates the limit.",select_release["id"])],
    introduction="Before choosing a model, compare how well it answers, how long people wait and what the requests cost. Measure each on the same workload and apply the team's requirements before choosing the cheapest qualifying release.",
)

MIGRATION_EXAMPLE = '''
from langchain.agents import create_agent
from langchain_core.language_models.fake_chat_models import FakeListChatModel
agent = create_agent(FakeListChatModel(responses=["Dock 4"]), tools=[])
for update in agent.stream({"messages":[("user","Where?")]}, stream_mode="updates"):
    for node, delta in update.items():
        print(node, [m.content for m in delta["messages"]])
'''
stream_update = studio("read-migrated-updates","Read streams from two library versions","Collect the model's text from old and new streams while skipping internal tool output.",
    [
        "A dependency is a library your application uses. Pinning specifies exactly which version was installed. A migration moves an application to a different version while keeping the behavior its users need. Comparing recordings from both versions can expose a change that produces no error message.",
        "An agent stream delivers updates as execution progresses. In updates mode, each graph node supplies its own named update. The older LangGraph 0.6.11 and langchain-core 0.3.79 combination named the model-producing node 'agent'. The pinned v1 create_agent example names it 'model'. A transcript reader must recognize both when reading old and new records."
    ],
    MIGRATION_EXAMPLE,"Implement solve(rows). The trace projection consists of [node, list_of_texts] updates. Collect texts from both 'agent' and 'model' nodes in order. Ignore tools and all other nodes.",MIGRATION+"#streaming-node-name-rename",
    "rows","""
transcript = []
for node, texts in rows:
    # TODO: Collect texts for both model-node names encountered in the archived streams.
    pass
return transcript
""",
    ["Compare the node key in the pinned traces.","Support mixed historical and new exports.","Apply a node allowlist before flattening texts."],
    "return [text for node,texts in rows if node in {'agent','model'} for text in texts]",
    [case("Stored v0 trace",[[["agent",["Dock 4"]]]],["Dock 4"],"Keep support for historical records."),case("Current trace",[[["model",["Dock 4"]]]],["Dock 4"],"Accept the v1 model node name."),case("Tool output between updates",[[["agent",["A"]],["tools",["internal"]],["model",["B"]]]],["A","B"],"Filter by node before concatenating text.")],
    "out=[]\nfor node,parts in rows:\n    if node in ('agent','model'): out.extend(parts)\nreturn out",
    "return [x for node,parts in rows if node=='agent' for x in parts]",
    example_explanation="The scripted model replies 'Dock 4' to 'Where?'. Running the v1 example prints model ['Dock 4']. Running the same invocation in the separate legacy environment with langgraph.prebuilt.create_react_agent and the two older pins printed agent ['Dock 4']. The answer text survived the upgrade, while the name used to find it changed.",
    task_steps=[
        "Treat each input row as a node name and a list of displayed texts. Identify the two names used across versions.",
        "When a row belongs to either model node, append its text entries in their original order. Skip internal tool rows.",
        "Check one legacy record, one current record and a mixed stream where a tool update appears between them."
    ],
)

blocks = studio("extract-standard-text","Read the visible text in a reply","Combine the visible text pieces in a model reply and preserve their original spacing.",
    [
        "Message content can be a single string or a list of pieces. A content block is one such piece with a type that describes it. A text block contains words intended for the reader. A reasoning block can contain other data that should stay outside the transcript.",
        "In v1, AIMessage.content_blocks provides a consistent list you can inspect. The display layer can select just the pieces with type 'text' and join their text. Other parts of the application can still use the original full message."
    ],
    '''from langchain.messages import AIMessage
reply = AIMessage(content=[{"type":"text","text":"Dock "},{"type":"text","text":"4"}])
print([b["text"] for b in reply.content_blocks if b["type"]=="text"])''',
    "Implement solve(content). content is either a string or a list of standard blocks of type text or reasoning. Return the concatenation of the text of text blocks in order; preserve their whitespace. Return an empty string when there is no visible text.",MIGRATION+"#read-standardized-content",
    "content","""
from langchain.messages import AIMessage

parts = []
for block in AIMessage(content=content).content_blocks:
    # TODO: Retain the original text only when this block is displayable text.
    pass
return "".join(parts)
""",
    ["Predict the representation for a plain string message.","Inspect AIMessage(content=content).content_blocks.","Join only text blocks with an empty separator."],
    "from langchain.messages import AIMessage\nreturn ''.join(block['text'] for block in AIMessage(content=content).content_blocks if block['type']=='text')",
    [case("Mixed blocks",[[{"type":"reasoning","reasoning":"private"},{"type":"text","text":"A "},{"type":"text","text":"B"}]],"A B","Preserve whitespace in text blocks and omit other block types."),case("Legacy text",["plain"],"plain","Continue to display plain strings."),case("No display text",[[]],"","An empty message has no display text.")],
    "if isinstance(content,str): return content\nreturn ''.join(b['text'] for b in content if b.get('type')=='text')",
    "return str(content)",
    example_explanation="The reply has a first text block containing 'Dock ' with a trailing space and a second containing '4'. The print shows ['Dock ', '4']. Joining those two strings with an empty separator yields 'Dock 4'. Preserving the trailing space is what keeps the words separate.",
    task_steps=[
        "Construct an AIMessage from the supplied content and inspect content_blocks.",
        "Read only blocks whose type is text and collect each text value exactly as supplied.",
        "Join the pieces in source order with no added separator. Try plain text, a mix of text and reasoning, and an empty message."
    ],
)

adapter = studio("migration-regression-workshop","Keep a transcript reader working after an upgrade","Read old and new transcripts, preserving separate messages and omitting internal tool results.",
    [
        "An adapter translates the form a library supplies into the form your application promises. This transcript adapter must handle two changes independently: the node supplying model messages has a new name, and a message may contain several typed blocks.",
        "A regression case is a small input kept to ensure an older behavior continues working. An archive can contain both update names. Keep separate model messages as separate rows so a repeated reply remains visible to the person reading the transcript."
    ],
    """
from langchain.messages import AIMessage

updates = [
    ("agent", ["Ready"]),
    ("tools", ["internal"]),
    ("model", [[{"type": "text", "text": "Dock "}, {"type": "text", "text": "4"}]]),
]
for node, contents in updates:
    if node in ("model", "agent"):
        for content in contents:
            message = AIMessage(content=content)
            print("".join(b["text"] for b in message.content_blocks if b["type"] == "text"))
""","Implement solve(updates). Each update is [node, contents] where contents is a list of message contents (plain strings or lists of standard text/reasoning blocks). Export only agent/model messages. Keep each nonempty text projection as one row in source order. Supply a notebook regression case that failed before your repair.",MIGRATION+"#standard-content",
    "updates","""
from langchain.messages import AIMessage

transcript = []
for node, contents in updates:
    # TODO: Recognize both releases' model nodes.
    # TODO: Build one visible row per nonempty text-bearing message at that node.
    pass
return transcript
""",["First isolate which node produced each update.","Normalize each message separately before appending it.","Test a legacy text, a multi-block reply, and a tool-only update."],
    """from langchain.messages import AIMessage
transcript=[]
for node, contents in updates:
    if node not in ('agent','model'): continue
    for content in contents:
        parts=AIMessage(content=content).content_blocks
        text=''.join(b['text'] for b in parts if b['type']=='text')
        if text: transcript.append(text)
return transcript""",
    [case("Legacy archive",[[["agent",["Dock 4"]]]],["Dock 4"],"Keep the legacy agent projection."),case("Current archive",[[["model",[[{"type":"reasoning","reasoning":"plan"},{"type":"text","text":"Dock "},{"type":"text","text":"5"}]]]]],["Dock 5"],"Project text blocks as one message."),case("Mixed held-out archive",[[["tools",["internal"]],["model",[[], "A"]],["agent",["A"]]]],["A","A"],"Ignore internal payloads, skip empty messages and preserve repetitions.")],
    """def text(value):
    if isinstance(value,str): return value
    return ''.join(b['text'] for b in value if b.get('type')=='text')
rows=[text(v) for n,items in updates if n in ('model','agent') for v in items]
return [value for value in rows if value]""",
    "return [value for node,items in updates if node=='agent' for value in items if isinstance(value,str)]","assignment",
    example_explanation="The example feeds in an old agent update containing 'Ready', an internal tools update and a new model update with two text blocks. Filtering the two model node names and projecting the text per message prints Ready followed by Dock 4. The tool's 'internal' value never reaches the transcript.",
    task_steps=[
        "Visit only updates whose node produced model messages in either release. Within each selected update, visit its message contents in order.",
        "For each individual message, project and join its text blocks. Append one row if that text is nonempty.",
        "Check that consecutive equal messages stay separate, and that tool-only or reasoning-only updates add no row.",
        "Save a short mixed-archive regression case in the notebook and identify which part of the old reader lost its text."
    ],
)
CH20 = chapter("maintaining-an-application","Maintaining an application","Expert",adapter["objective"],[stream_update,blocks,adapter],[
    q("rename","A v0 listener only handles agent. The v1 model runs successfully but the transcript stays blank. Why?",["Wrong node key","The graph stopped running","The model emitted a tool error"],0,"The update now arrives under model. A successful event is present, so a runtime failure or tool error does not explain the blank transcript.",stream_update["id"]),
    q("content-projection","Which projection preserves public text from a mixed-content message?",["str(message)","Join text blocks","Join every block value"],1,"Typed text blocks define the visible text. Stringifying whole messages or merging arbitrary fields can expose metadata.",blocks["id"]),
    q("migration-proof","Which dataset gives evidence for a compatible release?",["Only the latest sample","No historical records","Legacy, current and mixed held-out cases"],2,"Coverage across revisions and fresh inputs tests both compatibility and the changed contract.",adapter["id"])],
    [q("block4-fake","A regression changes the record ID while the scripted answer stays identical. Which assertion fails?",["Final text equality","The structured tool-argument assertion","Model name equality"],1,"The argument check inspects the changed request. Wording and model identity are unchanged.",calls["id"]),
     q("block4-trace","A search span's input already differs from the expected normalized query. Where should diagnosis start?",["The normalization step","The final citation renderer","The UI font"],0,"An upstream normalized input already diverged. Downstream formatting cannot cause that earlier observation.",diverge["id"]),
     q("block4-paired","Version B fixes one case but breaks another. Which result preserves both changes?",["A net change of zero","Two experiment names","Lists of improved and regressed example IDs"],2,"Per-example transitions expose both changes. A net score and names conceal the affected cases.",paired["id"]),
     q("block4-cost","Two runs share a total-token count but costs differ. What observation can explain it?",["The index name","Different input/output mixtures with different rates","The example ID"],1,"Distinct rates weight token types differently. Dataset and index identifiers do not price an invocation.",meter["id"]),
     q("block4-compat","A mixed archive contains model, tools and agent events. Which events supply transcript rows?",["Every event","Only tools","Text-bearing messages on model and agent"],2,"The two model node aliases cover both releases. Tools carry internal results outside the display contract.",adapter["id"])],
    introduction="Changing a dependency can alter the data your application receives. Compare actual output from two pinned versions, adapt a transcript reader and check archived messages alongside newly produced ones.",
)

CHAPTERS = [CH11,CH12,CH13,CH14,CH15,CH16,CH17,CH18,CH19,CH20]

ORDER_REFERENCE = '''from blocks.advanced_lab import database, open_approval, thread, transaction
from langgraph.types import Command

def decide(state, answer):
    action = answer["action"]
    if action == "reject":
        return {"current":state["current"], "status":"rejected"}
    return {"current":answer.get("value", state["requested"]), "status":"approved"}

with database() as path:
    with transaction(path) as db:
        db.execute("create table proposals(id text primary key, ref text)")
        db.execute("create table receipts(id text primary key, ref text, status text, value text)")
    for event in events:
        kind, key, *detail = event
        config = thread(key)
        # Every delivery opens a fresh graph and saver on the durable file.
        with open_approval(path, decide) as graph:
            snapshot = graph.get_state(config)
            if kind == "submit":
                ref, value = detail
                if snapshot.values or ref not in orders:
                    continue
                with transaction(path) as db:
                    last = db.execute("select value from receipts where ref=? and status='approved' order by rowid desc limit 1",(ref,)).fetchone()
                    db.execute("insert into proposals values (?,?)",(key,ref))
                graph.invoke({"order":ref,"current":last[0] if last else orders[ref],
                              "requested":value,"event_id":key,"status":"waiting"},config)
                continue
            if not snapshot.values:
                continue
            if snapshot.next:
                final = graph.invoke(Command(resume=detail[0]),config)
            else:
                final = snapshot.values
            # The graph checkpoint holds the definitive decision across a crash.
            if kind == "crash":
                continue
            with transaction(path) as db:
                db.execute("insert or ignore into receipts values (?,?,?,?)",
                           (key, final["order"], final["status"], final["current"]))
    with transaction(path) as db:
        history = [list(r) for r in db.execute("select id,ref,value from receipts where status='approved' order by rowid")]
        pending = [r[0] for r in db.execute("select id from proposals where id not in (select id from receipts) order by rowid")]
    current = dict(orders)
    for key, ref, value in history:
        current[ref] = value
    return {"orders":current,"history":history,"pending":pending}'''

ORDER_ALTERNATE = '''import json
from pathlib import Path
from blocks.advanced_lab import database

def consume(store, event):
    kind, key, *fields = event
    proposals = store["proposals"]
    if kind=="submit":
        ref, value = fields
        if ref in orders and key not in proposals:
            proposals[key] = {"ref":ref,"value":value}
        return
    if key not in proposals or key in store["completed"]: return
    entry = proposals[key]
    if "decision" not in entry: entry["decision"] = fields[0]
    if kind=="crash": return
    answer = entry["decision"]
    if answer["action"]!="reject":
        label = answer.get("value",entry["value"])
        store["history"].append([key,entry["ref"],label])
        store["orders"][entry["ref"]] = label
    store["completed"].append(key)

with database() as filename:
    journal=Path(filename)
    state={"orders":dict(orders),"history":[],"proposals":{},"completed":[]}
    journal.write_text(json.dumps(state))
    for event in events:
        state=json.loads(journal.read_text())
        consume(state,event)
        journal.write_text(json.dumps(state))
    state=json.loads(journal.read_text())
return {"orders":state["orders"],"history":state["history"],
        "pending":[k for k in state["proposals"] if k not in state["completed"]]}'''

ORDER_BRIEF = ("Implement solve(orders, events). orders maps order IDs to current labels. A ['submit', operation_id, order_id, proposed_label] "
    "opens an approval for a known order. Ignore unknown orders and repeat submissions of the same operation. "
    "A ['review', operation_id, {'action':'approve' or 'reject'}] applies the first decision for a known operation. "
    "Ignore stray reviews. Persist proposals and decisions across fresh worker connections. Return {'orders': final labels by order, "
    "'history': [[operation_id, order_id, applied_label], ...] in effect order, 'pending': undelivered operation IDs in proposal order}. ")
ORDER_CASES = [
    case("Interleaved approvals", [{"N":"old","S":"old"},[["submit","p","N","red"],["submit","q","S","blue"],["review","q",{"action":"approve"}]]],
         {"orders":{"N":"old","S":"blue"},"history":[["q","S","blue"]],"pending":["p"]},"Resume the selected order; keep other proposals pending."),
    case("Stray, rejected and unknown", [{"N":"old"},[["review","unknown",{"action":"approve"}],["submit","x","missing","a"],["submit","y","N","b"],["review","y",{"action":"reject"}]]],
         {"orders":{"N":"old"},"history":[],"pending":[]},"Validate order existence and keep rejected edits out of applied history."),
    case("First proposal wins",[{"P":"a"},[["submit","m","P","b"],["submit","m","P","c"],["review","m",{"action":"approve"}],["review","m",{"action":"approve"}]]],
         {"orders":{"P":"b"},"history":[["m","P","b"]],"pending":[]},"Keep operation identity stable across repeat submissions and reviews.")]
ORDER_RUBRIC = [
    "Functional correctness (automated). Pass known, unknown, rejected and concurrently pending orders. History must agree with final order state.",
    "Recovery (self-review). Replace the worker between proposal and decision. Save a test that reopens the same file and compares both pending threads.",
    "Design judgment (self-review). Compare checkpoint-only and checkpoint-plus-receipt designs. Cite one replay trace and identify a failure boundary that would change your choice.",
    "Transfer (automated in the revision). Keep the first submission in its workspace. The second workspace reruns the original acceptance cases alongside crash and edit cases."]
order_project = studio("project-support-agent","Build a resumable support agent","Build an order-change service that waits for approval and keeps an accurate history across worker restarts.",
    [
        "A support agent helps a desk worker change an order label. There are two separate moments in a change. Submitting proposes a new label for a known order. Reviewing later decides whether the change takes effect. Until then the proposal is pending, and the order still shows its previous label.",
        "Use the order ID to find the order and a separate operation ID to track one proposed change. A checkpoint saves a waiting job so a replacement worker can reopen it. The local open_approval(path, decide) helper provides a graph that asks for review. Its decide function receives state fields order, current, requested, event_id and status, plus the human answer. You can design the graph yourself or use this helper."
    ],
    """
from blocks.advanced_lab import database, open_approval, thread
from langgraph.types import Command

def decide(state, answer):
    if answer["action"] == "approve":
        return {"current": state["requested"], "status": "approved"}
    return {"status": "rejected"}

config = thread("operation-8")
with database() as path:
    with open_approval(path, decide) as first:
        waiting = first.invoke({"order":"P3", "current":"bay 1", "requested":"bay 2",
                                "event_id":"operation-8", "status":"waiting"}, config)
        print(waiting["__interrupt__"][0].value)
    with open_approval(path, decide) as replacement:
        done = replacement.invoke(Command(resume={"action":"approve"}), config)
        print(done["current"])
""",ORDER_BRIEF+"In the notebook, record a two-order recovery trace and your reasoning. A separate change-request workspace follows this release.",INTERRUPT+"#approve-or-reject",
    "orders, events","",["Use the operation ID as the checkpoint thread ID.","Reopen a durable saver before applying the returned reviewer decision.","Represent pending work and committed effects explicitly so delivery and inspection agree."],
    ORDER_REFERENCE,ORDER_CASES,ORDER_ALTERNATE,ORDER_ALTERNATE.replace("key in store[\"completed\"]","False"),"project",ORDER_RUBRIC,
    example_explanation="The example starts order P3 at 'bay 1' and proposes 'bay 2'. It prints {'order': 'P3', 'proposed': 'bay 2'} before closing the first worker. The replacement reopens the same file and approves the same operation. It prints bay 2. In the project, several operations can pause, so the operation ID must select exactly one of them.",
    task_steps=[
        "Start on a blank file with solve(orders, events). Sketch the ordered history, final orders and pending IDs for one proposal before handling multiple orders.",
        "Handle submit events. Look up the order, create a durable pending proposal for its operation ID, and leave its current label alone. Ignore unknown orders and repeated operation IDs.",
        "On review, reopen the saved operation, apply the first approval or rejection, and record the final decision. Add only applied changes to the history.",
        "Return final orders, ordered history and pending IDs. Run two interleaved orders and a repeated approval. In the notebook, show which evidence proves the second worker resumed the intended operation."
    ],
    editor_placeholder="# TODO: Define solve(orders, events) and build a durable proposal and review flow for one order first.",
)

order_revision = studio("project-support-agent-replay","Change request: recover an interrupted approval","Recover a saved reviewer decision after a crash and deliver the resulting order change once.",
    [
        "A worker can stop after recording a reviewer's answer but before updating the order. The recorded decision and its delivered effect are two distinct facts. A later delivery, called a replay, must finish the original work even if its incoming answer differs.",
        "A receipt is a durable record that a particular operation's effect has already been applied. Use it to recognize duplicate deliveries. An edit introduces another case: the reviewer supplies the final label, which can differ from the original proposal. Keep the original release in its own workspace for comparison."
    ],
    """
from blocks.advanced_lab import database, transaction

with database() as path:
    with transaction(path) as first:
        first.execute("create table reviews (id text primary key, label text)")
        first.execute("create table receipts (id text primary key, label text)")
        first.execute("insert into reviews values (?, ?)", ("R1", "shelf 3"))
    for delivery in range(2):
        with transaction(path) as worker:
            worker.execute("insert or ignore into receipts select id, label from reviews where id=?", ("R1",))
    with transaction(path) as reader:
        print(reader.execute("select id, label from receipts").fetchall())
""",ORDER_BRIEF+"Add ['crash', operation_id, decision], which records a decision and stops before delivering its effect. A subsequent review finalizes the saved decision even if its new payload disagrees. Pending includes a recorded decision awaiting delivery. Add {'action':'edit','value':replacement}. Record a test that fails before the change and passes after it.",
    INTERRUPT+"#side-effects-called-before-interrupt-must-be-idempotent","orders, events","",
    ["Separate the saved decision from the delivered effect.","A replay may arrive after either durability boundary. Read the saved state first.","Persist a unique receipt together with the order effect and retain earlier acceptance cases."],
    ORDER_REFERENCE,ORDER_CASES+[
        case("Interrupted edit replay",[{"A":"old"},[["submit","op","A","first"],["crash","op",{"action":"edit","value":"reviewed"}],["review","op",{"action":"reject"}],["review","op",{"action":"approve"}]]],{"orders":{"A":"reviewed"},"history":[["op","A","reviewed"]],"pending":[]},"Restore the original durable edit and deliver its effect exactly once."),
        case("Undelivered decision",[{"A":"old"},[["submit","op","A","new"],["crash","op",{"action":"approve"}]]],{"orders":{"A":"old"},"history":[],"pending":["op"]},"A crash after decision recording must leave delivery pending."),
        case("Replayed rejection",[{"A":"old"},[["submit","op","A","new"],["crash","op",{"action":"reject"}],["review","op",{"action":"edit","value":"bad"}]]],{"orders":{"A":"old"},"history":[],"pending":[]},"Retain the rejected decision across replay.")],
    ORDER_ALTERNATE,ORDER_ALTERNATE.replace('if kind=="crash": return','if False: return'),"revision",ORDER_RUBRIC,
    example_explanation="The first connection records operation R1's approved label 'shelf 3' and then closes before delivery. The second worker reads that saved value twice. Each delivery tries to insert a receipt for R1, whose ID is unique. The final print is [('R1', 'shelf 3')], showing one durable effect after two attempts.",
    task_steps=[
        "Reproduce the failure on paper for one edited proposal. Mark the moment the review becomes durable and the later moment its label enters order history.",
        "Extend your earlier design so a crash event saves the decision but leaves delivery pending. An edit must store the reviewer's replacement value.",
        "On a later review, load the saved decision, preserve any rejection and apply an approved effect once. Record a receipt keyed by operation ID.",
        "Compare both revisions on the original cases, a crash followed by a conflicting decision, and repeated delivery. Save the failing-before/passing-after case and explain which durable facts distinguish the two recovery points."
    ],
    editor_placeholder="# TODO: Define solve(orders, events) and recover a recorded reviewer decision before delivering its order update.",
)

TRIAGE_ROUTE = '''def route(text, rules):
    from langchain_core.runnables import RunnableLambda
    normalize = RunnableLambda(lambda value: set(value.casefold().split()))
    def first_match(tokens):
        for label, words in rules:
            matches = sorted(tokens.intersection(word.casefold() for word in words))
            if matches:
                return [label, matches]
        return ["general", []]
    return (normalize | RunnableLambda(first_match)).invoke(text)
'''
TRIAGE_ALT_ROUTE = '''def route(text, rules):
    tokens = [word.casefold() for word in text.split()]
    for owner, vocabulary in rules:
        hits = {v.casefold() for v in vocabulary if v.casefold() in tokens}
        if hits:
            return [owner,sorted(hits)]
    return ["general",[]]
'''
TRIAGE_BODY = '''traces = []
errors = {}
for id, text, expected in rows:
    owner, matches = route(text, rules)
    traces.append([id,owner,matches])
    if owner != expected:
        errors.setdefault(expected,[]).append(id)
return {"trace":traces,"errors":errors}'''
TRIAGE_ALT_BODY = '''trace=[[key,*route(text,rules)] for key,text,ref in rows]
errors={}
for (key,_,ref),(_,pred,_) in zip(rows,trace):
    if pred!=ref: errors.setdefault(ref,[]).append(key)
return {"trace":trace,"errors":errors}'''
RULES = [["delivery",["parcel","track"]],["returns",["return","refund"]]]
TRIAGE_CASES = [
    case("Mixed signals with precedence",[RULES,[["a","REFUND my parcel","returns"],["b","track PARCEL track","delivery"],["c","hours","general"]]],
        {"trace":[["a","delivery",["parcel"]],["b","delivery",["parcel","track"]],["c","general",[]]],"errors":{"returns":["a"]}},"Use the first matching rule. Keep matched tokens for that rule and record errors by reference label."),
    case("Empty registry",[[],[["x","where","delivery"],["y","","general"]]],
         {"trace":[["x","general",[]],["y","general",[]]],"errors":{"delivery":["x"]}},"Retain fallback cases in the dataset and report their errors."),
    case("New vocabulary",[[["booking",["reschedule","seat"]]], [["d","SEAT seat","booking"],["e","seating","general"]]],
         {"trace":[["d","booking",["seat"]],["e","general",[]]],"errors":{}},"Make decisions from this registry using whole tokens.")]
TRIAGE_RUBRIC = [
    "Routing and trace (automated). Preserve dataset order, rule priority and matched evidence. Include fallback observations.",
    "Diagnosis (self-review). Find a plausible wrong prediction, use its matched tokens to explain the first divergence, and save a new regression case.",
    "Design judgment (self-review). Compare deterministic routing with a specialist model. Cite at least one held-out error and measured latency that would justify the additional call.",
    "Transfer (automated in the revision). Evaluate the new category and earlier categories on the same rows; report per-category regressions and measured latency."]
TRIAGE_CONTRACT = ("Tokenize with casefold() and split() on whitespace. Rules are ordered [label, vocabulary] pairs with single-word entries. "
    "Match whole tokens case-insensitively. Use the first rule with at least one hit and report its sorted unique matching tokens. Fall back to ['general', []]. ")
triage_project = studio("project-triage-system","Build an auditable triage system","Send service requests to teams and show which words explain each decision on a labeled test set.",
    [
        "Triage means directing a request to the team best placed to handle it. A routing rule pairs a team name with the words it recognizes. The registry is the ordered collection of these rules. The first matching rule wins when one request mentions several teams' words.",
        "A labeled example contains a request and a reference team. Keep that known answer out of the router, then compare it with the predicted team to evaluate the result. An auditable trace records the prediction and the words supporting it so a person can investigate each mistake."
    ],
    """
rules = [("delivery", ["parcel", "track"]), ("returns", ["refund"])]
words = set("REFUND my parcel".casefold().split())
owner, evidence = "general", []
for label, vocabulary in rules:
    matches = sorted(words.intersection(vocabulary))
    if matches:
        owner, evidence = label, matches
        break
print(owner, evidence)
""","Implement solve(rules, rows). "+TRIAGE_CONTRACT+"Rows are [unique_id, text, reference]. Return {'trace': [[id, owner, matched_tokens], ...], 'errors': {reference_label: [misrouted IDs in dataset order]}}. Omit labels with no errors. Save a new held-out example and a short design comparison in your notebook.",
    DOC+"langsmith/evaluation-concepts#offline-evaluations","rules, rows","",["Separate prediction inputs from evaluation labels.","Resolve overlapping rules by their supplied order and preserve matched evidence.","Join each trace to its reference to form the per-category error report."],
    TRIAGE_ROUTE+TRIAGE_BODY,TRIAGE_CASES,TRIAGE_ALT_ROUTE+TRIAGE_ALT_BODY,(TRIAGE_ALT_ROUTE+TRIAGE_ALT_BODY).replace("for owner, vocabulary in rules:","for owner, vocabulary in reversed(rules):"),"project",TRIAGE_RUBRIC,
    example_explanation="For 'REFUND my parcel', the example finds 'parcel' under delivery before it examines the returns rule. It prints delivery ['parcel']. If the known team for that request is returns, the trace explains how the priority order produced a misroute. A request matching neither rule would produce general and an empty evidence list.",
    task_steps=[
        "Start a blank file with solve(rules, rows). Write a routing function that receives request text and the provided rule registry, leaving the reference label for evaluation.",
        "Split text on whitespace, fold case, and test whole words against each rule's vocabulary. Return the first matching team and its sorted unique matched tokens, or general and an empty list.",
        "Run the router on every labeled case in dataset order. Store [ID, predicted team, evidence] and group misrouted IDs by their reference team.",
        "Test an overlap, repeated tokens, and an unseen word. In the notebook, use one held-out error to compare this design with one that consults a specialist model."
    ],
    editor_placeholder="# TODO: Define solve(rules, rows) and route one ticket while recording which rule words matched.",
)

COMPARE_BODY = '''experiments={}
for release, registry, ms_index in [("before",rules,3), ("after",[priority_rule,*rules],4)]:
    trace=[]
    errors={}
    elapsed=0
    for row in rows:
        key,text,ref=row[:3]
        owner,hits=route(text,registry)
        trace.append([key,owner,hits])
        if owner!=ref: errors.setdefault(ref,[]).append(key)
        elapsed+=row[ms_index]
    experiments[release]={"trace":trace,"errors":errors,"ms":elapsed}
return experiments'''
COMPARE_ALT = '''def run(registry, column):
    record={"trace":[],"errors":{},"ms":sum(r[column] for r in rows)}
    for key,text,ref,*times in rows:
        out=route(text,registry)
        record["trace"].append([key,*out])
        if out[0]!=ref: record["errors"].setdefault(ref,[]).append(key)
    return record
return {"before":run(rules,3),"after":run([priority_rule]+rules,4)}'''
def experiment(trace, errors, ms):
    return {"trace":trace,"errors":errors,"ms":ms}

def revision_case(original):
    rules, rows=original["args"]
    record=original["expected"]
    return case("Earlier release: "+original["label"],[rules,["inspection",["unseen"]],[r+[2,3] for r in rows]],
        {name:experiment(record["trace"],record["errors"],rate*len(rows)) for name,rate in [("before",2),("after",3)]},original["action"])

triage_revision = studio("project-triage-category","Change request: introduce a priority category","Add an inspection team and show how it changes routing errors and processing time on the same requests.",
    [
        "The desk is adding an inspection team. A priority rule is a routing rule placed before existing rules. It lets damaged items go to inspection even when a delivery rule also matches. The change can help a new category while taking correct requests away from an earlier team.",
        "Compare versions on a held-out workload, a collection kept for testing. The reference label says which team should receive each case. A latency measurement gives the time in milliseconds that one version took for that case. Report errors and elapsed times separately so the team can judge the trade-off."
    ],
    """
text, expected = "damaged parcel", "inspection"
old = [("delivery", {"parcel"})]
new = [("inspection", {"damaged"}), *old]
for label, registry, ms in [("before", old, 10), ("after", new, 14)]:
    words = set(text.casefold().split())
    owner = next((team for team, vocab in registry if words & vocab), "general")
    print(label, owner, owner == expected, ms)
""","Implement solve(rules, priority_rule, rows). "+TRIAGE_CONTRACT+"Rows are [id, text, reference, before_ms, after_ms]. The earlier release uses rules, the revised release prepends priority_rule. Return {before: {trace, errors, ms}, after: {trace, errors, ms}} with the original trace and error formats and total measured milliseconds per release. In your notebook justify release or rollback from both results.",
    DOC+"langsmith/evaluate-llm-application#explore-the-results","rules, priority_rule, rows","",
    ["Keep the held-out rows identical for both runs.","Prepend the new rule only to the second registry.","Inspect errors by true category and total the appropriate timing column for each version."],
    TRIAGE_ROUTE+COMPARE_BODY,[revision_case(c) for c in TRIAGE_CASES]+[
       case("New specialist shifts errors",[RULES,["inspection",["damaged"]],[["n","damaged parcel","inspection",10,14],["p","track damaged","delivery",7,11],["q","refund","returns",4,4]]],
          {"before":experiment([["n","delivery",["parcel"]],["p","delivery",["track"]],["q","returns",["refund"]]],{"inspection":["n"]},21),
           "after":experiment([["n","inspection",["damaged"]],["p","inspection",["damaged"]],["q","returns",["refund"]]],{"delivery":["p"]},29)},
          "Evaluate both registries on the same cases, including a displaced earlier success."),
       case("No held-out rows",[RULES,["inspection",["damaged"]],[]],{"before":experiment([],{},0),"after":experiment([],{},0)},"An empty workload contributes zero measured time to both versions.")],
    TRIAGE_ALT_ROUTE+COMPARE_ALT,(TRIAGE_ALT_ROUTE+COMPARE_ALT).replace("run([priority_rule]+rules,4)","run(rules+[priority_rule],4)"),"revision",TRIAGE_RUBRIC,
    example_explanation="For the held-out request 'damaged parcel', the baseline registry selects delivery in 10 ms and the registry with the new priority rule selects inspection in 14 ms. The known team is inspection, so the two lines show before delivery False 10 and after inspection True 14. The extra 4 ms can now be weighed against a corrected routing decision.",
    task_steps=[
        "Start a separate solve(rules, priority_rule, rows) implementation and reuse the first release's routing contract. Keep its original rule order for the baseline.",
        "Evaluate the same held-out requests again with priority_rule prepended. Preserve the trace and group errors by the reference label for each version.",
        "Add each release's own measured time column and return the before and after reports. Retain examples that both releases already handled correctly.",
        "Compare a corrected inspection ticket with a delivery ticket displaced by the new rule. Record the evidence and latency threshold that would support release or rollback."
    ],
    editor_placeholder="# TODO: Define solve(rules, priority_rule, rows) and compare both routing releases on the same held-out tickets.",
)

PROJECTS = [order_project,order_revision,triage_project,triage_revision]
