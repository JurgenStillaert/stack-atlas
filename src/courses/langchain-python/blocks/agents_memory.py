"""Agent traces, conversation isolation and local ingestion labs."""

from ..authoring import case, chapter, lesson, question
from .messages_tools import DOC, REF


TRACE = "from langchain_core.messages import AIMessage, ToolMessage\n\n"
AGENT = '''from langchain.agents import create_agent
from langchain_core.tools import tool
from langchain_core.messages import ToolMessage
from blocks.desk_lab import RequestTape

'''
AGENT_DEMO = AGENT + '''@tool
def drawer(label: str) -> str:
    """Find the drawer assigned to a label."""
    return {"pins": "D6"}.get(label, "unknown")

steps = [{"name": "drawer", "args": {"label": "pins"}}]
agent = create_agent(RequestTape(steps=steps), tools=[drawer])
state = agent.invoke({"messages": [("human", "Where are the pins?")]})
for message in state["messages"]:
    print(message.type, message.content)
'''
calls = lesson("match-tool-receipts","Match tool receipts to requests","Reconstruct tool outcomes even when parallel results arrive out of order.",
    [
        "An assistant may ask a parts counter to do two lookups before either one finishes. To show the right result beside each request, it needs a way to recognize which call each answer belongs to. A call ID is a distinct label for one attempt to use a tool.",
        "In LangChain an AIMessage can carry a tool_calls list. Each entry names the tool, its arguments and its ID. A ToolMessage carries the result and its matching tool_call_id. Two requests may name the same tool, so compare the IDs even when the second result arrives first.",
    ],
    TRACE + '''request = AIMessage(content="", tool_calls=[
    {"name":"drawer", "args":{"label":"wire"}, "id":"B"}])
result = ToolMessage("D9", tool_call_id="B")
print(request.tool_calls[0]["id"], result.tool_call_id, result.content)''',
    "Implement solve(ids, receipts). ids lists distinct call IDs in request order. Each receipt is [call_id, result_text]. Return [id, result_text] for every requested ID in original order, with None for a missing receipt. Ignore receipts for unrelated calls.",
    DOC+"messages#tool-message", TRACE + '''def solve(ids, receipts):
    # TODO: Index the incoming result texts by call ID.
    # TODO: In request order, report each result or None for a pending call.
    return []
''',
    ["What stays stable when two results arrive in a different order?", "Build a lookup keyed by tool_call_id.", "Visit the requested IDs in order and look up each optional result."],
    TRACE+'''def solve(ids, receipts):
    messages = [ToolMessage(value, tool_call_id=key) for key, value in receipts]
    found = {m.tool_call_id: m.content for m in messages}
    return [[key, found.get(key)] for key in ids]
''',
    [case("Reverse completion", [["a","b"],[["b","West"],["a","East"]]], [["a","East"],["b","West"]], "Match by ID before ordering the display."),
     case("Missing and unrelated receipts", [["z","x"],[["y","old"],["x",""]]], [["z",None],["x",""]], "Distinguish a missing receipt from an empty but present result.")],
    'def solve(ids, receipts):\n    return [[key, next((v for ref,v in receipts if ref==key), None)] for key in ids]',
    'def solve(ids, receipts):\n    return [[key, row[1]] for key,row in zip(ids, receipts)]',
    example_explanation="The AIMessage requests drawer(label='wire') under ID 'B'. The ToolMessage records the answer 'D9' under tool_call_id 'B'. The last line prints 'B B D9'. The matching first two values are what link this drawer location to that request.",
    task_steps=[
        "Read the two inputs: ids lists calls in request order, while receipts can arrive in any order.",
        "Build a dictionary keyed by the call ID in each receipt. Preserve result text even if it is an empty string.",
        "Walk through ids to return one [id, result] row per requested call. Put None in a row whose receipt has not arrived.",
        "Try receipts for b then a while the requested order is a then b. Check that each result stays with the correct ID.",
    ],
)

