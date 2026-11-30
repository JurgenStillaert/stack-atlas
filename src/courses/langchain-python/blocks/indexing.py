"""Local document ingestion and reproducible vector search."""

from ..authoring import case, chapter, lesson, question
from .messages_tools import DOC, REF


DOCUMENT = "from langchain_core.documents import Document\n\n"
SPLIT = DOCUMENT + "from langchain_text_splitters import RecursiveCharacterTextSplitter\n\n"
SPLITTER_URL = "https://docs.langchain.com/oss/python/integrations/splitters/recursive_text_splitter"
SEARCH_URL = REF+"vectorstores/in_memory/InMemoryVectorStore"
VECTOR = DOCUMENT + '''from langchain_core.vectorstores import InMemoryVectorStore
from blocks.desk_lab import WordAxes

'''
load = lesson("load-handbook-pages","Load numbered handbook pages","Turn local plain text into Documents whose metadata points back to the original page.",
    [
        "A handbook search result is more useful when a reader can turn to the right page. Loading a file means turning its contents into objects the search application can work with. Here the file has already been read into a Python string. A form-feed character, written '\\f' in Python source, marks the start of a new page.",
        "A LangChain Document holds one piece of text in page_content. Its metadata is a dictionary of facts about that text, such as its filename and page number. Set those coordinates while you still know where the text came from.",
    ],
    DOCUMENT+'''text = "Hall A\\f\\fHall B"
for page, body in enumerate(text.split("\\f"), start=1):
    if body.strip():
        doc = Document(page_content=body.strip(), metadata={"source":"map.txt","page":page})
        print(doc.metadata, doc.page_content)''',
    "Implement solve(filename, text). Split on form-feed, trim surrounding whitespace and skip empty pages. Produce [filename, original one-based page number, trimmed text] per Document in order.",
    DOC+"knowledge-base#create-documents",DOCUMENT + '''def solve(filename, text):
    pages = text.split("\\f")
    result = []
    # TODO: Number all original pages, then build Documents for the nonblank ones.
    # TODO: Add each document's source, page and text to result.
    return result
''',
    ["Where should numbering happen relative to filtering?", "Enumerate the complete page list starting at 1.", "Strip text for both the empty-page check and page_content."],
    DOCUMENT+'''def solve(filename, text):
    docs = [Document(page_content=part.strip(), metadata={"source":filename, "page":i})
            for i, part in enumerate(text.split("\\f"), 1) if part.strip()]
    return [[doc.metadata["source"], doc.metadata["page"], doc.page_content] for doc in docs]
''',
    [case("Missing page two", ["rooms.txt"," A \f \f B "], [["rooms.txt",1,"A"],["rooms.txt",3,"B"]], "Assign page numbers before dropping blanks."),
     case("No readable pages", ["empty.txt"," \f\t"], [], "Skip every whitespace-only page."),
     case("Two lines on one page", ["desk.txt","Hi\nthere"], [["desk.txt",1,"Hi\nthere"]], "Split only on form-feed and keep interior line breaks.")],
    '''def solve(filename,text):
    out = []
    for page, raw in enumerate(text.split("\\f"), 1):
        if raw.strip():
            out.append([filename,page,raw.strip()])
    return out
''','def solve(filename,text):\n    return [[filename,i+1,t] for i,t in enumerate(text.splitlines())]',
    example_explanation="The text has 'Hall A', an empty second page and 'Hall B'. The first line printed is {'source': 'map.txt', 'page': 1} Hall A and the second is {'source': 'map.txt', 'page': 3} Hall B. Numbering each original page before testing whether it is blank preserves the page printed in the handbook.",
    task_steps=[
        "Split text on the form-feed character. The starter already gives you the resulting list of pages.",
        "Visit every page in order with a counter starting at 1. Trim its text and skip pages left empty.",
        "Make a Document for each remaining page. Store filename and the original page number in its metadata.",
        "Return rows of [filename, page number, trimmed text]. Check that a blank page in the middle leaves a gap in the reported numbers.",
    ],
)

