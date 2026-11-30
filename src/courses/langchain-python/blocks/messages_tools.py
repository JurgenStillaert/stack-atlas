"""Foundations of typed chat inputs, outputs and callable tools."""

from ..authoring import case, chapter, lesson, question


DOC = "https://docs.langchain.com/oss/python/langchain/"
REF = "https://reference.langchain.com/python/langchain-core/"
PROMPT = "from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder\n\n"
PARSER = """from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.exceptions import OutputParserException
from pydantic import BaseModel, Field, StrictInt

class Reservation(BaseModel):
    room: str = Field(min_length=1)
    seats: StrictInt = Field(ge=1, le=8)

parser = PydanticOutputParser(pydantic_object=Reservation)

"""
TOOL = 'from langchain_core.tools import tool\n\n'
STRICT_RESERVATION = '''from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableLambda
from pydantic import BaseModel, Field, StrictInt, ValidationError

class Reservation(BaseModel):
    room: str = Field(min_length=1)
    seats: StrictInt = Field(ge=1, le=8)

parser = StrOutputParser() | RunnableLambda(Reservation.model_validate_json)

'''
TARIFF = TOOL + '''@tool
def postage(sheets: int) -> int:
    """Quote postage in cents for a positive sheet count."""
    return 50 + 5 * sheets

'''


roles = lesson(
    "render-two-roles", "Render a two-role prompt",
    "Inspect exactly which text a template puts in each message.",
    [
        "Suppose a visitor types “Hours?” at the Pier desk. The model needs two pieces of information: which desk it represents and what the visitor asked. A chat message keeps its text (content) together with a role that tells the model who supplied it. A system message gives the desk's instruction. A human message contains the visitor's words.",
        "A prompt is the input prepared for a model. A prompt template is a reusable outline with spaces for values that change. ChatPromptTemplate builds a list of messages. Braces in its template mark spaces to fill, such as {branch}. You can inspect the finished messages before sending anything to a model.",
    ],
    PROMPT + '''template = ChatPromptTemplate.from_messages([("system", "Branch {branch}"), ("human", "{query}")])
for msg in template.invoke({"branch": "Pier", "query": "Hours?"}).messages:
    print(msg.type, msg.content)''',
    "Implement solve(branch, query). Render a system instruction of the form 'Desk: Pier' followed by the unmodified human question. Return [[message.type, message.content], ...] for inspection.",
    REF + "prompts/chat/ChatPromptTemplate",
    PROMPT + '''def solve(branch, query):
    template = ChatPromptTemplate.from_messages([
        ("system", "Desk: {branch}"),
        ("human", "{query}"),
    ])
    # TODO: Render the two input values with template.invoke.
    # TODO: Return the role and text of each rendered message.
    return []
''',
    ["Which values belong to the application and which come from the visitor?", "invoke accepts a mapping whose keys match the placeholders.", "Iterate over the prompt value's messages and collect type and content."],
    PROMPT + '''def solve(branch, query):
    template = ChatPromptTemplate.from_messages([("system", "Desk: {branch}"), ("human", "{query}")])
    return [[m.type, m.content] for m in template.invoke({"branch": branch, "query": query}).messages]
''',
    [case("Visitor asks about a receipt", ["Pier", "Copy?"], [["system","Desk: Pier"],["human","Copy?"]], "Inspect the order and the exact system prefix."),
     case("Visitor types literal braces", ["North", " What is {tax}? "], [["system","Desk: North"],["human"," What is {tax}? "]], "Pass the visitor's text as a variable once, preserving braces and whitespace.")],
    PROMPT + '''def solve(branch, query):
    prompt = ChatPromptTemplate([("system", "Desk: {b}"), ("human", "{q}")])
    return [[m.type, m.content] for m in prompt.format_messages(b=branch, q=query)]
''',
    'def solve(branch, query):\n    return [["human", "Desk: " + branch], ["human", query]]\n',
    example_explanation="The template starts with 'Branch {branch}' and '{query}'. invoke fills these slots using 'Pier' and 'Hours?'. The loop prints two lines in order: 'system Branch Pier', then 'human Hours?'. The labels come from the two roles declared when the template was built.",
    task_steps=[
        "Read the two roles already in solve. The exercise uses the prefix 'Desk: ' for the instruction.",
        "At the first TODO, call template.invoke with branch and query. Save the returned prompt value.",
        "At the second TODO, visit its messages in order. Return one two-item list per message containing its type and content.",
        "Run the sample, then try a visitor question containing {tax}. The braces and spaces in a visitor's question should survive unchanged.",
    ],
)

