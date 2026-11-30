"""Grounded generation and local streaming failures."""

from ..authoring import case, chapter, lesson, question
from .messages_tools import DOC, REF
from .indexing import DOCUMENT, RANK, RANK_DEMO


RAG = "https://docs.langchain.com/oss/python/deepagents/retrieval#2-step-rag"
CONTEXT = DOCUMENT+'''from langchain_core.prompts import ChatPromptTemplate

prompt = ChatPromptTemplate.from_messages([
    ("system", "Quote only supplied evidence."),
    ("human", "Question: {question}\\nPassages:\\n{context}"),
])

'''
context = lesson("assemble-cited-context","Assemble a cited context","Render the exact passages and source IDs given to a generation step.",
    [
        "A visitor asks 'Hours?'. A model cannot see the desk's filing cabinet. Retrieval means finding relevant passages; generation means producing an answer. Retrieval-augmented generation, shortened to RAG, first finds passages and then gives them to the model as context for its answer.",
        "A citation names the source of a statement. Include a short source ID alongside each passage in the prompt so the model can point to it later. Keeping the question and passages in separate labeled sections also lets you inspect exactly what the model received.",
    ],
    CONTEXT+'''rows = [Document(page_content="Opens at ten.", metadata={"id":"A7"})]
context = "\\n".join(f"[{d.metadata['id']}] {d.page_content}" for d in rows)
print(prompt.format_messages(question="Hours?", context=context)[-1].content)''',
    "Write solve(question, rows). Rows are retrieved [id, text] pairs in relevance order. Return the rendered human message exactly as 'Question: <question>\\nPassages:\\n' followed by one '[id] text' line per passage, joined by newlines, with no extra trailing newline. Preserve the order and literal braces in all values.",
    REF+"prompts/chat/ChatPromptTemplate",CONTEXT + '''def solve(question, rows):
    # TODO: Build one labeled context line per passage and join them in order.
    # TODO: Render prompt and return the human message text.
    return ""
''',
    ["Where can you see the context before making a model call?", "Build the evidence string first and pass it as context.", "Inspect the content of the final rendered message."],
    CONTEXT+'''def solve(question, rows):
    context = "\\n".join(f"[{key}] {text}" for key,text in rows)
    return prompt.format_messages(question=question, context=context)[-1].content
''',
    [case("Ordered passage IDs", ["When?",[["s2","Ten."],["s1","Two."]]], "Question: When?\nPassages:\n[s2] Ten.\n[s1] Two.", "Keep the ranking order and print each source beside its text."),
     case("Question with braces and no passages", ["{price}?",[]],"Question: {price}?\nPassages:\n","Preserve the template header even for empty context.")],
    CONTEXT+'''def solve(question,rows):
    lines = ["[{}] {}".format(*row) for row in rows]
    return prompt.invoke(dict(question=question,context="\\n".join(lines))).messages[-1].content
''',
    'def solve(question,rows):\n    return question + "\\n" + "\\n".join(text for key,text in rows)',
    example_explanation="Source A7 says 'Opens at ten.' For the question 'Hours?', the template renders three lines: 'Question: Hours?', 'Passages:', and '[A7] Opens at ten.'. The values are inserted into the existing template only once, so braces inside a visitor's own question remain literal text.",
    task_steps=[
        "For each retrieved [id, text] pair, build a line starting with the ID in square brackets, then a space and the passage.",
        "Join those lines with newlines, keeping retrieval order.",
        "Fill the supplied prompt with the question and the joined context. Return the content of its final human message.",
        "Try an empty set of passages. The two-line question-and-passages header should still be present.",
    ],
)