WINDOW = SPLIT+'''def windows(size, overlap):
    return RecursiveCharacterTextSplitter(separators=[""], chunk_size=size,
        chunk_overlap=overlap, add_start_index=True, strip_whitespace=False)

'''
split = lesson("check-chunk-offsets","Inspect overlapping chunk offsets","Recover exact source ranges for overlapping chunks.",
    [
        "A long handbook page may contain several unrelated answers. A chunk is a small, continuous piece of that page. Breaking pages into chunks lets a search system pass along just the relevant part. An offset records where a chunk starts, counting characters from zero.",
        "Overlap is the number of end characters one chunk shares with the next. Sharing characters can keep a boundary word readable in both locations. The supplied windows helper configures a RecursiveCharacterTextSplitter to count characters, keep whitespace and attach each chunk's offset as start_index.",
    ],
    WINDOW+'''for d in windows(4,1).split_documents([Document(page_content="ABCDEFG")]):
    print(d.metadata["start_index"], d.page_content)''',
    "Write solve(text, size, overlap). Use windows(size, overlap) and return [start_index, chunk_text] for every chunk, including interior spaces. You receive 0 <= overlap < size and size >= 1.",
    SPLITTER_URL,WINDOW + '''def solve(text, size, overlap):
    document = Document(page_content=text)
    # TODO: Split this document using size and overlap.
    # TODO: Return [start_index, chunk_text] for every resulting piece.
    return []
''',
    ["How many new characters can the second full chunk add?", "split_documents propagates metadata to new Documents.", "Read start_index on each output instead of searching for the first occurrence of a repeated chunk."],
    WINDOW+'''def solve(text, size, overlap):
    docs = windows(size, overlap).split_documents([Document(page_content=text)])
    return [[d.metadata["start_index"], d.page_content] for d in docs]
''',
    [case("Overlapping ranges", ["abcdefg",4,2], [[0,"abcd"],[2,"cdef"],[4,"efg"]], "Advance by size minus overlap."),
     case("Repeated text with a space", ["aa aa",2,0], [[0,"aa"],[2," a"],[4,"a"]], "Keep whitespace and use the splitter's actual start offsets."),
     case("No source text", ["",3,1], [], "An empty document yields zero chunks.")],
    '''def solve(text, size, overlap):
    start, result = 0, []
    while start < len(text):
        result.append([start,text[start:start+size]])
        if start + size >= len(text):
            break
        start += size - overlap
    return result
''','def solve(text,size,overlap):\n    return [[i,text[i:i+size]] for i in range(0,len(text),size)]',
    example_explanation="With 'ABCDEFG', size 4 and overlap 1, the first chunk starts at position 0 and contains ABCD. Its final D becomes the first letter of the next chunk at position 3. The example prints '0 ABCD' and then '3 DEFG'.",
    task_steps=[
        "Wrap the incoming text in one Document.",
        "Use windows(size, overlap) to make the splitter, and pass the document in a list to split_documents.",
        "For each returned Document, read metadata['start_index'] and page_content and return them as a pair.",
        "Run with a repeated word and an interior space. Check that each offset selects that very occurrence in the original text.",
    ],
)