HISTORY = PROMPT + '''template = ChatPromptTemplate.from_messages([
    ("system", "Keep a receipt."), MessagesPlaceholder("history"), ("human", "{query}")
])

'''
history = lesson(
    "splice-chat-history", "Repair a flattened conversation",
    "Reinsert earlier turns with their original roles and order.",
    [
        "When a visitor asks a follow-up, the model needs to see the earlier question and answer. A conversation history is an ordered list of turns. Each turn records a speaker and their words, so a reply from the assistant keeps the role 'ai'.",
        "A MessagesPlaceholder reserves a position in a template for that entire list. When you render the prompt, each saved turn becomes a separate message at that position. On a first visit the list is empty and the slot adds zero messages.",
    ],
    HISTORY + '''value = template.invoke({"history": [("human", "Desk?"), ("ai", "Pier.")], "query": "Which floor?"})
print([msg.type for msg in value.messages])''',
    "Repair solve(turns, query). Insert each stored ['human' or 'ai', text] pair between the fixed instruction 'Keep a receipt.' and a final human question. Return the complete sequence as [role, text] pairs.",
    REF+"prompts/chat/MessagesPlaceholder",
    PROMPT + '''def solve(turns, query):
    template = ChatPromptTemplate.from_messages([
        ("system", "Keep a receipt."),
        # TODO: Repair this slot so each earlier speaker keeps their own message.
        ("human", "{turns}"),
        ("human", "{query}"),
    ])
    messages = template.format_messages(turns=turns, query=query)
    return [[message.type, message.content] for message in messages]
''',
    ["How many messages should an empty history add?", "Replace the human message that formats turns with a MessagesPlaceholder.", "Pass history to the placeholder as a list of role/content pairs."],
    HISTORY + '''def solve(turns, query):
    messages = template.format_messages(history=[tuple(row) for row in turns], query=query)
    return [[m.type, m.content] for m in messages]
''',
    [case("First visit", [[], "Copy?"], [["system","Keep a receipt."],["human","Copy?"]], "An empty history should contribute zero messages."),
     case("Visitor repeats the exact wording", [[["human","Blue"],["ai","Blue"]],"Why?"], [["system","Keep a receipt."],["human","Blue"],["ai","Blue"],["human","Why?"]], "Keep both turns and their distinct roles.")],
    PROMPT + '''def solve(turns, query):
    p = ChatPromptTemplate([("system", "Keep a receipt."), ("placeholder", "{old}"), ("human", "{q}")])
    return [[m.type, m.content] for m in p.invoke({"old": list(map(tuple, turns)), "q": query}).messages]
''',
    'def solve(turns, query):\n    return [["system","Keep a receipt."], ["human",str(turns)], ["human",query]]',
    example_explanation="The example puts 'Desk?' from the visitor and 'Pier.' from the assistant into the history slot. The instruction remains first and 'Which floor?' follows the history. Printing the role of each message gives ['system', 'human', 'ai', 'human'].",
    task_steps=[
        "Run the starter once with the two-turn sample. Count the messages and inspect the content of the second one.",
        "Find the TODO inside the template. Replace the human message wrapping the history with a MessagesPlaceholder whose variable name is 'turns'.",
        "Pass the saved role/text pairs into that variable. Keep the fixed instruction and append the current question as the last human message.",
        "Try both an empty history and a human/ai exchange using the same word. The second run should keep both speakers.",
    ],
)

