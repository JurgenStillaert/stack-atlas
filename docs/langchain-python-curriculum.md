# LangChain in Python

[Open the course outline in Stack Atlas](http://localhost:54896/#/courses/langchain-python/syllabus)

Imagine typing “Which platform?” into a station app and seeing “Platform 3” on screen. A chat model produces a reply to a message. LangChain is a Python library that helps your program send the message, read the answer and, later, look up information the model needs. You will write the part of the station app that connects a traveller’s question to the answer they see.

## Your first two lessons

1. In **Meet your first chat model**, run the supplied example before editing anything. The two output lines show the kind of reply Python received and the words inside it. In the exercise, one marked line asks you to take those words out of a reply. [Open lesson one](http://localhost:54896/#/courses/langchain-python/lesson/inspect-a-message)
2. In **Show the traveller the answer**, follow the words “Platform 3” from a message into the screen’s label. The example shows how a function gives a value back. In the editor, the model call is already written. The `# TODO:` marks the return line you complete. [Open lesson two](http://localhost:54896/#/courses/langchain-python/lesson/a-small-client)

In each lesson, read the explanation, run the worked example and compare its output with the walkthrough. Then follow the numbered exercise steps in your own editor. **Run** tries the sample. **Check exercise** tries additional inputs. Each chapter ends with a quiz and a coding assignment. Every fifth chapter adds a review of the previous five chapters.

## Before starting

You should be able to write a Python function, work with lists and dictionaries, import a module, inspect parsed JSON, and locate the operation named by a traceback. Open **Check my starting point** on the dashboard for three short diagnostic tasks. A missed answer opens a targeted Python refresher and a second case. All chapters are available from the outset.

Run the first worked example and predict its two output lines. A successful local run prints the message type and the gate announcement. This also checks that the editor, Python runner and LangChain installation can work together. [Open the first lesson](http://localhost:54896/#/courses/langchain-python/lesson/inspect-a-message)

## Chapter sequence

Each chapter title opens its cumulative coding assignment. Open **Course outline** from that workspace to find the preparatory lessons and the quiz.

| Chapter | Evidence the learner produces |
| --- | --- |
| 1 · [Calling a chat model](http://localhost:54896/#/courses/langchain-python/lesson/transcript-workshop) | An ordered transcript that forwards each cleaned question and preserves repeated turns. |
| 2 · [Messages and prompt templates](http://localhost:54896/#/courses/langchain-python/lesson/conversation-handoff) | A handoff with the system instruction, conversation history, actual outgoing request and reply. |
| 3 · [Structured output](http://localhost:54896/#/courses/langchain-python/lesson/reservation-intake) | A typed extraction boundary that handles both valid records and invalid model output. |
| 4 · [Tools and schemas](http://localhost:54896/#/courses/langchain-python/lesson/dispatch-print-tools) | Callable tools with typed arguments, explicit descriptions and observable handling of invalid requests. |
| 5 · [The agent loop](http://localhost:54896/#/courses/langchain-python/lesson/repair-tool-loop) | A tool-using assistant and a trace that connects a model request, tool result and final reply. Review chapters 1–5. |
| 6 · [Conversation state and memory](http://localhost:54896/#/courses/langchain-python/lesson/conversation-ledger) | Separate histories for interleaved conversations and a repeatable test of isolation. |
| 7 · [Loading and splitting documents](http://localhost:54896/#/courses/langchain-python/lesson/build-passage-manifest) | A set of chunks whose metadata can identify the source of each passage. |
| 8 · [Embeddings and retrieval](http://localhost:54896/#/courses/langchain-python/lesson/compare-retrieval-policies) | A ranked search result that can be inspected against a known relevant passage. |
| 9 · [Retrieval-augmented generation](http://localhost:54896/#/courses/langchain-python/lesson/diagnose-document-answer) | An answer supported by retrieved evidence and an explicit response when evidence is missing. |
| 10 · [Streaming and failure handling](http://localhost:54896/#/courses/langchain-python/lesson/stream-document-recovery) | A consumer that can distinguish partial output from a completed answer. Review chapters 6–10. |
| 11 · [Middleware and context](http://localhost:54896/#/courses/langchain-python/lesson/policy-hook-workshop) | A model-call wrapper whose forwarded context and tool selection can be inspected. |
| 12 · [LangGraph workflows](http://localhost:54896/#/courses/langchain-python/lesson/bounded-graph-workshop) | A terminating graph with observable routing and state updates. |
| 13 · [Persistence and recovery](http://localhost:54896/#/courses/langchain-python/lesson/recover-one-workflow) | Evidence of the correct thread being recovered after reopening a checkpoint store. |
| 14 · [Human approval](http://localhost:54896/#/courses/langchain-python/lesson/replay-review-workshop) | A replayable approval decision that changes an order once and preserves rejected orders. |
| 15 · [Multi-agent coordination](http://localhost:54896/#/courses/langchain-python/lesson/compare-routing-workshop) | A comparison of routing and specialist designs on the same requests. Review chapters 11–15. |
| 16 · [Testing agent behavior](http://localhost:54896/#/courses/langchain-python/lesson/trajectory-test-workshop) | Repeatable checks of the boundary where an agent decides, calls a tool or fails. |
| 17 · [Tracing and debugging](http://localhost:54896/#/courses/langchain-python/lesson/replay-retrieval-workshop) | A local reproduction showing which stage first produced an incorrect result. |
| 18 · [Evaluation with LangSmith](http://localhost:54896/#/courses/langchain-python/lesson/evaluate-releases-workshop) | An evaluation over labeled cases with comparable results for two implementations. |
| 19 · [Quality, latency and cost](http://localhost:54896/#/courses/langchain-python/lesson/release-budget-workshop) | A configuration decision backed by quality, latency and cost measurements. |
| 20 · [Maintaining an application](http://localhost:54896/#/courses/langchain-python/lesson/migration-regression-workshop) | A repair for a migration regression, verified on historical and fresh inputs. Review chapters 16–20. |

## Where skills return

Use the chapter assignment as a first independent attempt. The last column introduces a different user, dataset or operational constraint. Trace explanations and design choices belong in the lab notebook alongside the corresponding check results.

| Skill | Introduction | Later guided practice | Independent evidence on an unfamiliar task |
| --- | --- | --- | --- |
| Preserve message roles and data | 1–2, inspect the model boundary and render a prompt | 5, inspect messages inside the agent loop | 20, adapt an existing consumer to a changed event shape |
| Validate data at a boundary | 3, parse model output against a schema | 4–5, validate and dispatch tool arguments | Support project, apply a proposed change only when its decision allows it |
| Connect tool selection to execution | 4–5, inspect schemas, call IDs and results | 11 and 16, control the offer and test the trace | Triage project, explain an unexpected route from a recorded decision |
| Isolate state | 6, interleave two conversations | 12–13, resume work using a thread identifier | Support revision, replay one approval while other work stays independent |
| Preserve provenance and rank evidence | 7–8, split and index local records | 9–10, construct a grounded response and inspect missing evidence | Documentation revision, reconcile conflicting editions on unfamiliar queries |
| Handle partial work and replay | 10, distinguish a partial stream from success | 13–14, recover state and apply a decision once | Support project, demonstrate the restart and duplicate-delivery paths |
| Choose orchestration and context | 11–12, bound a request and route a graph | 15, compare orchestration strategies | Triage revision, extend routing and measure regressions in older categories |
| Diagnose and evaluate | 16–18, trace a failure and score labeled cases | 19, compare configurations under a budget | Triage project, defend the revised design with held-out results |
| Maintain an interface across versions | 1 and 5, inspect model and agent return values | 17 and 20, locate a changed boundary and reproduce its effects | Each final revision, rerun the original acceptance cases alongside the change |

## Final projects

Each brief opens an empty Python workspace with sample input, acceptance cases, a rubric and an optional reference implementation. Its change request has a separate workspace. Return to the original release to inspect its saved code, or consult it from the revision. The automated checks grade behavior. Use the notebook for the regression you reproduced, the alternatives you compared and the evidence for your design.

| Project | First release | Change request |
| --- | --- | --- |
| Documentation assistant | Answer from a local collection, cite the source and identify a question that the collection cannot answer. [Build the assistant](http://localhost:54896/#/courses/langchain-python/lesson/documentation-assistant) | Add conflicting editions, select the current evidence and retain coverage for missing information. [Revise the retriever](http://localhost:54896/#/courses/langchain-python/lesson/documentation-assistant-revision) |
| Support agent | Look up an order and apply only an approved change. [Build the agent](http://localhost:54896/#/courses/langchain-python/lesson/project-support-agent) | Recover interrupted work, replay an approval and demonstrate one committed update. [Test the replay](http://localhost:54896/#/courses/langchain-python/lesson/project-support-agent-replay) |
| Triage system | Route a set of requests and evaluate the outcome against labeled cases. [Build the system](http://localhost:54896/#/courses/langchain-python/lesson/project-triage-system) | Introduce a category and compare the new errors and latency with the first release. [Evaluate the new category](http://localhost:54896/#/courses/langchain-python/lesson/project-triage-category) |

## Runtime and sources

The course uses CPython 3.12.16 in the local Docker runner. The tested packages are LangChain 1.5.2, LangChain Core and LangChain OpenAI 1.8.5, LangChain Text Splitters 1.2.0, LangGraph 1.2.24, LangGraph Checkpoint 4.3.2, its SQLite backend 3.1.3, LangSmith 0.16.3, Pydantic 2.14.4 and NumPy 2.5.5. The runner pins these versions. Local scripted models, documents and traces let the learner reproduce the examples and checks without credentials. Live chat-model previews in chapter 1 and personal tutor questions use the configured provider when explicitly requested.

The official sources were checked on 30 November 2026. Each workspace links directly to the guide section or API entry for its task. The migration exercise replays a historical stream produced with LangGraph 0.6.11 and LangChain Core 0.3.79 and compares it with the pinned v1 runtime. The evaluation chapter runs the LangSmith evaluator on local examples with uploads disabled. [LangChain Python overview](https://docs.langchain.com/oss/python/langchain/overview) · [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence) · [LangSmith evaluation](https://docs.langchain.com/langsmith/evaluation) · [LangChain v1 migration guide](https://docs.langchain.com/oss/python/migrate/langchain-v1)