INDEXDOC = WINDOW + '''def solve(files, size, overlap):
    pages = []
    for filename, body in files:
        for page, raw in enumerate(body.split("\\f"), 1):
            if raw.strip():
                pages.append(Document(page_content=raw.strip(), metadata={"source":filename,"page":page}))
    manifest = []
    for d in windows(size, overlap).split_documents(pages):
        meta = d.metadata
        manifest.append([meta["source"], meta["page"], meta["start_index"], d.page_content])
    return manifest
'''
manifest = lesson("build-passage-manifest","Publish a citation-ready passage manifest","Ingest multiple files and preserve page and offset coordinates through splitting.",
    [
        "A passage address lets a reader open a quote at exactly the right location. 'Page 1, position 0' is ambiguous when two files both have a first page. A manifest is a list that ties each passage to its source file, page and starting offset.",
        "Here offsets count characters in the trimmed page. A leading space removed during loading does not consume a position. Create one Document per page before chunking so no chunk crosses from one page or file into another.",
    ],
    WINDOW+'''docs = [Document(page_content="drawer", metadata={"source":"index","page":2})]
for part in windows(4,1).split_documents(docs):
    print(part.metadata, part.page_content)''',
    "Implement solve(files, size, overlap). Each [filename, contents] contains form-feed-separated pages. Strip each page, skip blanks and keep original one-based numbers. Split pages independently by character with the specified overlap. Emit [filename, page, offset_within_trimmed_page, chunk] rows in source order. Parameters satisfy 0 <= overlap < size.",
    DOC+"knowledge-base#create-documents",WINDOW + '''def solve(files, size, overlap):
    pages = []
    # TODO: Load each nonblank page into a Document with its original address.
    # TODO: Split the pages and emit one addressed row for each resulting chunk.
    return []
''',
    ["Which boundaries should you establish before any chunking?", "Set source and page metadata on every input Document.", "Read start_index and the retained metadata on each output Document."],
    INDEXDOC,[case("Two files and a missing page", [[["north"," ABCDE \f \f Z "],["south","XY"]],3,1], [["north",1,0,"ABC"],["north",1,2,"CDE"],["north",3,0,"Z"],["south",1,0,"XY"]], "Reset offsets at each page and preserve filenames and original page numbers."),
    case("Indistinguishable chunks from different files", [[["x","aaa"],["y","aaa"]],2,1], [["x",1,0,"aa"],["x",1,1,"aa"],["y",1,0,"aa"],["y",1,1,"aa"]], "Retain every distinct source position even when text repeats."),
    case("Empty collection", [[],4,0], [], "Return an empty manifest for no input files.")],
    WINDOW+'''def solve(files,size,overlap):
    result = []
    splitter = windows(size,overlap)
    for name, text in files:
        for page, raw in enumerate(text.split("\\f"),1):
            for doc in splitter.create_documents([raw.strip()]):
                result.append([name,page,doc.metadata["start_index"],doc.page_content])
    return result
''',
    'def solve(files,size,overlap):\n    return [[name,1,0,text[:size]] for name,text in files]',kind="assignment",
    example_explanation="The example starts with the word 'drawer' on page 2 of 'index'. Splitting at size 4 with overlap 1 yields 'draw' at position 0 and 'wer' at position 3. The printed metadata on both rows keeps source='index' and page=2, while start_index changes from 0 to 3. The shared character is 'w'.",
    task_steps=[
        "Loop over the [filename, contents] pairs, splitting each file on form-feed and numbering its original pages from 1.",
        "Trim each page and skip blanks. Create a Document with filename and page metadata for every usable page.",
        "Pass those Documents to the character splitter. Keep each chunk's propagated metadata, starting offset and content.",
        "Return [filename, page, offset, chunk] rows in input order. Try two files containing identical text to confirm their addresses remain distinct.",
    ],
)
c7 = chapter("loading-and-splitting-documents","Loading and splitting documents","Intermediate","Build a passage index in which every piece of text can be traced to its source page and offset.",[load,split,manifest],[
    question("stable-page","The original file has a blank page two. A citation to printed page three now says page two. What caused the drift?",["Counting pages after removing blanks","Measuring in characters","Using a .txt extension"],0,"Filtering changes sequence positions. Numbering the full source first preserves printed coordinates. Units and filename extensions do not determine page numbering.","load-handbook-pages"),
    question("unique-passage","Two pages start with the same instructions. What distinguishes their first chunks?",["Their identical strings","Their complete source, page and offset","Their position in a sorted word list"],1,"Source coordinates identify the occurrence. Repeated text and token order cannot tell the two source locations apart.","build-passage-manifest"),
],
    introduction="A visitor wants to read the exact handbook passage behind an answer. You will load local pages, break long pages into short pieces and preserve the filename and position needed to find each one again.",
)