HANDOFF = PROMPT + '''from langchain_core.language_models.fake_chat_models import FakeListChatModel

'''
desk = lesson(
    "conversation-handoff", "Build a desk handoff",
    "Assemble a follow-up request and produce an auditable handoff record.",
    [
        "A handoff lets an evening clerk pick up a visitor's conversation. To investigate a surprising answer later, the clerk needs a receipt of the exact messages sent and the text received. This ties together the prompt and chat-model calls you have already used.",
        "FakeListChatModel is a local test model that replies with text you give it in advance. That makes the receipt reproducible. A blank new question should stop before the desk sends a request.",
    ],
    HANDOFF + '''prompt = ChatPromptTemplate([("system", "Desk South"), ("human", "{question}")])
outgoing = prompt.invoke({"question": "Still open?"})
answer = FakeListChatModel(responses=["Until eight."]).invoke(outgoing)
print(outgoing.messages[0].content, answer.content)''',
    "Write solve(branch, history, query, reply). Strip the new query. Return None for a blank query. Otherwise send 'Desk ' plus the branch as a system message, the complete pair-list history, then the cleaned human query to a FakeListChatModel scripted with reply. Return {'sent': [[role, text], ...], 'answer': response text}.",
    REF+"prompts/chat/ChatPromptTemplate", HANDOFF + '''def solve(branch, history, query, reply):
    # TODO: End a blank request before creating the prompt.
    # TODO: Render the desk instruction, prior speakers and new question.
    # TODO: Invoke the scripted model and return the handoff receipt.
    return None
''',
    ["Plan the blank path before creating a request.", "A history placeholder accepts an empty list on a first request.", "Keep the rendered messages for the sent field and pass the same prompt value to the model."],
    HANDOFF + '''def solve(branch, history, query, reply):
    if not query.strip():
        return None
    p = ChatPromptTemplate([("system", "Desk {branch}"), MessagesPlaceholder("old"), ("human", "{q}")])
    value = p.invoke({"branch": branch, "old": list(map(tuple, history)), "q": query.strip()})
    result = FakeListChatModel(responses=[reply]).invoke(value)
    return {"sent": [[m.type, m.content] for m in value.messages], "answer": result.content}
''',
    [case("Morning shift", ["East",[], " Open? ","Nine"], {"sent":[["system","Desk East"],["human","Open?"]],"answer":"Nine"}, "Check the system prefix, cleaned question and displayed answer."),
     case("New shift with history", ["Pier",[["human","Tides?"],["ai","Low"]]," When?","Noon"], {"sent":[["system","Desk Pier"],["human","Tides?"],["ai","Low"],["human","When?"]],"answer":"Noon"}, "Check which earlier turns reached the evening desk."),
     case("No new question", ["Pier",[],"  ","unused"], None, "Validate the question before sending any messages.")],
    HANDOFF + '''from langchain_core.messages import convert_to_messages
def solve(branch, history, query, reply):
    if query.strip():
        msgs = convert_to_messages([("system", f"Desk {branch}"), *map(tuple, history), ("human", query.strip())])
        model = FakeListChatModel(responses=[reply])
        return dict(sent=[[m.type, m.content] for m in msgs], answer=model.invoke(msgs).content)
''',
    'def solve(branch, history, query, reply):\n    return {"sent": history + [["human", query]], "answer": reply}',
    kind="assignment",
    example_explanation="The instruction is 'Desk South' and the new question is 'Still open?'. The scripted model returns 'Until eight.' for that request. The last line prints the first outgoing message and the reply side by side, so you see 'Desk South Until eight.'.",
    task_steps=[
        "Clean query with strip() and return None when nothing remains.",
        "Build an outgoing prompt with 'Desk ' and the branch in a system message, followed by the saved history and the clean question.",
        "Construct a FakeListChatModel with reply as its one scripted response. Send the rendered prompt and read the returned message's content.",
        "Return a handoff dictionary with 'sent' holding the outgoing role/text pairs and 'answer' holding the returned text. Test an empty history and a follow-up.",
    ],
)

c2 = chapter("messages-and-prompt-templates", "Messages and prompt templates", "Foundations",
    "Produce a reusable follow-up prompt with an inspectable conversation history.", [roles, history, desk], [
    question("history-shape", "A two-turn history appears as a single HumanMessage containing brackets. Which repair restores the conversation?", ["Use MessagesPlaceholder for the list", "Increase response length", "Convert the list to JSON text"], 0, "The placeholder expands each turn. A larger response budget changes generation, and JSON text still occupies one message.", "splice-chat-history"),
    question("literal-input", "A visitor enters '{desk}'. Where should the application put it?", ["In the template source before parsing", "In the variables passed when rendering", "In the system role"], 1, "A rendered value preserves the visitor's braces. Template source treats braces as syntax, and a system role would mislabel the speaker.", "render-two-roles"),
],
    introduction="A visitor asks a desk a question, then comes back to ask a follow-up. You will build the messages that tell the model who is speaking and give it the earlier exchange in the right order.",
)

