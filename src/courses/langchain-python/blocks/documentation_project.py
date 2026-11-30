"""A complete two-release documentation assistant built from an empty editor."""

from ..authoring import case, lesson
from .grounded_answers import CONTEXT, GROUNDED, RAG
from .indexing import RANK
from .messages_tools import DOC


MANUAL = [
    ["map", 1, "map-1", "Map pickup is at Pier A."],
    ["fare", 1, "fare-1", "Fare refunds take five days."],
]
PROBES = [
    ["refunds?", '{"source":"fare-1","quote":"five days"}'],
    ["lost umbrella", '{"source":"map-1","quote":"Pier A"}'],
    ["map", '{"source":"fare-1","quote":"five days"}'],
]
VOCAB = ["map", "fare", "refunds"]


def receipt(candidates, decision, answer=None):
    return {"candidates": candidates, "decision": decision, "answer": answer}


FIRST = [
    case("Cited answer, retrieval miss and fabricated attribution",
         [MANUAL, VOCAB, PROBES],
         [receipt(["fare-1"], "publish", ["fare-1","five days"]),
          receipt([], "no_match"), receipt(["map-1"], "reject")],
         "Inspect each ranked candidate list before deciding whether the draft can be published."),
    case("Tie for three passages, two slots and a literal quotation",
         [[["c",1,"c","Gate Rose"],["b",1,"b","Gate Blue"],["a",1,"a","Gate Red"]], ["gate"],
          [["gate",'{"source":"c","quote":"Rose"}'], ["gate",'{"source":"b","quote":"Blue"}']]],
         [receipt(["a","b"],"reject"), receipt(["a","b"],"publish",["b","Blue"])],
         "Break equal scores by ID, then validate against the two selected sources."),
    case("Malformed draft and whitespace quote",
         [MANUAL, VOCAB, [["map","Pier A"],["fare",'{"source":"fare-1","quote":" "}'],["fare",'{"source":"fare-1","quote":"five days"']]],
         [receipt(["map-1"],"reject"),receipt(["fare-1"],"reject"),receipt(["fare-1"],"reject")],
         "Route incomplete JSON and blank quotations to review."),
    case("New collection with no indexed documents",
         [[], ["fees"], [["fees",'{"source":"f","quote":"two"}']]], [receipt([], "no_match")],
         "Represent a query without evidence and keep its audit row."),
    case("Quiet shift", [MANUAL,VOCAB,[]], [], "Create one decision per request."),
]
CONTRACT = (
    "Implement solve(manual, vocabulary, requests). Manual rows are [family, version_integer, unique_source_id, text]. "
    "Requests are [question, raw_scripted_model_reply]. For each question retrieve the two highest positive "
    "cosine-similarity passages using the bundled blocks.desk_lab.WordAxes (whole-word frequency, case-insensitive). "
    "Order by descending score rounded to eight decimals and then ascending source ID. Use both IDs as the generation context. "
    "Return one dict per request in order, with keys candidates (ranked IDs), decision and answer. "
    "No matches gives 'no_match' and None. Otherwise replay the supplied reply, a JSON object with string fields "
    "source and quote. Publish only an exact, nonblank quotation in the named candidate passage, returning decision 'publish' "
    "and answer [source, quote]. All other drafts return 'reject' and None."
)
RUBRIC = [
    "Functional correctness · The automated checks compare the candidate IDs, decision and exact answer separately for positive, unanswerable and unsupported cases.",
    "Diagnosis and recovery · In your notebook, describe one failing request, the first discrepant intermediate value and a regression input with its expected decision. Run it against both drafts.",
    "Design judgment · Compare two retrieval or citation policies on the same examples. Name a cost and a condition that would change your choice. For example, a third candidate can recover one citation while admitting a stale source.",
    "Transfer · Preserve a first-release draft. After the revision, rerun the original acceptance cases and a conflicting-version case. Record which candidate list changed and why.",
]
HELPERS = RANK+CONTEXT+GROUNDED+'''def answer_requests(rows, vocabulary, requests):
    output = []
    texts = dict(rows)
    for query, raw in requests:
        candidates = [key for _, key in ranked(rows, vocabulary, query)[:2]]
        row = {"candidates":candidates, "decision":"no_match", "answer":None}
        if candidates:
            row["decision"] = "reject"
            context = "\\n".join(f"[{k}] {texts[k]}" for k in candidates)
            chain = prompt | FakeListChatModel(responses=[raw]) | parser
            try:
                claim = chain.invoke({"question":query, "context":context})
            except ValidationError:
                claim = None
            if claim and claim.source in candidates and claim.quote.strip() and claim.quote in texts[claim.source]:
                row.update(decision="publish", answer=[claim.source,claim.quote])
        output.append(row)
    return output

'''
ALT = RANK + '''from pydantic import BaseModel, ValidationError
class Citation(BaseModel):
    source: str
    quote: str

def one(rows, vocab, request):
    query, raw = request
    hits = [key for _,key in ranked(rows,vocab,query)[:2]]
    out = dict(candidates=hits, decision="no_match", answer=None)
    if not hits:
        return out
    out["decision"] = "reject"
    try:
        claim = Citation.model_validate_json(raw)
    except ValidationError:
        return out
    evidence = {key:text for key,text in rows if key in hits}
    if claim.quote.strip() and claim.source in evidence and claim.quote in evidence[claim.source]:
        out.update(decision="publish", answer=[claim.source,claim.quote])
    return out

'''
FIRST_SOL = HELPERS+'''def solve(manual,vocabulary,requests):
    rows = [(key,text) for family,version,key,text in manual]
    return answer_requests(rows,vocabulary,requests)
'''
FIRST_ALT = ALT+'''def solve(manual,vocabulary,requests):
    rows = [r[2:] for r in manual]
    return [one(rows,vocabulary,request) for request in requests]
'''
first_release = lesson(
    "documentation-assistant", "Project · Build a documentation assistant",
    "Ship an extractive handbook assistant with a reproducible retrieval and citation audit trail.",
    [
        "At the ferry office, a visitor asks where they can pick up a map. A helpful answer quotes the handbook; a support clerk reviewing it also needs to know which passages the search actually selected. That record of the search and publication decision is an audit trail.",
        "Build an extractive documentation assistant, one that answers using exact words from a source. A source ID identifies a single passage. A family groups editions of the same handbook entry, and a version number tells them apart. For the first release each family supplies one edition.",
        "A request contains a real question and a scripted model reply. The script makes the generation step reproducible offline. Your program owns the search, the evidence supplied to the model, and the decision to publish or reject its quote. You can choose how to divide those jobs into Python functions.",
    ],
    RANK+'''archive = [["dock","Map on the bulletin board."], ["fee","Fare is eight."]]
print(ranked(archive, ["map","fare"], "fare"))''',
    CONTRACT, RAG, "",
    ["Design your result shape before selecting the model interface. Which decision has no provider reply?",
     "Keep the two candidate IDs, not just one display string. Render their texts into a prompt and replay the supplied reply.",
     "Check that the cited source occurs in the candidates and that the exact quote occurs in that source. Keep a record for every request."],
    FIRST_SOL,FIRST,FIRST_ALT,
    '''import json
def solve(manual,vocabulary,requests):
    rows = []
    for query,raw in requests:
        value = json.loads(raw)
        rows.append(dict(candidates=[value["source"]],decision="publish",answer=[value["source"],value["quote"]]))
    return rows
''',kind="project",rubric=RUBRIC,
    example_explanation="The worked search has two passages. For query 'fare', WordAxes assigns the fare passage the same vector direction as the query, while the map passage shares no known term. The example prints [(1.0, 'fee')]. In a complete assistant this ID would also lead to the exact text against which to check the model's quotation.",
    task_steps=[
        "In the empty editor, define solve(manual, vocabulary, requests). Sketch one result dictionary containing the candidate IDs, publication decision and answer.",
        "Build a searchable collection from the source IDs and text. Reuse the positive cosine ranking from chapter 8, including its ID tie-break, and select up to two passages for each question.",
        "Make 'no_match' a complete decision when retrieval returns nothing. Otherwise give the selected passages to a local chat pipeline and replay the supplied reply.",
        "Check the quote's fields and its exact source text. Record 'publish' with [source, quote] or 'reject' with None. Keep one audit dictionary per request in its original order.",
        "Test one answerable question, a vocabulary miss and a quote from a source outside the selected passages. In the notebook, record which evidence distinguishes these outcomes.",
    ],
    editor_placeholder="# TODO: Define solve(manual, vocabulary, requests) and build the first handbook assistant.",
)