axes = lesson("inspect-embedding-axes","Inspect a transparent embedding","Explain how an embedding vocabulary changes the similarity signal.",
    [
        "How can a search program compare a visitor's question with hundreds of passages? An embedding turns text into a vector, an ordered list of numbers. An encoder is the component that computes those numbers. Comparable questions and passages must use the same coordinate system.",
        "In our local WordAxes encoder, each vocabulary word has its own coordinate. Its value is the number of times that whole word appears, ignoring case. A learned embedding model uses more complex numerical features, but exposes the same LangChain methods: embed_query for one question and embed_documents for a collection of passages.",
    ],
    VECTOR+'''e = WordAxes(["map","gate"])
print(e.embed_query("Gate, gate, map."))
print(e.embed_documents(["map", "shuttle"]))''',
    "Implement solve(vocabulary, query, passages). Use WordAxes(vocabulary) to return {'query': the query vector, 'docs': the passage vectors in order}. Whole words are case-insensitive. A passage with no known terms has an all-zero vector.",
    REF+"embeddings/embeddings/Embeddings",VECTOR + '''def solve(vocabulary, query, passages):
    encoder = WordAxes(vocabulary)
    # TODO: Encode the single question and the complete batch of passages.
    # TODO: Return the two results under 'query' and 'docs'.
    return {}
''',
    ["Which method accepts a sequence?", "The axes stay in vocabulary order for both documents and query.", "Return one vector for query and a list of vectors for docs."],
    VECTOR+'def solve(vocabulary, query, passages):\n    encoder = WordAxes(vocabulary)\n    return {"query":encoder.embed_query(query), "docs":encoder.embed_documents(passages)}',
    [case("Unseen words and punctuation", [["bay","map"],"Map MAP!",["BAY","maybe"]], {"query":[0.0,2.0],"docs":[[1.0,0.0],[0.0,0.0]]}, "Count whole words after case folding."),
     case("Changed vocabulary order", [["red","ink"],"ink",[]], {"query":[0.0,1.0],"docs":[]}, "Keep coordinate order and preserve an empty document batch.")],
    VECTOR+'def solve(vocabulary, query, passages):\n    vectors = WordAxes(vocabulary).embed_documents([query, *passages])\n    return dict(query=vectors[0], docs=vectors[1:])',
    'def solve(vocabulary,query,passages):\n    return {"query":[query.count(w) for w in vocabulary],"docs":[]}',
    example_explanation="The vocabulary order is ['map', 'gate']. 'Gate, gate, map.' has one map and two gates, so the first line prints [1.0, 2.0]. For ['map', 'shuttle'], the second prints [[1.0, 0.0], [0.0, 0.0]]. 'Shuttle' contributes zero to both known coordinates.",
    task_steps=[
        "Create one WordAxes encoder using vocabulary in the order supplied. The starter has done this part.",
        "Call the encoder's single-query method on query.",
        "Use its document-batch method on passages and keep the returned vectors in their original order.",
        "Return both results under 'query' and 'docs'. Try a passage containing none of the vocabulary and inspect its vector.",
    ],
)