s3a = lesson("parse-reservation", "Inspect a validated reservation",
    "Extract typed fields from a scripted JSON response.",
    [
        "A booking form needs a room name and a seat count. A model can express those as JSON, a text format for storing named values such as {\"room\":\"Oak\",\"seats\":3}. The application needs to check the values before using them in a calculation.",
        "A schema describes the fields a record must contain and the values each field allows. Pydantic is the Python library enforcing the Reservation schema below. Field(ge=1, le=8) permits counts from one through eight. StrictInt accepts an integer and rejects strings or booleans. LangChain's PydanticOutputParser reads model text and returns a Python Reservation with validated fields.",
    ],
    PARSER + '''result = parser.invoke('{"room":"Oak","seats":3}')
print(type(result).__name__, result.seats + 1)''',
    "Complete solve(raw). For valid JSON matching Reservation, return {'room': ..., 'seats_left': 8 minus the requested seats}. This exercise supplies valid records. Inspect the schema before running boundary inputs.",
    REF+"output_parsers/pydantic/PydanticOutputParser",
    PARSER + '''def solve(raw):
    record = parser.invoke(raw)
    # TODO: Read the validated room and subtract its seat count from capacity.
    return {}
''',
    ["Inspect the Python type of record.", "A validated record exposes named attributes.", "Subtract the requested seat count from the eight-seat capacity."],
    PARSER + 'def solve(raw):\n    record = parser.invoke(raw)\n    return {"room": record.room, "seats_left": 8 - record.seats}\n',
    [case("Small booking", ['{"room":"Birch","seats":2}'], {"room":"Birch","seats_left":6}, "Compare available seats to seats requested."),
     case("Full room", ['{"seats":8,"room":"Ash"}'], {"room":"Ash","seats_left":0}, "Use field names even when JSON keys change order.")],
    PARSER + 'def solve(raw):\n    fields = Reservation.model_validate_json(raw).model_dump()\n    return dict(room=fields["room"], seats_left=8-fields["seats"])\n',
    PARSER + 'def solve(raw):\n    record=parser.parse(raw)\n    return {"room": record.room, "seats_left": record.seats}\n',
    example_explanation="The input names Oak and requests three seats. parser.invoke turns that text into a Reservation. The print statement reads its class name and adds one to record.seats, so it prints 'Reservation 4'. Your exercise uses subtraction to work out how many seats remain.",
    task_steps=[
        "Find the two field names in Reservation and the eight-seat upper limit.",
        "The starter already parses raw and saves the resulting record. Use its room and seats attributes inside solve.",
        "Return a dictionary with 'room' and 'seats_left'. Compute remaining seats as eight minus the number requested.",
        "Check a two-seat booking, then a full room. A full room should report zero available seats.",
    ],
)

s3b = lesson("reject-invalid-records", "Turn parser errors into a retry",
    "Handle invalid model output without shipping partial data.",
    [
        "A model response may arrive incomplete, or it may request twelve seats in a room for eight. Both calls need a new booking attempt. A parser turns text into a value, while validation checks that the value obeys the booking rules. This service requires a complete JSON record before it reserves anything.",
        "The vertical bar joins two processing steps. StrOutputParser extracts the text. RunnableLambda wraps a Python function as a LangChain step, here Reservation.model_validate_json, which checks the entire JSON value and its fields. On a bad record it raises ValidationError. A try/except block can catch that exception and give the caller an ordinary retry signal.",
    ],
    STRICT_RESERVATION + '''try:
    parser.invoke('{"room":"Pier","seats":12}')
except ValidationError:
    print("Ask for a corrected reservation.")''',
    "Write solve(raw) using the supplied schema. Return the two validated fields for a valid reservation. Return None when parsing or schema validation fails.",
    REF+"output_parsers/string/StrOutputParser",
    STRICT_RESERVATION + '''def solve(raw):
    # TODO: Keep this successful return and give invalid input a retry path.
    return parser.invoke(raw).model_dump()
''',
    ["Where does an invalid record leave the normal control flow?", "Catch ValidationError around parser.invoke.", "Return None inside the error handler and the validated fields on success."],
    STRICT_RESERVATION + 'def solve(raw):\n    try:\n        return parser.invoke(raw).model_dump()\n    except ValidationError:\n        return None\n',
    [case("Usable record", ['{"room":"S","seats":1}'], {"room":"S","seats":1}, "Return both validated fields."),
     case("Count as text", ['{"room":"S","seats":"1"}'], None, "The schema declares a strict integer."),
     case("Room missing", ['{"seats":1}'], None, "Reject the whole record when a required field is absent."),
     case("Unparseable sentence", ["seats unknown"], None, "Handle parsing errors at the same retry boundary."),
     case("Truncated JSON record", ['{"room":"Pier","seats":2'], None, "Require a complete value before committing a booking.")],
    STRICT_RESERVATION + '''def solve(raw):
    try:
        value = Reservation.model_validate_json(raw)
    except ValidationError:
        return None
    return dict(room=value.room, seats=value.seats)
''',
    'import json\ndef solve(raw):\n    return json.loads(raw)\n',
    example_explanation="The response names the room 'Pier' and asks for 12 seats. The maximum in Reservation is 8. During parser.invoke the second step raises ValidationError, so control moves to except and prints 'Ask for a corrected reservation.'.",
    task_steps=[
        "Run the starter with a valid record and notice what model_dump() returns.",
        "Put the parser call inside a try block. Keep its validated dictionary as the successful return value.",
        "Add an except ValidationError branch that returns None. Leave the schema's room and seat constraints in place.",
        "Compare a valid count of 1, the text '1', and JSON missing its final brace. Only the first should be accepted.",
    ],
)