LOCATE = AGENT + '''def solve(catalog, label):
    @tool
    def drawer(label: str) -> str:
        """Look up a parts drawer by label."""
        return catalog.get(label, "unlisted")

    steps = [{"name": "drawer", "args": {"label": label}}]
    machine = create_agent(RequestTape(steps=steps), tools=[drawer])
    state = machine.invoke({"messages": [("human", f"Locate {label}.")]})
    messages = state["messages"]
    return {"roles": [m.type for m in messages], "answer": messages[-1].content}
'''
runloop = lesson("run-parts-agent","Run a tool-using agent","Execute a complete local agent loop and inspect the evidence behind its final answer.",
    [
        "An agent connects a model that decides what to do with tools that can actually do it. Calling a tool involves three parts: the model asks, a Python function runs, and the model sees the result. LangChain's create_agent repeats this exchange until the model produces a final reply.",
        "RequestTape is a small local model that follows a list of requests you give it. It makes the same decision each time, so you can see whether your real lookup function ran. The agent's state is a dictionary holding the conversation; state['messages'] contains the visitor's question, tool exchange and final reply.",
    ],
    AGENT_DEMO,"Write solve(catalog, label) using create_agent and RequestTape. Register drawer(label: str), which looks up catalog[label] and returns 'unlisted' when absent. Supply one scripted drawer call. Return {'roles': all message type strings in order, 'answer': final message content}.",
    DOC+"agents#invocation",AGENT + '''def solve(catalog, label):
    # TODO: Define drawer here so the tool can read this caller's catalog.
    # TODO: Script a drawer request and give the tool and model to create_agent.
    # TODO: Run one conversation and return its roles and final answer.
    return {}
''',
    ["Who executes the proposed call?", "RequestTape needs steps=[{'name':'drawer','args':{'label':label}}].", "Inspect all messages in the final state after invoke returns."],LOCATE,
    [case("Drawer changed last shift", [{"pins":"K4"},"pins"], {"roles":["human","ai","tool","ai"],"answer":"K4"}, "Look for both an AI tool request and an actual tool result."),
     case("Part absent", [{"wire":"J8"},"tape"], {"roles":["human","ai","tool","ai"],"answer":"unlisted"}, "Have the tool handle a missing catalog key.")],
    LOCATE.replace('state = machine.invoke({"messages": [("human", f"Locate {label}.")]})\n    messages = state["messages"]','for snapshot in machine.stream({"messages": [("human", label)]}, stream_mode="values"):\n        messages = snapshot["messages"]'),
    'def solve(catalog,label):\n    return {"roles":["human","ai"],"answer":catalog.get(label,"unlisted")}',
    example_explanation="The visitor asks where the pins are. In order, the example prints 'human Where are the pins?', 'ai' with empty text, 'tool D6', and 'ai D6'. The first AI message stores its drawer request in tool_calls, so it has no text to print. The tool finds D6 in the catalog and the local model repeats that actual result.",
    task_steps=[
        "Inside solve, define a @tool named drawer with a string label. Give it a docstring and read the location from catalog, with 'unlisted' as the missing-label result.",
        "Prepare one request for RequestTape that names drawer and supplies the incoming label as an argument.",
        "Build an agent with that model and tool. Invoke it with a human message asking for the part.",
        "From the final state, collect the type of every message and the content of the last message. Try a part missing from the catalog.",
    ],
)