GROUNDED = '''from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableLambda
from pydantic import BaseModel, Field, ValidationError

class Claim(BaseModel):
    source: str
    quote: str = Field(min_length=1)

parser = StrOutputParser() | RunnableLambda(Claim.model_validate_json)

'''
VERIFY = GROUNDED+'''def solve(rows, raw):
    try:
        claim = parser.invoke(raw)
    except ValidationError:
        return None
    passages = dict(rows)
    if claim.quote.strip() and claim.source in passages and claim.quote in passages[claim.source]:
        return [claim.source, claim.quote]
    return None
'''
claims = lesson("verify-grounded-claim","Validate a model's citation","Identify a fabricated quotation even when the cited source exists.",
    [
        "A model can cite a real page while quoting words that occur only on another page. A grounded claim is one supported by the evidence actually supplied. Here the desk's rule is narrow and testable: the claimed words must appear together in the passage the model names.",
        "The Claim schema checks for two text fields, source and quote. After parsing the JSON reply, the application still has to compare that quote to the cited text. An exact match verifies the wording and its origin. A person evaluating the answer can then ask whether the quote addresses the question.",
    ],
    GROUNDED+'''raw = '{"source":"s1","quote":"three nights"}'
claim = parser.invoke(raw)
print(claim.source, claim.quote in "Loans last three nights.")''',
    "Implement solve(rows, raw). Parse raw as a Claim with string fields source and quote. Accept only nonblank quotes that occur verbatim in the named retrieved passage. Return [source, quote] on success and None otherwise. Input passage IDs are unique.",
    REF+"output_parsers/string/StrOutputParser",GROUNDED + '''def solve(rows, raw):
    # TODO: Read a complete Claim or return None when parsing fails.
    # TODO: Check the original quote inside the named passage before accepting it.
    return None
''',
    ["Does a valid source automatically support this wording?", "Retrieve text by the cited ID before testing substring membership.", "Handle unparseable output and empty or whitespace-only quotations."],VERIFY,
    [case("Supported quotation", [[["s","Ink is free."]],'{"source":"s","quote":"is free"}'], ["s","is free"], "Compare the literal quotation to the text of its cited source."),
     case("Quote from the other passage", [[["s","Closed"],["t","Open"]],'{"source":"s","quote":"Open"}'], None,"Locate the quote inside the cited passage."),
     case("Whitespace quote", [[["s","Ink is free."]],'{"source":"s","quote":" "}'], None,"Reject whitespace-only quotations."),
     case("Unstructured output", [[],"Maybe!"], None,"Reject unparseable claims before checking evidence."),
     case("Truncated claim", [[["s","Ink"]],'{"source":"s","quote":"Ink"'], None,"Require a complete JSON response before releasing a quotation.")],
    GROUNDED+'''def solve(rows,raw):
    try:
        c = Claim.model_validate_json(raw)
    except ValidationError:
        return None
    return next(([key,c.quote] for key,text in rows if key==c.source and c.quote.strip() and c.quote in text),None)
''',
    'import json\ndef solve(rows,raw):\n    c=json.loads(raw)\n    return [c["source"],c["quote"]] if c["source"] in dict(rows) else None',
    example_explanation="The reply names source 's1' and quotes 'three nights'. Claim validates the fields, then Python checks whether the quoted words appear in 'Loans last three nights.'. The line prints 's1 True'. Substituting 'four nights' would change the second value to False even though the source ID stayed the same.",
    task_steps=[
        "Parse raw with the supplied Claim parser. Return None when a ValidationError signals invalid or incomplete JSON.",
        "Find the text of the passage identified by claim.source among the retrieved rows. An unknown source cannot support a claim.",
        "Check that the original quote contains some non-whitespace text and is an exact substring of that single passage.",
        "Return [source, quote] for a verified claim and None otherwise. Try moving the same quote to another cited source.",
    ],
)
PIPE = RANK + CONTEXT + GROUNDED
AUDIT = PIPE+'''def solve(rows, vocab, query, limit, raw):
    matches = ranked(rows, vocab, query)[:limit]
    ids = [key for score, key in matches]
    if not ids:
        return {"retrieved": [], "status":"no_evidence", "answer":None}
    texts = dict(rows)
    context = "\\n".join(f"[{key}] {texts[key]}" for key in ids)
    chain = prompt | FakeListChatModel(responses=[raw]) | parser
    try:
        claim = chain.invoke({"question":query, "context":context})
    except ValidationError:
        claim = None
    if claim and claim.source in ids and claim.quote.strip() and claim.quote in texts[claim.source]:
        return {"retrieved":ids, "status":"answered", "answer":[claim.source, claim.quote]}
    return {"retrieved":ids, "status":"unsupported", "answer":None}
'''
rag = lesson("diagnose-document-answer","Diagnose a document answer","Build a two-step RAG pipeline whose output distinguishes a retrieval miss from unsupported generation.",
    [
        "A wrong answer can arise in two places. The search step might miss the page holding the answer, or the model might receive the right page and still invent a quotation. Recording the retrieved IDs lets a support engineer distinguish the two problems.",
        "A chain connects the steps in order. Here the prompt prepares a question with its passages, the local model returns a supplied draft, and the parser checks the draft's shape. The last decision belongs to your application: it verifies the model's quote before releasing the answer.",
    ],
    CONTEXT+GROUNDED+'''chain = prompt | FakeListChatModel(responses=['{"source":"m","quote":"six"}']) | parser
print(chain.invoke({"question":"Deposit?", "context":"[m] Deposit is six."}).model_dump())''',
    "Write solve(rows, vocab, query, limit, raw). Use the positive cosine ranking and ID tie-break from chapter 8. Retrieve up to limit IDs and return {'retrieved': ids, 'status': status, 'answer': answer}. No hits gives no_evidence and None. Otherwise render their passages and invoke a model scripted with raw. A valid exact nonblank quote in its cited retrieved source gives answered and [source, quote]. Bad output gives unsupported and None.",
    RAG,PIPE + '''def solve(rows, vocab, query, limit, raw):
    # TODO: Select the ranked candidate IDs and handle the no-evidence path.
    # TODO: Render the selected passages, replay raw, and validate the claim.
    # TODO: Return the retrieved IDs as well as the decision and answer.
    return {}
''',
    ["Record the retrieval boundary even when the pipeline must abstain.", "Use the parser after the local chat model and catch its typed failure.", "Check the source against the retrieved IDs and the quotation against that exact passage."],AUDIT,
    [case("Retrieved source supports a direct quote", [[["s","map west"],["t","gate east"]],["map","gate"],"map",1,'{"source":"s","quote":"west"}'], {"retrieved":["s"],"status":"answered","answer":["s","west"]}, "Expose the source that actually supplied the quotation."),
     case("Cites a page withheld by retrieval", [[["s","map west"],["t","gate east"]],["map","gate"],"map",1,'{"source":"t","quote":"east"}'], {"retrieved":["s"],"status":"unsupported","answer":None}, "Validate against the retrieved subset."),
     case("Unsupported question", [[["s","map west"]],["map"],"deposit",2,'{"source":"s","quote":"west"}'], {"retrieved":[],"status":"no_evidence","answer":None}, "Stop before generation when retrieval supplies no evidence."),
     case("Unparseable generation", [[["d","deposit ten"]],["deposit"],"deposit",1,"ten"], {"retrieved":["d"],"status":"unsupported","answer":None}, "Report generation failure separately from an empty retrieval.")],
    RANK+VERIFY.replace('def solve(rows, raw):','def verify(rows, raw):')+'''def solve(rows,vocab,query,limit,raw):
    ids = [i for _,i in ranked(rows,vocab,query)[:limit]]
    selected = [(i,dict(rows)[i]) for i in ids]
    result = verify(selected,raw) if selected else None
    status = "answered" if result else ("unsupported" if ids else "no_evidence")
    return dict(retrieved=ids, status=status, answer=result)
''',
    'import json\ndef solve(rows,vocab,query,limit,raw):\n    c=json.loads(raw)\n    return {"retrieved":[c["source"]],"status":"answered","answer":[c["source"],c["quote"]]}',kind="assignment",
    example_explanation="The context '[m] Deposit is six.' goes into a prompt with 'Deposit?'. The local model replays the agreed reply, and the parser turns that reply into a Claim. Printing its dictionary gives {'source': 'm', 'quote': 'six'}. Your exercise additionally checks that this quote is supported by source m.",
    task_steps=[
        "Rank the candidate passages for query using the chapter 8 ranking and take up to limit IDs.",
        "If no passages survived, return an empty retrieved list with status 'no_evidence' and answer None.",
        "For a nonempty list, build context from just those passages. Connect the prompt, a FakeListChatModel using raw and the Claim parser, then invoke the chain.",
        "Check the cited ID and quote against the retrieved subset. Record 'answered' with [source, quote] on success, or 'unsupported' with None after a parse or evidence failure.",
    ],
)
c9 = chapter("retrieval-augmented-generation","Retrieval-augmented generation","Intermediate","Diagnose whether absent passages or an unsupported model claim caused an answer failure.",[context,claims,rag],[
    question("retrieve-or-generate","The cited page exists in storage but was outside this request's top two. How should a citation to that page be classified?",["Grounded because the page exists","Unsupported by this run's context","A tool timeout"],1,"Evidence for a generation step is what reached that request. A page elsewhere does not support the observed run, and no timeout occurred.","diagnose-document-answer"),
    question("same-quote","The right quote appears in passage B but the model cites passage A. Which validation exposes the error?",["Checking that both IDs exist","Searching the combined text for the quote","Searching the text of the cited passage for the quote"],2,"ID existence and corpus-wide matching can both succeed. Checking the cited source couples evidence and attribution.","verify-grounded-claim"),
],
    introduction="A visitor wants an answer and the handbook passage supporting it. You will supply source passages to a model, check its quotation and identify where a wrong answer originated.",
)