s3c = lesson("reservation-intake", "Audit a reservation queue", "Partition a batch of model replies into confirmed requests and targeted retries.",
    [
        "A batch is a collection of requests processed together. The reception desk gives each booking its own ID, so a clerk can follow up on one failed request while the others go through. Keep that ID on both the success and the retry path.",
        "An agent is a program that lets a model request operations. For a new booking, LangChain can advertise the output schema as an operation using ToolStrategy. The local RequestTape model in the example plays back the field values the model would supply. The completed agent state stores the validated booking under structured_response. Your exercise handles an older queue whose replies are already saved as JSON text.",
    ],
    '''from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from pydantic import BaseModel, Field, StrictInt
from blocks.desk_lab import RequestTape

class Reservation(BaseModel):
    room: str = Field(min_length=1)
    seats: StrictInt = Field(ge=1, le=8)

model = RequestTape(steps=[{"name":"Reservation","args":{"room":"Cedar","seats":2}}])
desk = create_agent(model, tools=[], response_format=ToolStrategy(Reservation))
state = desk.invoke({"messages":[("human","Two places in Cedar.")]})
print(state["structured_response"].model_dump())''',
    "Implement solve(rows). Each row is [request_id, raw_model_text]. A valid record has a nonempty string room and a strict integer seats from 1 to 8. Ignore extra fields. Return {'booked': [[id, room, seats], ...], 'retry': [id, ...]}, preserving order within each group. Continue after errors.",
    DOC+"structured-output#response-format", STRICT_RESERVATION + '''def solve(rows):
    booked = []
    retry = []
    # TODO: Validate each raw reply separately and keep its request ID.
    return {"booked": booked, "retry": retry}
''',
    ["Think about what belongs to each request and what belongs to the batch.", "Place the validation boundary inside the iteration.", "Append the original ID on each path, even when another request has identical text."],
    STRICT_RESERVATION + '''def solve(rows):
    booked, retry = [], []
    for request_id, raw in rows:
        try:
            record = parser.invoke(raw)
        except ValidationError:
            retry.append(request_id)
        else:
            booked.append([request_id, record.room, record.seats])
    return {"booked": booked, "retry": retry}
''',
    [case("Invalid record before valid one", [[["a",'{"room":"Elm","seats":0}'],["b",'{"room":"Oak","seats":4}']]], {"booked":[["b","Oak",4]],"retry":["a"]}, "Keep processing after a failed validation."),
     case("Repeated booking at capacity", [[["x",'{"room":"R","seats":8}'],["y",'{"room":"R","seats":8}'],["z",'{"room":"R","seats":true}']]], {"booked":[["x","R",8],["y","R",8]],"retry":["z"]}, "Track request IDs separately and validate strict integer types."),
     case("A transport-truncated reply", [[["t",'{"room":"R","seats":2']]], {"booked":[],"retry":["t"]}, "Reject partial JSON, even when all required fields have appeared."),
     case("No requests", [[]], {"booked":[],"retry":[]}, "Return both empty collections.")],
    STRICT_RESERVATION + '''def solve(rows):
    out = dict(booked=[], retry=[])
    for key, raw in rows:
        try:
            r = Reservation.model_validate_json(raw)
        except ValidationError:
            out["retry"].append(key)
            continue
        out["booked"].append([key, r.room, r.seats])
    return out
''',
    'import json\ndef solve(rows):\n    return {"booked": [[i, json.loads(r)["room"], json.loads(r)["seats"]] for i,r in rows], "retry":[]}\n',
    kind="assignment",
    example_explanation="The request is 'Two places in Cedar.' The local model supplies room='Cedar' and seats=2. ToolStrategy checks them against Reservation. Calling model_dump() on the validated object prints {'room': 'Cedar', 'seats': 2}. The queue in your exercise needs this validation once per saved reply.",
    task_steps=[
        "Create one empty list for confirmed bookings and another for IDs that need a retry.",
        "For each [request_id, raw_model_text], submit the text to the strict Reservation parser.",
        "On success append [request_id, room, seats]. On ValidationError append that request's ID to the retry list, then keep reading.",
        "Return both lists under 'booked' and 'retry'. Test a bad record followed by a good one and confirm that the second is still booked.",
    ],
)
c3 = chapter("structured-output", "Structured output", "Foundations", "Validate a batch of model-produced records and identify exactly which requests need another attempt.", [s3a,s3b,s3c], [
    question("schema-boundary", "The model returns valid JSON with seats set to 12. The room holds eight. What enforces capacity?", ["JSON decoding", "A field constraint checked by the schema", "The JSON key order"], 1, "Decoding checks JSON syntax. A validated range enforces capacity. Reordering keys leaves the same values.", "parse-reservation"),
    question("batch-retry", "The first of eight model outputs is invalid. How does the intake service preserve the seven usable records?", ["Catch the validation error for that row", "Discard everything and repeat", "Replace invalid fields with zero"], 0, "Handling each row preserves separate outcomes. Repeating all requests wastes good results, and inventing a count fabricates a booking.", "reservation-intake"),
],
    introduction="A booking clerk needs a room name and a usable seat count from each model reply. You will turn reply text into checked Python values and keep one bad reservation from holding up an entire queue.",
)