RANK = VECTOR+'''def ranked(rows, vocab, query):
    encoder = WordAxes(vocab)
    if not rows or not any(encoder.embed_query(query)):
        return []
    store = InMemoryVectorStore(encoder)
    docs = [Document(page_content=text, metadata={"source":key}) for key, text in rows
            if any(encoder.embed_query(text))]
    if not docs:
        return []
    store.add_documents(docs)
    hits = store.similarity_search_with_score(query, k=len(docs))
    return sorted([(round(float(score), 8), doc.metadata["source"]) for doc, score in hits
                   if score > 0], key=lambda hit: (-hit[0], hit[1]))

'''
RANK_DEMO=RANK+'''print(ranked([["a","map gate"],["b","map map"],["c","gate"]], ["map","gate"], "map"))'''
retr = lesson("rank-handbook-passages","Inspect a similarity ranking","Use cosine scores and source IDs to explain a local search result.",
    [
        "The search desk needs to put the most relevant passage first. A vector store keeps documents together with their embeddings and compares them with a query vector. InMemoryVectorStore keeps the collection in this Python process.",
        "Cosine similarity measures how closely two vectors point in the same direction. With these word-count vectors, 1 means the same direction, 0 means no shared known words, and intermediate scores indicate partial overlap. An all-zero vector has no direction. Skip unknown queries and passages before comparing, reject zero scores, and use the source ID to break a tie predictably.",
    ],
    RANK_DEMO, "Write solve(rows, vocab, query, limit). Each [id, text] is a distinct source. Use WordAxes and InMemoryVectorStore to rank by descending positive cosine similarity (rounded to eight decimal places for ordering); break ties by ID ascending. Return up to limit IDs. Unknown queries, empty rows and limit zero yield [].",
    SEARCH_URL, VECTOR + '''def solve(rows, vocab, query, limit):
    encoder = WordAxes(vocab)
    # TODO: Handle empty requests and index only passages with a usable vector.
    # TODO: Rank positive matches, break ties by ID, and apply limit.
    return []
''',
    ["What happens when the query contains no known term?", "Ask for scores so you can exclude irrelevant passages.", "Sort by negative rounded score then ID, and apply the limit last."],
    RANK+'def solve(rows,vocab,query,limit):\n    return [key for _,key in ranked(rows,vocab,query)[:limit]]',
    [case("Mixed evidence", [[["a","map gate"],["z","gate"],["b","map map"]],["map","gate"],"map",3], ["b","a"], "Compare normalized scores and reject orthogonal passages."),
     case("Reversed tie", [[["z","ink"],["a","ink"]],["ink"],"ink",1], ["a"], "Apply the ID tie-break before truncation."),
     case("Vocabulary miss", [[["x","gate"]],["gate"],"door",2], [], "Check whether the query vector has any nonzero coordinate."),
     case("A passage has no known coordinates", [[["x","exports"],["g","gate"]],["gate"],"gate",2], ["g"], "Omit zero-vector documents before cosine search."),
     case("Zero results requested", [[["x","gate"]],["gate"],"gate",0], [], "Apply the caller's result limit.")],
    VECTOR+'''from math import hypot
def solve(rows,vocab,query,limit):
    e = WordAxes(vocab)
    q = e.embed_query(query)
    scored = []
    for key, text in rows:
        v = e.embed_query(text)
        product = sum(a*b for a,b in zip(q,v))
        if product:
            scored.append((-round(product/(hypot(*q)*hypot(*v)),8),key))
    return [key for _,key in sorted(scored)[:limit]]
''',
    'def solve(rows,vocab,query,limit):\n    return [key for key,text in rows[:limit]]',
    example_explanation="The query 'map' points along the map coordinate. Source b, 'map map', points in the same direction and scores 1.0. Source a, 'map gate', shares attention between two coordinates and scores 0.70710678. Source c, 'gate', shares no known term. The printed result is [(1.0, 'b'), (0.70710678, 'a')].",
    task_steps=[
        "Encode query with WordAxes. An empty query vector, empty collection or zero requested results can return [] immediately.",
        "Create Documents from rows with their IDs in metadata. Index only those with a nonzero vector in an InMemoryVectorStore.",
        "Ask for all candidates with their scores, keep the positive scores and round to eight decimals for ordering. Rank higher scores first and equal scores by ascending ID.",
        "Take at most limit IDs. Try two equal passages inserted in reverse alphabetical order to check the tie rule.",
    ],
)