TAPE = '''from langchain_core.messages import AIMessageChunk
from langchain_core.runnables import RunnableGenerator

def local_stream(parts):
    def generate(inputs):
        for request in inputs:
            for piece in parts:
                if piece is None:
                    raise TimeoutError("fixture interrupted")
                yield AIMessageChunk(content=piece)
    return RunnableGenerator(generate)

'''
STREAM = REF+"runnables/base/Runnable/stream"
chunks = lesson("render-text-deltas","Render incremental text","Distinguish a text delta from the complete accumulated message.",
    [
        "A chat window can show a reply while the model is still writing it. Streaming delivers the reply a piece at a time. A delta is just the new piece; a display frame is everything the visitor can see after adding that piece.",
        "A LangChain AIMessageChunk carries one of these pieces. The local_stream helper uses RunnableGenerator to produce a sequence of chunks you can loop over. An empty piece adds nothing, but a piece containing only a space can be the separator between two words.",
    ],
    TAPE+'''text = ""
for chunk in local_stream(["Co", "at", " ", "9"]).stream("start"):
    text += chunk.content
    print(repr(text))''',
    "Write solve(parts). Iterate the local text stream and return the cumulative display after each nonempty chunk. Ignore '' and preserve a space-only or punctuation-only delta. No failures occur in this exercise.",
    REF+"messages/ai/AIMessageChunk",TAPE + '''def solve(parts):
    text = ""
    frames = []
    # TODO: Accumulate the nonempty content of each chunk into text.
    # TODO: Save the full visible text after each accepted chunk.
    return frames
''',
    ["Does every chunk contain a complete answer?", "Append chunk.content to a buffer without stripping it.", "Capture a frame only after a nonempty delta."],
    TAPE+'''def solve(parts):
    frames = []
    text = ""
    for chunk in local_stream(parts).stream("start"):
        if chunk.content:
            text += chunk.content
            frames.append(text)
    return frames
''',[case("Space is visible text", [["Tea",""," ","at"," 5"]], ["Tea","Tea ","Tea at","Tea at 5"], "Preserve whitespace as a legitimate text delta."),
     case("No visible content", [["",""]], [], "Skip empty chunks without inventing frames.")],
    TAPE+'''from itertools import accumulate
def solve(parts):
    return list(accumulate(chunk.content for chunk in local_stream(parts).stream("start") if chunk.content))
''','def solve(parts):\n    return [p.strip() for p in parts if p.strip()]',
    example_explanation="The tape supplies 'Co', 'at', one space and '9'. Each chunk is appended to the same string. In order the four printed lines are 'Co', 'Coat', 'Coat ' and 'Coat 9', including the visible quotation marks from repr(). They make the trailing space in the third frame easy to spot.",
    task_steps=[
        "Start with an empty text buffer and an empty frames list.",
        "Loop over local_stream(parts).stream('start'). Read the text in each chunk's content field.",
        "When the content is nonempty, append it verbatim to the buffer and save that entire buffer as the next frame.",
        "Try a tape containing '', a single space and a final word. Check both the intermediate frames and the completed phrase.",
    ],
)