LOOP = AGENT + '''def solve(catalog, attempts):
    @tool
    def drawer(label: str) -> str:
        """Look up a parts drawer by label."""
        return catalog.get(label, "unlisted")

    steps = [{"name": "drawer", "args": args} for args in attempts]
    graph = create_agent(RequestTape(steps=steps), tools=[drawer])
    state = graph.invoke({"messages": [("human", "Find the requested drawers.")]})
    messages = state["messages"]
    receipts = [[m.tool_call_id, m.status] for m in messages if isinstance(m, ToolMessage)]
    return {"receipts": receipts, "answer": messages[-1].content}
'''
repair = lesson("repair-tool-loop","Diagnose a failed parts lookup","Run a failing tool request through repair and distinguish its error receipt from a later successful call.",
    [
        "A trace is a record of what happened during a run. If a person sees a correct final answer after a broken lookup, the trace can show both the failed attempt and its repair. This helps a support engineer tell whether the catalog had missing information or the model sent the wrong arguments.",
        "LangChain checks a tool's arguments before calling the tool. When an argument is missing, the default tool handler creates a ToolMessage with status 'error'. A later, well-formed call gets a separate ID and a 'success' result. Even a result such as 'unlisted' counts as a successful lookup when the arguments were valid.",
    ],
    AGENT + '''@tool
def drawer(label: str) -> str:
    """Look up a drawer by its label."""
    return {"pins": "D6"}.get(label, "unlisted")

steps = [
    {"name": "drawer", "args": {}},
    {"name": "drawer", "args": {"label": "pins"}},
]
agent = create_agent(RequestTape(steps=steps), tools=[drawer])
messages = agent.invoke({"messages": [("human", "Find the pins.") ]})["messages"]
for message in messages:
    if isinstance(message, ToolMessage):
        print(message.tool_call_id, message.status)
print("answer", messages[-1].content)
''',
    "Implement solve(catalog, attempts). Register drawer as in the preceding lesson. Script one drawer request for each argument dictionary in attempts. Return {'receipts': [[tool_call_id, status], ...], 'answer': final text}. IDs start at job-1. Valid calls return the drawer or 'unlisted'. Tests end with a valid call or have no calls. With no calls the model answers 'No lookup requested.'.",
    DOC+"test/unit-testing#test-a-tool-calling-loop",AGENT + '''def solve(catalog, attempts):
    # TODO: Expose the drawer lookup and script one call for each argument dictionary.
    # TODO: Run the agent and retain the ID and status of every tool receipt.
    return {"receipts": [], "answer": None}
''',
    ["Count actual ToolMessages, including failed calls.", "Default tool invocation validation reports status='error' for a missing required argument.", "Inspect the last AI response separately from the list of tool receipts."],LOOP,
    [case("Malformed name then corrected call", [{"bolts":"B9"},[{"part":"bolts"},{"label":"bolts"}]], {"receipts":[["job-1","error"],["job-2","success"]],"answer":"B9"}, "Check which tool invocation failed validation before the correction."),
     case("Two valid calls, second part missing", [{"nails":"A1"},[{"label":"nails"},{"label":"clips"}]], {"receipts":[["job-1","success"],["job-2","success"]],"answer":"unlisted"}, "A missing catalog entry is a valid tool result, distinct from malformed arguments."),
     case("Agent answers directly", [{},[]], {"receipts":[],"answer":"No lookup requested."}, "Allow the model to terminate without using tools.")],
    LOOP.replace('receipts = [[m.tool_call_id, m.status] for m in messages if isinstance(m, ToolMessage)]','receipts = []\n    for message in messages:\n        if message.type == "tool":\n            receipts.append([message.tool_call_id, message.status])'),
    'def solve(catalog, attempts):\n    return {"receipts":[[f"job-{i+1}","success"] for i,a in enumerate(attempts)], "answer":catalog.get(attempts[-1]["label"], "unlisted")}',kind="assignment",
    example_explanation="The first request omits label. The second supplies 'pins'. The loop prints 'job-1 error', 'job-2 success', then 'answer D6'. Looking only at D6 would hide the initial failure. Recording the IDs and statuses shows exactly which change allowed the agent to finish.",
    task_steps=[
        "Recreate the drawer tool from the last lesson with its required label and 'unlisted' fallback.",
        "Turn each dictionary in attempts into one RequestTape step requesting drawer. Preserve malformed attempts so the real tool handler gets to inspect them.",
        "Invoke the agent once. Walk its messages and collect the tool_call_id and status for each ToolMessage. Read the last message separately for the answer.",
        "Compare a missing label, a valid label absent from the catalog, and no requests at all. Their receipts should distinguish all three situations.",
    ],
)