s4a = lesson("read-tool-schema", "Inspect the tool advertisement", "Read the public name, description and required inputs presented to a model.",
    [
        "A tool gives a model a named operation that a Python application can perform, such as calculating postage. Before choosing it, the model needs to know the operation's name, what it does and which arguments it takes.",
        "Putting @tool above a Python function wraps it as a LangChain tool. Its docstring (the opening string inside the function) becomes the description. The annotation sheets: int contributes an integer field to its public argument schema. An application can choose a public name that differs from the Python function's name.",
    ],
    TARIFF + '''print(postage.name, postage.description)
print(postage.args)''',
    "Implement solve(label). Create a tool with advertised name label, description 'Quote a parcel.' and one required integer argument sheets. Return {'name': advertised name, 'type': JSON type of sheets, 'description': tool description}.",
    DOC+"tools#custom-tool-name", TOOL + '''def solve(label):
    @tool(label)
    def quote(sheets: int) -> int:
        """Quote a parcel."""
        return sheets * 5

    # TODO: Read the advertised name, description and JSON type for sheets.
    return {}
''',
    ["Which name is visible outside the Python module?", "Inspect quote.name, quote.description and quote.args.", "Read the type under the sheets property."],
    TOOL + '''def solve(label):
    @tool(label)
    def quote(sheets: int) -> int:
        """Quote a parcel."""
        return sheets * 5
    return {"name": quote.name, "type": quote.args["sheets"]["type"], "description": quote.description}
''',
    [case("Shipping desk", ["parcel_cost"], {"name":"parcel_cost","type":"integer","description":"Quote a parcel."}, "Use the decorator's public name and the JSON schema type."),
     case("Warehouse naming convention", ["warehouse_quote"], {"name":"warehouse_quote","type":"integer","description":"Quote a parcel."}, "Avoid depending on the Python function's original name.")],
    TOOL + '''def solve(label):
    def quote(sheets: int) -> int:
        """Quote a parcel."""
        return sheets
    t = tool(label)(quote)
    prop = t.get_input_schema().model_json_schema()["properties"]["sheets"]
    return dict(name=t.name, type=prop["type"], description=t.description)
''',
    'def solve(label):\n    return dict(name="quote", type="int", description="Quote a parcel.")',
    example_explanation="With @tool on postage, the first print reads the name and the docstring: 'postage Quote postage in cents for a positive sheet count.'. The second prints {'sheets': {'title': 'Sheets', 'type': 'integer'}}. This is the advertised input description; nobody has asked the tool to price a parcel yet.",
    task_steps=[
        "Read the supplied @tool(label) declaration. The grader will supply different values for label.",
        "Inspect quote.name and quote.description to see how the tool appears to a caller.",
        "Find the JSON type in quote.args under 'sheets'. Return that type and the two public text fields using the keys in the brief.",
        "Run the sample with the public name 'parcel_cost', then change the label and see which field changes.",
    ],
)