FAIL = TAPE+'''def solve(parts):
    text = ""
    try:
        for chunk in local_stream(parts).stream("read"):
            text += chunk.content
    except TimeoutError:
        return ["interrupted" if text else "unavailable", text]
    return ["complete", text]
'''
interrupt = lesson("locate-stream-failure","Detect a mid-stream timeout","Preserve emitted text and identify the phase in which a stream failed.",
    [
        "Sometimes a model connection stops responding while a visitor is reading. A timeout means the program gave up waiting. If the visitor has seen nothing, the application can try again. If it has already displayed 'At ', it needs to preserve that partial answer.",
        "A call to stream() returns an iterator, an object that produces the next item when the loop asks for it. An error can therefore occur while the loop is running, even after several successful chunks. In the local tape, None deliberately triggers a TimeoutError.",
    ],
    TAPE+'''try:
    for piece in local_stream(["At ",None]).stream("start"):
        print("display", repr(piece.content))
except TimeoutError:
    print("interrupted")''',
    "Write solve(parts). None raises TimeoutError during iteration. On normal exhaustion return ['complete', full_text]. If a timeout arrives before any nonempty content return ['unavailable', '']. After visible output return ['interrupted', accumulated_text]. Ignore entries after the timeout.",
    STREAM,TAPE + '''def solve(parts):
    stream = local_stream(parts).stream("read")
    text = ""
    # TODO: Protect the loop that consumes stream and keep its visible prefix.
    # TODO: Return complete, interrupted or unavailable with the matching text.
    return ["complete", text]
''',
    ["When does an iterator perform the work?", "Put the for-loop inside the try block.", "Use the accumulated visible text to classify an interruption."],FAIL,
    [case("Early failure after empty delta", [["",None,"late"]], ["unavailable",""], "An empty chunk is not visible output."),
     case("Failure after prefix", [["By ",None,"ten"]], ["interrupted","By "], "Retain the exact prefix and stop consuming on error."),
     case("Successful empty stream", [[]], ["complete",""], "Iterator exhaustion is successful even without any text.")],
    TAPE+'''def solve(parts):
    seen = []
    try:
        seen.extend(c.content for c in local_stream(parts).stream("read") if c.content)
    except TimeoutError:
        return ["interrupted" if seen else "unavailable", "".join(seen)]
    return ["complete","".join(seen)]
''','def solve(parts):\n    return ["complete","".join(p for p in parts if p)]',
    example_explanation="The first chunk of ['At ', None] is displayed immediately, so the first printed line is \"display 'At '\". Requesting the next chunk raises TimeoutError. The except block prints 'interrupted'. The prefix was already visible when the error occurred.",
    task_steps=[
        "Create an empty buffer for text already displayed.",
        "Put the loop that consumes stream inside try and add each chunk's content to the buffer.",
        "If TimeoutError occurs, return 'unavailable' and '' when the buffer is empty, or 'interrupted' and the exact prefix otherwise.",
        "When the iterator ends normally, return 'complete' and the full buffer. Compare an empty successful tape to a tape that starts with None.",
    ],
)