CHANGED = [
    case("A superseded notice contradicts a newer edition",
         [[["fare",1,"old","Refunds take five days."],["fare",3,"new","Refunds take two days."]],
          ["refunds"],[["refunds",'{"source":"old","quote":"five days"}'],["refunds",'{"source":"new","quote":"two days"}']]],
         [receipt(["new"],"reject"),receipt(["new"],"publish",["new","two days"])],
         "Exclude the superseded family edition before ranking or validating quotes."),
    case("Newest edition no longer mentions the query", [[["fare",4,"open","Ask a clerk."],["fare",2,"past","Refunds in cash."]], ["refunds"], [["refunds",'{"source":"past","quote":"cash"}']]],
         [receipt([],"no_match")], "Choose the active edition across all rows in the family before searching."),
    case("Independent family remains current", [[["map",8,"m","Map board."],["fare",2,"f","Fare cash."],["map",1,"old","Map post."]],["fare"],[["fare",'{"source":"f","quote":"cash"}']]],
         [receipt(["f"],"publish",["f","cash"])], "Compute the maximum version separately per family."),
]
revision = lesson(
    "documentation-assistant-revision","Change request · Superseded handbook editions",
    "Keep historical source files while publishing quotations only from each family's current edition.",
    [
        "The ferry office now needs to retain a history of every rule. An old fare page promises refunds in five days; the current one promises two. Both can match the same search words. The assistant should show what today's handbook says.",
        "An active edition is the row with the greatest version number within its family. Determine the active collection before running a search, including when the latest edition no longer mentions the topic. Keep the original release available so you can compare its candidate IDs with those of this revision.",
    ],
    '''from langchain_core.documents import Document
notices = [
    Document(page_content="Use desk 2.", metadata={"family":"hours","version":4}),
    Document(page_content="Use desk 1.", metadata={"family":"hours","version":1}),
]
latest = max(notices, key=lambda d: d.metadata["version"])
print(latest.page_content)''',
    CONTRACT+" Before retrieval, choose the highest version in each family across the entire manual. Search and cite only those active documents. Original one-edition cases retain their answers.",
    DOC+"knowledge-base#create-documents","",
    ["Which step should define the searchable collection?", "Build a family-to-latest-record mapping before processing questions.", "Run the old version and new version on the case where the newest document no longer contains the query term."],
    HELPERS+'''def solve(manual,vocabulary,requests):
    active = {}
    for family,version,key,text in manual:
        if family not in active or version > active[family][0]:
            active[family] = (version,key,text)
    rows = [(key,text) for version,key,text in active.values()]
    return answer_requests(rows,vocabulary,requests)
''', [*CHANGED,*FIRST],
    ALT+'''def solve(manual,vocabulary,requests):
    by_family = {}
    for family, _, key, text in sorted(manual,key=lambda r:r[1]):
        by_family[family] = (key,text)
    return [one(list(by_family.values()),vocabulary,r) for r in requests]
''',FIRST_SOL,kind="revision",rubric=RUBRIC,
    example_explanation="The example loads version 4 ('Use desk 2.') and version 1 ('Use desk 1.') of the same notice. Python's max compares the version stored in each Document's metadata. It picks version 4 even though it occurs first in the list, and prints 'Use desk 2.'.",
    task_steps=[
        "Open the separate revision workspace. Recall or copy the parts of the first release you intend to reuse and keep its saved draft for comparison.",
        "Group the full manual by family and choose the greatest numeric version per family. Do this before a question can filter any documents.",
        "Run retrieval, quote checking and decision reporting against this active collection. Preserve the result format and the behavior for one-edition families.",
        "Add a case where a new notice removes a keyword that the old edition contained. Check that the decision becomes 'no_match' when no active page supports the query.",
        "Run the original acceptance cases and the conflicting-edition cases. Record one before-and-after candidate list and the version decision that changed it.",
    ],
    editor_placeholder="# TODO: Define solve(manual, vocabulary, requests) for the current-edition handbook.",
)