s4b = lesson("invoke-tool-arguments", "Reject a malformed tool request", "Distinguish an argument-validation error from a legitimate tool result.",
    [
        "A tool call pairs a tool name with arguments, the values supplied when it runs. The print shop wants positive whole sheet counts. A request with a missing count or a text value would give an unreliable price.",
        "Annotated lets you attach extra rules to a Python type. Field(gt=0) means the count must be greater than zero. Adding strict=True tells the validator to refuse a numeric string or a boolean in place of an integer. invoke checks the arguments before it runs the tool's body.",
    ],
    TOOL + '''from typing import Annotated
from pydantic import Field
@tool
def count_pages(sheets: Annotated[int, Field(gt=0)]) -> int:
    """Count front and back pages."""
    return 2 * sheets
print(count_pages.invoke({"sheets": 3}))''',
    "Implement solve(args). A valid sheets argument is a positive strict integer. Return 50 + 5 cents per sheet. Return 'invalid' for a missing or malformed count, including zero, bool and numeric strings. Use a typed tool to enforce the contract.",
    DOC+"tools#advanced-schema-definition", TOOL + '''from typing import Annotated
from pydantic import Field, ValidationError

# TODO: Define the typed postage tool here and calculate its price in cents.

def solve(args):
    # TODO: Invoke postage with args. Translate validation failures into 'invalid'.
    return None
''',
    ["Which inputs should reach the function body?", "Use Field(strict=True, gt=0) on the sheets annotation.", "Convert a Pydantic ValidationError into the caller's retry signal."],
    TOOL + '''from typing import Annotated
from pydantic import Field, ValidationError
@tool
def postage(sheets: Annotated[int, Field(gt=0, strict=True)]) -> int:
    """Quote a parcel."""
    return 50 + 5 * sheets

def solve(args):
    try:
        return postage.invoke(args)
    except ValidationError:
        return "invalid"
''',
    [case("Two sheets", [{"sheets":2}], 60, "Pass named arguments to the tool."),
     case("Missing sheets", [{}], "invalid", "Convert schema errors to the retry signal."),
     case("Zero sheets", [{"sheets":0}], "invalid", "Enforce the positive lower bound."),
     case("Textual count", [{"sheets":"4"}], "invalid", "Declare a strict integer to catch implicit coercion.")],
    TOOL+'''from pydantic import BaseModel, Field, ValidationError
class Parcel(BaseModel):
    sheets: int = Field(gt=0, strict=True)
@tool(args_schema=Parcel)
def stamp(sheets: int) -> int:
    """Quote a parcel."""
    return 5 * sheets + 50
def solve(args):
    try:
        return stamp.invoke(args)
    except ValidationError:
        return "invalid"
''',
    'def solve(args):\n    return 50 + int(args["sheets"])*5',
    example_explanation="The example calls count_pages with sheets set to 3. The value passes the positive-count check, and a double-sided sheet has two pages. The tool returns 2 × 3, so the only output is 6. You will use a different calculation for postage and also reject numeric strings.",
    task_steps=[
        "Define a postage tool with a description and a sheets argument annotated as a strict positive integer.",
        "Make the tool calculate the 50-cent base charge plus five cents per sheet.",
        "In solve, invoke that tool with the caller's args dictionary. Catch ValidationError and return 'invalid' on that path.",
        "Try two sheets, zero sheets and the string '4'. Two sheets should cost 60 cents; both malformed counts should produce the retry label.",
    ],
)