search_audit = lesson("compare-retrieval-policies","Investigate a failing search","Compare two retrieval configurations on labeled queries and locate the first failure.",
    [
        "A search clerk sees a relevant refund page disappear from the first result. To investigate, use a labeled question: a question paired with the source it should find. A probe is one such test case; None as its label means that no source should match.",
        "Changing one setting at a time makes a comparison meaningful. Run the same questions over the same passages using two different vocabularies. A hit means the first result agrees with the label, including the case where both correctly indicate no answer. For a miss, record what you expected and what search returned.",
    ],
    RANK + '''pages = [["g", "Gate hours"], ["r", "Refund window"]]
for vocabulary in [["gate"], ["gate", "refund"]]:
    matches = ranked(pages, vocabulary, "Refund?")
    found = matches[0][1] if matches else None
    print(vocabulary, found)
''',"Implement solve(rows, vocabularies, probes). The two vocabularies are tested independently. A probe is [query, expected_id], where None means no match. Use the previous lesson's positive cosine ranking and ID tie-break. For each vocabulary, return {'hits': count_correct, 'misses': [[query, expected_id, observed_top_or_None], ...]} in probe order.",
    DOC+"knowledge-base#generate-embeddings",RANK + '''def solve(rows, vocabularies, probes):
    reports = []
    # TODO: Use ranked(rows, vocab, query) for each probe under each vocabulary.
    # TODO: Compare the first source with its label and save a report per vocabulary.
    return reports
''',
    ["What needs to stay identical across the two experiments?", "Compute each top result or None on a zero-vector/no-evidence query.", "Record the observed source beside the label for every miss."],
    RANK+'''def solve(rows, vocabularies, probes):
    reports = []
    for vocab in vocabularies:
        misses = []
        for query, expected in probes:
            matches = ranked(rows, vocab, query)
            actual = matches[0][1] if matches else None
            if actual != expected:
                misses.append([query, expected, actual])
        reports.append({"hits":len(probes)-len(misses), "misses":misses})
    return reports
''',
    [case("A missing vocabulary axis", [[["g","gate"],["r","refund"]],[["gate"],["gate","refund"]],[["REFUND?", "r"],["gate","g"],["cafe",None]]], [{"hits":2,"misses":[["REFUND?","r",None]]},{"hits":3,"misses":[]}], "Preserve negative examples as well as the previously missing term."),
     case("Tie displaces the labeled passage", [[["z","desk map"],["a","desk"]],[["desk"],["desk","map"]],[["desk map","z"]]], [{"hits":0,"misses":[["desk map","z","a"]]},{"hits":1,"misses":[]}], "Apply the deterministic tie rule independently for each vocabulary."),
     case("No labeled questions", [[],[["x"],["y"]],[]], [{"hits":0,"misses":[]},{"hits":0,"misses":[]}], "Return one report for each configuration.")],
    RANK+'''def solve(rows,vocabularies,probes):
    def report(vocab):
        hits, failures = 0, []
        for text, wanted in probes:
            top = next((key for _, key in ranked(rows,vocab,text)), None)
            if top == wanted:
                hits += 1
            else:
                failures.append([text,wanted,top])
        return dict(hits=hits, misses=failures)
    return [report(v) for v in vocabularies]
''',
    'def solve(rows,vocabularies,probes):\n    return [{"hits":len(probes),"misses":[]} for v in vocabularies]',kind="assignment",
    example_explanation="The pages and the query 'Refund?' stay the same in both runs. With only 'gate' in the vocabulary the query has a zero vector, so the first line prints ['gate'] None. Adding 'refund' creates a match with source r. The second line prints ['gate', 'refund'] r.",
    task_steps=[
        "Create a fresh hit count and list of misses for the first vocabulary.",
        "For each [query, expected_id], run the ranking you practiced. Read the first source ID, or use None if the ranking is empty.",
        "Increase the hit count when expected and observed match. Otherwise save [query, expected_id, observed_id]. Do this even when one ID is None.",
        "Repeat with the second vocabulary on exactly the same probes. Return both reports in vocabulary order and check whether a previously missing term was recovered.",
    ],
)
c8 = chapter("embeddings-and-retrieval","Embeddings and retrieval","Intermediate","Diagnose a missed passage by comparing ranked sources under two embedding configurations.",[axes,retr,search_audit],[
    question("zero-query","A transparent embedding vocabulary has no coordinate for any word in the query. What evidence supports returning no match?",["The vector has greater length","Its coordinates are all zero","The index has several documents"],1,"A zero vector supplies no directional evidence. Dimension and collection size can stay the same for relevant and irrelevant queries.","inspect-embedding-axes"),
    question("retrieval-experiment","A team changes both the vocabulary and the test questions, then claims the larger vocabulary fixed retrieval. Which repeat isolates that change?",["Use identical labeled queries and passages for both configurations","Compare only the easiest query","Count the words in model answers"],0,"Holding the dataset fixed measures the configuration difference. A single easy case and downstream answer length cannot diagnose missed retrieval.","compare-retrieval-policies"),
],
    introduction="A visitor remembers the word 'refund' but has no idea which page to open. You will turn text into numbers, use those numbers to rank passages and investigate a question that search gets wrong.",
)