RETRY = FAIL.replace('def solve(parts):','def consume(parts):')+'''def solve(source, primary, backup):
    if source is None:
        return {"status":"no_evidence", "provider":None, "text":"", "source":None}
    status, text = consume(primary)
    provider = "primary"
    if status == "unavailable":
        status, text = consume(backup)
        provider = "backup"
    return {"status":status, "provider":provider, "text":text, "source":source}
'''
recover = lesson("stream-document-recovery","Recover a streaming document answer","Preserve source attribution and avoid replaying a partially displayed answer.",
    [
        "The desk has a primary provider, its usual source of model responses, and a backup provider it can call if the first one fails. Switching to the backup before a visitor sees any text is called failover. Switching after a partial answer could duplicate the opening words or join two different answers.",
        "First check that retrieval found a source passage. Then track who produced the visible answer and whether it finished. This gives the desk enough information to show a completed answer, preserve a partial one or report that neither provider was available.",
    ],
    TAPE+'''def first_token(parts):
    return next((c.content for c in local_stream(parts).stream("probe") if c.content), "")
try:
    print(first_token([None]))
except TimeoutError:
    print("backup:", first_token(["Ready."]))''',
    "Write solve(source, primary, backup). Return {'source': source, 'provider': name, 'status': status, 'text': visible_text}. With source None return provider None, no_evidence and ''. Otherwise stream primary. On timeout before visible text, switch to backup once. The active provider is 'primary' or 'backup'. A late timeout gives interrupted and its prefix. Both early failures give unavailable and ''. Normal exhaustion, including an empty stream, gives complete.",
    REF+"runnables/base/Runnable/with_fallbacks",TAPE + '''def solve(source, primary, backup):
    # TODO: Return the no-evidence decision when no source was retrieved.
    # TODO: Consume the primary tape and classify any timeout by visible output.
    # TODO: Try the backup only on an early timeout; retain attribution and status.
    return {}
''',
    ["Should a missing passage start either model?", "Factor consumption into a routine that distinguishes empty success from early timeout.", "Switch only on unavailable, then record the provider actually displayed."],RETRY,
    [case("Backup after early timeout", ["desk",["",None],["Gate"," 7"]], {"source":"desk","provider":"backup","status":"complete","text":"Gate 7"}, "Use the backup only after a failed empty prefix."),
     case("Interrupted primary", ["map",["Gate",None],["Gate"," 8"]], {"source":"map","provider":"primary","status":"interrupted","text":"Gate"}, "Preserve the visible prefix without starting another reply."),
     case("Both providers unavailable", ["p",[None],[None]], {"source":"p","provider":"backup","status":"unavailable","text":""}, "Bound failover to one backup attempt."),
     case("Successful empty primary", ["p",[],["late"]], {"source":"p","provider":"primary","status":"complete","text":""}, "Fail over on timeout rather than on an empty successful answer."),
     case("Retrieval had no passage", [None,["A"],["B"]], {"source":None,"provider":None,"status":"no_evidence","text":""}, "Abstain before streaming.")],
    TAPE+'''def solve(source,primary,backup):
    result = dict(source=source,provider=None,status="no_evidence",text="")
    if source is None:
        return result
    for name, tape in [("primary",primary),("backup",backup)]:
        result["provider"] = name
        try:
            for chunk in local_stream(tape).stream("answer"):
                result["text"] += chunk.content
        except TimeoutError:
            result["status"] = "interrupted" if result["text"] else "unavailable"
            if result["text"]: break
        else:
            result["status"] = "complete"
            break
    return result
''',
    'def solve(source,primary,backup):\n    return dict(source=source,provider="backup",status="complete",text="".join(x for x in backup if x))',kind="assignment",
    example_explanation="In the example, the first provider's tape starts with None, so it raises TimeoutError before a word appears. The handler reads the backup tape ['Ready.'] and prints 'backup: Ready.'. Your exercise also has to distinguish an early timeout from normal completion with an empty answer.",
    task_steps=[
        "Handle source=None first. Return 'no_evidence', empty text and no provider before opening a stream.",
        "Consume primary and classify its status using the preceding lesson's rules. Preserve source and the exact visible text.",
        "Try backup once only if primary timed out before displaying text. Keep a late primary prefix and its 'interrupted' status.",
        "Return the provider that handled the final attempt, its status, the source and the text. Check a late primary timeout and an early timeout from both providers.",
    ],
)
review10 = [
    question("block2-threads","Two new visitors have the same display name. Which identifier belongs in configurable.thread_id?",["The shared display name","A distinct conversation identifier","The model's name"],1,"Thread IDs select persisted conversations. Display names can collide, and a model serves many conversations.","inspect-two-threads"),
    question("block2-offset","A citation selects text four characters late after ingestion trimmed leading spaces. Which coordinate is your splitter reporting?",["Offset within the trimmed input page","Offset within the PDF bytes","Absolute position in every file combined"],0,"The splitter receives trimmed text, so offsets are relative to that text. It has neither original PDF byte positions nor a global file coordinate.","build-passage-manifest"),
    question("block2-new-term","A new topic has zero-vector queries under the old local vocabulary. Which comparison can demonstrate the repair?",["Print only a confident model answer","Reorder the labels","Evaluate both vocabularies on old and new labeled questions"],2,"A fixed labeled workload shows the new coverage and possible regressions. Answer confidence and label order do not show which source ranked first.","compare-retrieval-policies"),
    question("block2-grounding","The correct passage reached the prompt. The answer's quote does not occur in it. Which stage needs investigation?",["File discovery","Generation and citation validation","Thread-ID assignment"],1,"Retrieval delivered the evidence. Compare the model claim to that evidence and inspect the validation decision. File discovery and thread selection do not explain this trace.","diagnose-document-answer"),
    question("block2-failover","A stream has displayed 'Deposit is ' and then times out. Under the desk policy, what can the client report?",["Interrupted with that exact prefix","Complete after silently changing provider","Unavailable with an empty display"],0,"Visible output commits the display to this attempt. A provider switch could produce an incompatible continuation, and discarding the prefix misstates what the reader saw.","stream-document-recovery"),
]
c10 = chapter("streaming-and-failure-handling","Streaming and failure handling","Intermediate","Recover an early provider failure and preserve an interrupted document answer without duplicating its prefix.",[chunks,interrupt,recover],[
    question("space-token","A stream contains ['All',' ','clear']. Why must the consumer preserve the middle delta?",["It marks a tool call","It is ordinary visible text","It always terminates a stream"],1,"Discarding whitespace would join two words. A space carries no automatic tool-call or termination meaning.","render-text-deltas"),
    question("late-timeout","A try block only surrounds iterator construction. Why might the timeout bypass it?",["Exceptions cannot occur during streaming","A timeout always happens before tokenization","The iterator raises when the for-loop advances it"],2,"A lazy stream performs work as it is consumed. Put the iteration in the exception boundary so a late error reaches the handler.","locate-stream-failure"),
],review=review10,
    introduction="The desk wants visitors to see a reply as it arrives, even on a slow connection. You will build that display one piece at a time and decide what to show when a provider stops responding halfway through.",
)