CART = TOOL + '''from typing import Annotated
from pydantic import Field, ValidationError
Count = Annotated[int, Field(strict=True, gt=0)]

@tool
def print_pages(sheets: Count) -> int:
    """Count the pages in a double-sided print job."""
    return 2 * sheets

@tool
def stamp_cost(sheets: Count) -> int:
    """Quote the mailing cost in cents."""
    return 50 + 5 * sheets

'''
s4c = lesson("dispatch-print-tools", "Build a print-shop dispatcher", "Dispatch independent requests to two advertised tools and report recoverable mistakes.",
    [
        "A dispatcher receives requests and chooses which operation should handle each. At a print shop, six sheets could mean twelve printed pages or a mailing price of eighty cents. The requested name determines the unit of the answer.",
        "A tool registry is a dictionary from each advertised name to the tool object. Look up the tool first. An unknown name and bad arguments on a known name are different mistakes, and the clerk needs the correct reason for each.",
    ],
    CART + '''catalog = {tool_.name: tool_ for tool_ in [print_pages, stamp_cost]}
print(catalog["stamp_cost"].invoke({"sheets": 6}))''',
    "Write solve(requests). Each [id, name, args] targets print_pages (2 × sheets) or stamp_cost (50 + 5 × sheets). Expose both as typed tools with descriptions. Sheets must be a positive strict integer. Return [id, result] rows in order. Use 'unknown' for an unregistered name and 'invalid' for malformed arguments on a known tool. Empty input gives [].",
    DOC+"tools#basic-tool-definition",TOOL + '''from typing import Annotated
from pydantic import Field, ValidationError

Count = Annotated[int, Field(strict=True, gt=0)]

# TODO: Define the two described tools using Count for their sheets argument.

def solve(requests):
    results = []
    # TODO: Resolve each tool name, run its argument checks and retain the ID.
    return results
''',
    ["Separate the registry from request-specific validation.", "Use the advertised tool name as the registry key.", "Call the matched tool with its args, catching validation errors for that request."],
    CART + '''def solve(requests):
    catalog = {t.name: t for t in (print_pages, stamp_cost)}
    output = []
    for key, name, args in requests:
        selected = catalog.get(name)
        if selected is None:
            result = "unknown"
        else:
            try:
                result = selected.invoke(args)
            except ValidationError:
                result = "invalid"
        output.append([key, result])
    return output
''',
    [case("Two operations, same input", [[["a","stamp_cost",{"sheets":4}],["b","print_pages",{"sheets":4}]]], [["a",70],["b",8]], "Dispatch by the advertised name."),
     case("Recover and continue", [[["a","print_pages",{"sheets":True}],["b","fax",{}],["c","stamp_cost",{"sheets":1}]]], [["a","invalid"],["b","unknown"],["c",55]], "Distinguish bad parameters from unknown operations and continue the batch."),
     case("No jobs", [[]], [], "Initialize a fresh output collection per batch.")],
    CART + '''def solve(requests):
    def dispatch(name, args):
        for candidate in (stamp_cost, print_pages):
            if candidate.name == name:
                try:
                    return candidate.invoke(args)
                except ValidationError:
                    return "invalid"
        return "unknown"
    return [[key, dispatch(name, args)] for key, name, args in requests]
''',
    'def solve(requests):\n    return [[key, 2 * args.get("sheets", 0)] for key, name, args in requests]',kind="assignment",
    example_explanation="The example registers print_pages and stamp_cost, then asks for stamp_cost with sheets=6. The dictionary selects the postage tool. Its base price is 50 cents and six sheets add 30, so the example prints 80.",
    task_steps=[
        "Implement print_pages and stamp_cost as two named tools. Give each a description and require a strict positive integer called sheets.",
        "Build a dictionary keyed by their public names. For each [id, name, args], look up the requested tool.",
        "Record 'unknown' when there is no matching name. Otherwise invoke the tool and record its result, or 'invalid' if those arguments fail validation.",
        "Return [id, result] for each request in the original order. Pass in one of each kind of request and check that the valid jobs still run.",
    ],
)
c4 = chapter("tools-and-schemas","Tools and schemas","Foundations","Advertise two typed tools, invoke the correct operation and report malformed requests separately.",[s4a,s4b,s4c],[
    question("advertised-name","Which field lets a dispatcher resolve a request after @tool('mail_quote') decorates a function called price?",["The function's source filename","The returned integer","The tool's advertised name"],2,"The model requests mail_quote. The filename and return value do not identify the advertised operation.","read-tool-schema"),
    question("argument-failure","A tool call names stamp_cost correctly but omits sheets. What should the trace record?",["Unknown operation","An argument validation failure","A valid price of zero"],1,"The registry lookup succeeds. Schema validation fails before pricing begins. A zero price would silently accept missing input.","dispatch-print-tools"),
],
    introduction="The print shop wants an assistant that can calculate page counts and postage. You will give Python functions the names, descriptions and input rules a model needs to call them.",
)