review5 = [
    question("block1-new-reply","The UI shows a whole AIMessage after a provider swap. At which boundary should the text-only client extract the answer?",["At rendering, from the returned message","At template definition","While constructing the model"],0,"The reply exists after invocation. The earlier steps configure how to ask a question and have no result to render.","inspect-a-message"),
    question("block1-new-speaker","A follow-up transcript labels a previous answer as visitor input. Which evidence identifies the fault earliest?",["Final token count","Roles in the fully rendered prompt","Provider pricing"],1,"Inspect roles before invoking. Token totals and price reveal volume but cannot identify a mislabeled speaker.","splice-chat-history"),
    question("block1-new-schema","An extractor sends {'room':'Oak','seats':false} as valid JSON. Which check protects booking inventory?",["Check for braces","Check that seats is present","Validate a strict positive integer"],2,"Both shape checks pass for false. The field type and range express the booking invariant.","reject-invalid-records"),
    question("block1-new-tool","Both price and page-count tools take sheets. A price request produced a page count. What should you inspect first?",["The selected tool name","The machine clock","The reply's character count"],0,"Equivalent inputs can reach different operations. Dispatch selects the unit of the result. Clock time and string length cannot establish which operation ran.","dispatch-print-tools"),
    question("block1-new-trace","Two calls use drawer. The first was malformed and the second returned B2. Which fields provide evidence of recovery?",["Only the final text","Each result's tool_call_id and status","The number of printed characters"],1,"The ID pairs each result with its attempt and status records its outcome. Final wording and output size can hide an earlier error.","repair-tool-loop"),
]
c5 = chapter("the-agent-loop","The agent loop","Foundations","Demonstrate that an agent executes its selected lookup and recovers from malformed tool arguments.",[calls,runloop,repair],[
    question("receipt-identity","Two requests call drawer with different labels. Which field ties a tool result to the correct request?",["name","tool_call_id","Its position when printed"],1,"The tool name is shared and completion order may change. Each invocation has a distinct call ID.","match-tool-receipts"),
    question("finished-loop","After a tool result the model produces an AIMessage with answer text and no tool calls. What happens in the default loop?",["Re-run the latest tool","Discard the text","Finish with the current state"],2,"The model requested no further action. Repeating a previous tool changes the trajectory, and dropping the answer loses the result.","run-parts-agent"),
],review=review5,
    introduction="A parts clerk has to look up a drawer before answering a visitor. You will follow a model's request through the real tool call to the final answer, then inspect the record of a failed lookup and its repair.",
)

MEM = '''from langchain.agents import create_agent
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langgraph.checkpoint.memory import InMemorySaver

def build_desk():
    return create_agent(FakeListChatModel(responses=["Logged."]), tools=[], checkpointer=InMemorySaver())

def config(thread):
    return {"configurable": {"thread_id": thread}}

'''
MEM_DEMO = MEM + '''desk = build_desk()
for msg in ["Blue card", "Where next?"]:
    state = desk.invoke({"messages": [("human", msg)]}, config("desk-4"))
print([m.content for m in state["messages"] if m.type == "human"])'''
mem1 = lesson("resume-one-thread","Read a continued conversation","Send one new turn at a time and read the accumulated human history.",
    [
        "A visitor who first says 'Blue card' expects the desk to remember it when they ask 'Where next?'. A thread is a named conversation that can span several visits. A checkpoint is a saved copy of its current state, including its accumulated messages.",
        "InMemorySaver keeps checkpoints in this Python process. The supplied build_desk() makes one agent with that saver. The config(thread) helper puts the thread identifier where LangChain expects it. Send a fresh turn under the same identifier and the saver restores the earlier conversation for you.",
    ],
    MEM_DEMO,"Complete solve(thread, turns). Use build_desk(), send each text as a new human message with config(thread), and return all human content in the final state. Empty turns produce [].",
    DOC+"short-term-memory#usage", MEM + '''def solve(thread, turns):
    desk = build_desk()
    # TODO: Send each new turn with this conversation's thread key.
    # TODO: Read just the human messages from the accumulated state.
    return []
''',
    ["Which object owns the checkpointer?", "Construct one agent outside the turn loop.", "Filter the final state's messages by type == 'human'."],
    MEM+'''def solve(thread, turns):
    desk = build_desk()
    state = {"messages": []}
    for text in turns:
        state = desk.invoke({"messages": [("human", text)]}, config(thread))
    return [m.content for m in state["messages"] if m.type == "human"]
''',
    [case("Two equal messages", ["green",["Again","Again"]], ["Again","Again"], "Send each new turn exactly once."),
     case("Empty conversation", ["blue",[]], [], "Handle an unused thread without indexing a missing message.")],
    MEM+'''def solve(thread, turns):
    desk = build_desk()
    for text in turns:
        desk.invoke({"messages":[("human", text)]}, config(thread))
    state = desk.get_state(config(thread)).values
    return [m.content for m in state.get("messages", []) if m.type == "human"]
''',
    'def solve(thread, turns):\n    return turns[-1:]',
    example_explanation="The loop sends 'Blue card' and then 'Where next?' to thread 'desk-4'. The local model says 'Logged.' after each. The final line selects only messages whose type is 'human', printing ['Blue card', 'Where next?']. Both turns are present because the calls shared an agent and a thread key.",
    task_steps=[
        "Call build_desk() once so all turns in this run can reach the same saved state.",
        "Send each text as one new human message using config(thread), and save the most recent state.",
        "Return the contents of the human messages in that state, in order. Handle the case where turns was empty.",
        "Run with two identical turns. The visitor really did send the same words twice, so both should appear.",
    ],
)
mem2 = lesson("inspect-two-threads","Find the leaking thread key","Trace two interleaved conversation histories and repair a shared-key bug.",
    [
        "Imagine two visitors asking different desks to remember their card colors. If both desks write under one thread key, a later visitor can receive someone else's conversation. An isolated thread keeps the visits associated with its exact identifier.",
        "get_state reads the last recorded checkpoint for a chosen thread without adding another turn. Its values dictionary contains the saved messages. For a thread that has never been used, there are no messages to read.",
    ],
    MEM_DEMO.replace('for msg in ["Blue card", "Where next?"]:', 'for thread, msg in [("A", "Blue card"), ("B", "Red card")]:').replace('config("desk-4")','config(thread)'),
    "Repair solve(events, target). Events are [thread, text] pairs. Dispatch each with its own thread ID, then use get_state(config(target)) to return that thread's human messages. An unseen target has no messages.",
    "https://docs.langchain.com/oss/python/langgraph/persistence#quickstart",
    MEM + '''def solve(events, target):
    desk = build_desk()
    for thread, text in events:
        # TODO: Replace the shared write key with the current event's identifier.
        desk.invoke({"messages": [("human", text)]}, config("shared"))
    # TODO: Read the requested target thread instead of a shared checkpoint.
    saved = desk.get_state(config("shared")).values
    return [m.content for m in saved.get("messages", []) if m.type == "human"]
''',
    ["Which two operations select a conversation?", "Compare the config used for the write with the config used for the read.", "Default the messages collection to [] for an unseen target."],
    MEM+'''def solve(events, target):
    desk = build_desk()
    for thread, text in events:
        desk.invoke({"messages":[("human", text)]}, config(thread))
    state = desk.get_state(config(target)).values
    return [m.content for m in state.get("messages", []) if m.type == "human"]
''',
    [case("Lookalike keys", [[["A","Mint"],["a","Lime"],["A","Iced"]],"A"], ["Mint","Iced"], "Preserve the caller's exact thread ID."),
     case("Unseen thread", [[["A","Mint"]],"B"], [], "Read the requested thread instead of the most recent state.")],
    MEM+'''def solve(events, target):
    desk = build_desk()
    found = []
    for thread, text in events:
        state = desk.invoke({"messages":[("human", text)]}, config(thread))
        if thread == target:
            found = [m.content for m in state["messages"] if m.type=="human"]
    return found
''',
    'def solve(events, target):\n    return [text for thread,text in events]',
    example_explanation="Thread 'A' receives 'Blue card', then thread 'B' receives 'Red card'. The example prints the human messages from the state returned by the second call: ['Red card']. Even though A ran first, B started with its own conversation.",
    task_steps=[
        "Run the starter on interleaved A and a inputs. It currently uses the string 'shared' on both the write and the read.",
        "At the first TODO, change the configuration so the message is saved under its incoming thread key. Keep case and spaces exactly.",
        "At the second TODO, select target when reading the checkpoint. Default the list to [] when no messages have been recorded for it.",
        "Look up A, a and an unseen target in turn. Confirm that each receives only its own history.",
    ],
)
mem3 = lesson("conversation-ledger","Audit two interrupted conversations","Build a thread-aware conversation ledger that can answer audit requests in arbitrary order.",
    [
        "An audit asks what was recorded at a particular moment. A supervisor might ask for thread A before and after the visitor adds a note. The first audit must keep its original result when later messages arrive.",
        "A 'say' event writes one cleaned message to a chosen thread. An 'audit' event takes a snapshot, a new list of the human messages saved there so far. Take each snapshot as you encounter the event; waiting until the end would answer every audit with the latest history.",
    ],
    MEM + '''desk = build_desk()
audits = []
for verb, value in [("say", "Blue"), ("audit", ""), ("say", "Green"), ("audit", "")]:
    if verb == "say":
        desk.invoke({"messages": [("human", value)]}, config("desk-4"))
    else:
        history = desk.get_state(config("desk-4")).values.get("messages", [])
        audits.append([m.content for m in history if m.type == "human"])
print(audits)
''',"Write solve(events). ['say', thread, text] appends a turn unless the stripped text is empty. Store its stripped text. ['audit', thread] records [thread, all human texts so far]. Return audit records in order, including empty histories. Use a checkpointed agent. An audit never adds a message.",
    DOC+"short-term-memory#usage",MEM + '''def solve(events):
    desk = build_desk()
    audits = []
    # TODO: Process 'say' writes and 'audit' reads in their original order.
    # TODO: Save a fresh list of this thread's human texts at each audit.
    return audits
''',
    ["Separate commands that change state from commands that only read it.", "Use the individual thread key for every read and write.", "At audit time collect a new list from the checkpoint's message history."],
    MEM+'''def solve(events):
    desk = build_desk()
    audits = []
    for verb, thread, *args in events:
        if verb == "audit":
            history = desk.get_state(config(thread)).values.get("messages", [])
            audits.append([thread, [m.content for m in history if m.type == "human"]])
        elif args[0].strip():
            desk.invoke({"messages":[("human", args[0].strip())]}, config(thread))
    return audits
''',
    [case("Two snapshots of one thread", [[["audit","n"],["say","n"," red "],["audit","n"],["say","n","red"],["audit","n"]]], [["n",[]],["n",["red"]],["n",["red","red"]]], "Make a separate snapshot at each audit point."),
     case("Interleaved desks and a blank turn", [[["say","A","tea"],["say","B","ink"],["say","A"," "],["audit","A"],["audit","B"]]], [["A",["tea"]],["B",["ink"]]], "Validate each turn before writing to its own thread."),
     case("No audit requested", [[["say","X","note"]]], [], "Only audit events should emit a record.")],
    MEM+'''def solve(events):
    desk = build_desk()
    latest, out = {}, []
    for row in events:
        verb, key = row[:2]
        if verb == "say":
            text = row[2].strip()
            if text:
                state = desk.invoke({"messages":[("human",text)]}, config(key))
                latest[key] = [m.content for m in state["messages"] if m.type=="human"]
        else:
            out.append([key, list(latest.get(key, []))])
    return out
''',
    'def solve(events):\n    all_text, out = [], []\n    for row in events:\n        if row[0]=="say": all_text.append(row[2])\n        else: out.append([row[1],all_text.copy()])\n    return out',kind="assignment",
    example_explanation="Thread 'desk-4' gets 'Blue' before the first audit and 'Green' before the second. The printed value is [['Blue'], ['Blue', 'Green']]. Building a fresh list on each audit keeps the first receipt fixed at the point when only 'Blue' was known.",
    task_steps=[
        "Create one checkpointed desk and an empty list for audit results.",
        "Read each event in order. On 'say', strip the text and send a human message only if something remains.",
        "On 'audit', use the supplied thread identifier to read its state. Append [thread, list of human texts so far] to the results.",
        "Return only the audit rows. Test a first-ever audit, another visitor speaking between audits, and a blank 'say'.",
    ],
)
c6 = chapter("conversation-state-and-memory","Conversation state and memory","Intermediate","Resume two interleaved conversations and audit their isolated histories.",[mem1,mem2,mem3],[
    question("thread-delta","After a successful turn, what should the next invocation send to the same checkpointed thread?",["The complete transcript copied as fresh messages","Only the new turn and the same thread config","A random new thread ID"],1,"The checkpoint already holds earlier messages. Resending them can duplicate turns. A new ID selects another conversation.","resume-one-thread"),
    question("read-thread","An audit for thread B shows A's delivery address. What should you compare first?",["The prompt temperature","The display font","Thread keys used on writes and reads"],2,"The checkpointer partitions state by thread keys. Temperature and display changes cannot separate state already mixed under one key.","inspect-two-threads"),
],
    introduction="Two visitors come back to a service desk on the same afternoon. You will give each conversation a name, save its progress between turns and check what the desk knew at a particular moment.",
)
