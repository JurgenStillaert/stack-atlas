# Tutorials App implementation plan

Build an English-language learning platform that runs on the learner’s computer. Start with **LangChain in Python**. In the first release, the learner can open the local dashboard, edit and run real Python, get help with a mistake, complete a chapter, and resume the same work after a restart. In a later session they can try an unfamiliar problem and see which skills they can apply on their own.

## 1. Project layout

| Location | Planned contents |
| --- | --- |
| `docs/` | The implementation plan and future project documentation. |
| `src/app/` | Django application, local learner profiles, course navigation, progress, and local storage. |
| `src/frontend/` | Lesson workspace, Monaco Editor integration, file tabs, output panel, and fullscreen controls. |
| `src/runners/` | Code that starts, stops, and checks exercises on the learner’s computer. Python is the first supported runtime. |
| `src/courses/langchain-python/` | Course outline, English lessons, starter files, reference solutions, exercise checks, quizzes, and project briefs. |

Keep application code and bundled course material under `src/`. Store the learner’s database, editable workspaces, and local settings in a per-user application data directory so that updating the app preserves their work.

## 2. Learning design in ten review rounds

### Round 1. What does expert performance look like?

Design each five-chapter block backwards from something the learner should be able to do with unfamiliar requirements. Give each core skill a stable ID. Link it to the lesson where it is introduced, a later task where it is practiced, and a fresh task where it can be demonstrated independently.

| By the end of | Observable performance | Evidence the learner can revisit |
| --- | --- | --- |
| Chapter 5 | Build a tool-using assistant and explain why it called a particular tool. | A working program and the message trace for a new request. |
| Chapter 10 | Find out why a document assistant gave an unsupported answer. | The retrieved passages, the failing case, and a repair verified on a second question. |
| Chapter 15 | Design an approval workflow that survives a restart and applies a change once. | A state diagram or written design, a replay test, and the resulting order history. |
| Chapter 20 and final projects | Choose an architecture, diagnose a failure, and adapt a working application to a changed requirement. | Two runnable revisions, a held-out evaluation, and a short decision supported by the results. |

Use these outcomes on the course overview so learners can inspect what they are working toward from the first day.

### Round 2. Where should I start?

On the local dashboard, offer **Start chapter 1** and an optional **Check my starting point**. In three small Python tasks, the learner writes a function that reads a dictionary, extracts a field from parsed JSON, and locates the failing line in a traceback. Each result names the skill and links to a short refresher and a fresh practice case. Then return to the learner’s intended lesson. All chapters stay open.

Check the Python environment separately by running a supplied example with a test model. If setup fails, show the missing dependency and a retry action. A learner can finish chapter 1 without creating a provider account. Introduce live-model setup when the learner chooses their first live run. [Python tutorial on tracebacks](https://docs.python.org/3/tutorial/errors.html)

### Round 3. How does guidance give way to independent work?

Place the objective, explanation, runnable example, and official source on the left. On the right, give the learner a concrete task with sample inputs and observable success criteria. Use a resizable Monaco editor with file tabs, fullscreen mode, Run, Stop, and a keyboard-accessible output panel. [Microsoft Monaco Editor](https://github.com/microsoft/monaco-editor)

Across a short sequence of lessons, ask the learner to predict a result, run and inspect a worked example, finish a partial implementation, and finally solve a changed problem from a brief. Let experienced learners open the challenge immediately. Keep examples and help available on request. In advanced assignments, ask the learner to choose the design, create a test, and explain what evidence would change their choice. [IES practice guide on worked examples and problem solving](https://ies.ed.gov/ncee/wwc/PracticeGuide/1)

### Round 4. What happens when I am stuck?

A failed check shows the input, expected behavior, and observation, then offers one action the learner can take. For a conversation-memory exercise, useful first feedback is *“Session B received the city entered in session A. Inspect the thread IDs on the two calls.”* The first hint poses a question about the concept. Further hints point to a documentation passage and then a partial example. A short exercise isolating the error opens beside the saved attempt. Return to the original files for the retry.

**Show solution** is always available and opens a separate view. Offer a fresh variant for learners who want to try again independently. Distinguish a failing assertion from a stopped process, unavailable runtime, or provider error. Only a completed assessment run supplies evidence about a skill.

### Round 5. What does a passing check tell me?

Keep the lesson tick earned on its **first passing check**, including a pass with help. Show dated skill evidence beside course progress. An independent application is a pass on a fresh variant with changed inputs or constraints, with official documentation available and without revealing its hints, scaffold, or solution. Opening help on one task leaves fresh variants available. Repeated runs of the same answer count as one piece of evidence.

Grade observable behavior against the published contract using several local fixtures. For chapter 1, accept different ways of extracting text from a text-only reply, change the question and reply across cases, and detect a hard-coded answer. For judgment calls, publish a rubric with worked comparisons and let the learner cite their own evidence. Label this as self-assessment. Live model experiments may produce different wording on each run. The app can test output schemas, tool arguments, or cited passage IDs and can show qualitative findings alongside the automated results.

### Round 6. Will I remember this after moving on?

Every chapter ends with a quiz and a larger exercise combining new and earlier skills. Use code prediction, diagnosis, and design-choice questions as well as recall. After an answer, explain the mechanism, connect each plausible wrong choice to its misconception, and offer a different case for a retry. After chapters **5, 10, 15, and 20**, add a separate review quiz that samples the learning objectives of all five chapters in the completed block.

Give important skills a delayed return in a different context. For example, chapter 6 teaches how to keep two conversations separate. Chapter 13 asks the learner to recover the right workflow after a restart while a second workflow exists. On a later visit, offer one short review from the skills the learner missed or practiced with help. They can defer it and continue their current work. A missed review updates the practice suggestion and preserves earlier completion. [IES practice guide on spacing and retrieval practice](https://ies.ed.gov/ncee/wwc/PracticeGuide/1)

### Round 7. Can I diagnose a system I did not build?

In each block, supply a small working application with one reproducible fault. Give the learner a user-visible symptom and access to the code, inputs, and trace. Ask for a prediction, a minimal reproducer, the first step where observed behavior diverges, a repair, and a regression test. Save the before-and-after evidence. The block assignments below progress from malformed tool arguments to missing retrieval evidence, duplicate updates after workflow replay, and regressions after an upgrade.

Use the official docs actively. An advanced task gives the learner the installed package version and a migration note. They locate the relevant API contract, predict which behavior will change, and verify that prediction in the local runner. [LangGraph interrupt and replay behavior](https://docs.langchain.com/oss/python/langgraph/interrupts) · [LangChain migration guide](https://docs.langchain.com/oss/python/migrate/langchain-v1)

### Round 8. Can I defend and adapt my own design?

Publish the final project brief, sample data, and evaluation criteria before the learner starts. Supply an empty coding workspace. Once the first version works, introduce a realistic change request. The learner keeps both revisions, writes a regression test, and explains one decision using results from their own project. The project briefs and scoring rubric in section 4 specify the evidence. Learners can inspect a reference solution and return for a fresh change request whenever they want to try independently.

### Round 9. What should I do when I return?

Keep **Resume** in a fixed place. It restores the learner’s last lesson or project, active file, and autosaved edits. Record quiz attempts and chapter assignment results separately. A chapter is complete when its required lessons, chapter quiz, and cumulative exercise have passed. Show five-chapter reviews as separate milestones. Make each quiz’s pass rule visible before starting. Every chapter and lesson remains freely accessible.

Alongside Resume, show one optional practice recommendation with the reason and an action. Prefer a recent unresolved misconception, then a skill due for a later check, then the next unattempted lesson. For example, *“Your two conversations shared a history. Try separating two booking sessions.”* A learner can defer the suggestion and reopen it later. Text labels and icons distinguish saved, running, failed, and passed states. Provide keyboard access to run, check, reveal hints, and leave fullscreen. After a check, make its first actionable result available to assistive technology.

Persist the skill, task version, variant, date, help opened, and evidence type with each assessed attempt. Link to the relevant saved work. A learner can distinguish a passed lesson, a later independent demonstration, and their own judgment about a design. Never infer proficiency from time spent in the editor.

### Round 10. How will we know the guidance works?

Pilot chapter 1 with the intended learner before expanding the catalog. Observe where they start, how they interpret a failed check, and what they do after returning to a saved attempt. In a later session, give them a fresh, documentation-allowed task and ask them to explain the result. If they pass the guided exercise but cannot diagnose or transfer the concept, revise the specific example, feedback, or practice case and repeat that part of the pilot. Keep these observations local.

For each course revision, check a map from learning objective to lesson, guided practice, and independent evidence. Validate each exercise with the reference answer, an alternative valid implementation, and a plausible incorrect one. Verify that each five-chapter review samples all five chapters and that runnable examples and official source links still match the pinned environment. Section 5 makes these checks part of delivery.

## 3. Local execution and model access

Docker Compose starts the Django web service and a separate Python runner on the learner’s computer. The browser handles editing, starts and stops runs, and displays their output. Each submission executes in a fresh local process with the course dependencies. A Docker volume preserves learner profiles and drafts across rebuilds. A future PyTorch course can add its own runtime and optional GPU configuration for supported hardware. [Local Docker instructions](local-development.md) · [PyTorch local installation](https://pytorch.org/get-started/locally/)

Use Django’s authentication and session support with an email-based account, and SQLite for the first local release. Store progress against stable course, chapter, lesson, and assessment IDs. Adding a new chapter or renaming a lesson should preserve existing results. [Django authentication](https://docs.djangoproject.com/en/stable/topics/auth/)

| Action | Model behavior |
| --- | --- |
| **Check exercise** | Use the real LangChain APIs with scripted model responses and local fixtures. A check can verify which tool was called, which arguments it received, or whether an answer cites a supplied passage. Grading is repeatable and requires no paid API call. |
| **Run with live model** | Use the learner’s provider key for an explicit live run. Read the key from an OS environment variable such as `OPENAI_API_KEY`. Settings explain how to persist it locally and display its configured status. Only the live exercise process receives the selected key. The chosen provider receives the request and bills the learner’s account where applicable. |

The first version serves a single learner on their own machine and runs their code with their local permissions. Keep execution endpoints on loopback and require a same-origin CSRF token for writes. Keep key values out of the course files, browser storage, saved progress, and application logs. [LangChain model configuration](https://docs.langchain.com/oss/python/langchain/quickstart) · [LangChain test models](https://docs.langchain.com/oss/python/langchain/test/unit-testing)

## 4. LangChain in Python

**Prerequisites.** Before chapter 1, the learner should be able to write and call a Python function, work with lists and dictionaries, import a module, read a traceback, and recognize JSON objects and arrays. Introduce type annotations, schema validation, asynchronous execution, and model terminology when an exercise first uses them.

### First chapter pilot

The chapter goal is to write a small client that accepts a question and returns the text of a chat model’s reply. Start with text-only responses. The package, example data, and scripted model are supplied so the learner can focus on the LangChain contract. [LangChain messages](https://docs.langchain.com/oss/python/langchain/messages) · [LangChain test models](https://docs.langchain.com/oss/python/langchain/test/unit-testing)

| Lesson | What the learner does | Feedback or evidence |
| --- | --- | --- |
| 1. Inspect your first model response | Predict what a chat model returns. Run a worked example, change the input, then inspect the object type and its text. | The learner identifies the returned message and locates the text they would show to a user. |
| 2. Complete a small client | Finish a function that accepts a model and a question. Run it with two scripted replies. | If the function returns the whole object, the check shows “Expected a string. Received an AIMessage.” The first hint asks which part of the message the caller needs. |
| 3. Debug a misleading success | A client appears to work on the sample question. Inspect the captured request and run it on a second input to discover a fixed question or answer in the code. | The learner adds a regression case and verifies that the caller’s question now reaches the model. |
| 4. Apply the same idea elsewhere | Start a fresh file for a support team’s question preview. The brief specifies the input and output. The learner chooses how to implement it and may consult the docs. | Two unfamiliar question/reply pairs pass. The learner explains why the application keeps the message object or extracts its text at the display boundary. |

The chapter quiz asks the learner to predict one return value and interpret a broken client. The cumulative assignment starts from a blank file and uses a new transcript to test a small question-and-answer program. A later chapter revisits the distinction between displayed text and the tool-call data an agent must preserve.

### Chapter sequence

Each chapter contains several lessons. Record the official source section, date verified, and tested package versions with each lesson. Author fixtures and hints for common mistakes alongside the reference solution. Use the progression above when designing subsequent chapters.

| Chapter | Difficulty | Chapter assignment |
| --- | --- | --- |
| 1. Calling a chat model | Foundations | Write a Python program that sends a question and extracts the answer from the returned message. Run it with a test model and optionally a live provider. |
| 2. Messages and prompt templates | Foundations | Build a reusable conversation template and show how system and user messages affect a follow-up turn. |
| 3. Structured output | Foundations | Extract fields from a request into a validated schema and handle an invalid response. |
| 4. Tools and schemas | Foundations | Expose two Python functions as tools with descriptions, typed arguments, and predictable results. |
| 5. The agent loop | Foundations | Build an assistant that selects a tool and uses its result. Diagnose a trace with malformed tool arguments and test its recovery. Complete the chapters 1–5 review. |
| 6. Conversation state and memory | Intermediate | Continue two conversations independently and verify that their histories stay separate. |
| 7. Loading and splitting documents | Intermediate | Turn local documents into chunks that retain useful source metadata. |
| 8. Embeddings and retrieval | Intermediate | Index a small collection and investigate why a relevant passage ranks poorly for a query. |
| 9. Retrieval-augmented generation | Intermediate | Answer from passages and cite them. On a failed question, check whether the required passage was retrieved, then separately check whether the answer follows from it. Include a question the collection cannot answer. |
| 10. Streaming and failure handling | Intermediate | Stream a document assistant’s response and recover cleanly from a provider failure. Complete the chapters 6–10 review. |
| 11. Middleware and context | Advanced | Add middleware that selects the context and tools available at each step. |
| 12. LangGraph workflows | Advanced | Build a stateful graph with conditional routing and a defined stopping condition. |
| 13. Persistence and recovery | Advanced | Save checkpoints for two threads, interrupt one, restart the process, and prove that only the intended workflow resumes. |
| 14. Human approval | Advanced | Handle approval, rejection, and edits. Reproduce a simulated double update during replay, repair it, and verify the order history after a restart. |
| 15. Multi-agent coordination | Advanced | Compare a fixed workflow, a single agent, and a specialist handoff on the same requests. Justify the simplest design that meets the brief, using the recorded results. Complete the chapters 11–15 review. |
| 16. Testing agent behavior | Expert | Build repeatable tests for tool selection, state transitions, and failure paths. |
| 17. Tracing and debugging | Expert | Diagnose an incorrect answer using an execution trace, then reproduce the failure locally. |
| 18. Evaluation with LangSmith | Expert | Build a dataset, define evaluation criteria, and compare two versions of an application. Provide local fixtures for grading and identify exercises that use a LangSmith account. |
| 19. Quality, latency, and cost | Expert | Measure competing configurations on the same workload and justify a choice using the results. |
| 20. Maintaining an application | Expert | Read a relevant migration note, reproduce a regression between two pinned versions, and verify the repair on earlier cases and held-out inputs. Complete the chapters 16–20 review. |

Use the official guides for the framework behavior taught in these chapters. The sequence and assignments are original to this course. [LangChain agents](https://docs.langchain.com/oss/python/langchain/agents) · [Retrieval](https://docs.langchain.com/oss/python/deepagents/retrieval) · [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview) · [LangSmith evaluation](https://docs.langchain.com/langsmith/evaluation)

### Final projects

Each project starts with an empty code workspace, a brief, sample data, and observable acceptance criteria. The learner chooses the file structure, architecture, and implementation. A reference solution is available on request.

| Project | First release | Change request and evidence |
| --- | --- | --- |
| Documentation assistant | Answer from a local collection, cite passages, and recognize missing information. | Add a newer document that contradicts an older one. Find which passages were retrieved, define how to prefer the current source, and verify both answerable and unanswerable cases on unfamiliar questions. |
| Support agent | Look up an order, propose a change, obtain approval, and resume after restart. | Replay an approval after a simulated interruption. Prove from the order history that the action happens once and that a rejected edit leaves the order intact. |
| Triage system | Route requests, build a labeled dataset, and use traces to explain classification errors. | Introduce a new request category. Compare both revisions on held-out cases, show errors by category, and justify a quality and latency trade-off. |

**Project rubric.** Publish the following criteria with each brief. Each criterion has its own evidence and feedback. Keep the first submission and the revision available side by side.

| Criterion | Evidence for meeting it | How it is reviewed |
| --- | --- | --- |
| Functional correctness | The submitted system handles the stated success and edge cases on fresh fixtures. | Automated behavior checks. |
| Diagnosis and recovery | The learner reproduces a failure and supplies a regression test that fails on the original and passes on the repair. | Local runner checks both revisions. |
| Design judgment | The learner states a constraint, compares two plausible choices, cites a result that favors their choice, and names a condition that would reverse it. | Self-review against an annotated example. For retrieval, “chunk size matters” needs evidence. A comparison showing a lost passage, before-and-after results, and a latency cost meets the criterion. |
| Transfer | The revised application meets the change request and still passes the earlier acceptance cases. | Run new and previous fixtures, and attach the learner’s explanation of the change. |

## 5. Delivery milestones

| Order | Deliverable | Acceptance check |
| --- | --- | --- |
| 1 | Local launcher, learner profile, dashboard, and course structure | Open the dashboard, inspect the outcomes, skip the diagnostic or follow one refresher, then start the first lesson without a provider key. |
| 2 | Editor, local execution, feedback, and persistence | Stop a run, trigger a setup error and a learner-code failure, use a hint, inspect the solution, pass with help, and restart. Verify the original work, completion tick, and evidence for the attempt. |
| 3 | First complete LangChain chapter and learner pilot | Finish the lessons, chapter quiz, and assignment. In a later session, resume saved work and try a fresh task. Verify that help on the first task leaves independent evidence available on the second. Record where the learner needed guidance and retest the revised lesson. Offer a separate live run with the learner’s key. |
| 4 | Remaining chapters, block reviews, and final projects | Deliver one block of five at a time. Verify objective coverage, alternate valid solutions, and informative failures. For each capstone, run both revisions, review the decision against the rubric, and verify the new requirement alongside earlier behavior. |

The course format should carry the information these features need. Give each lesson its prerequisites, target skills, official sources, worked example, exercise contract, fixture variants, misconception-specific feedback, hint sequence, reference solution, and later practice links. Let each chapter declare its quiz, pass rule, cumulative assignment, and the earlier skills it revisits. Keep records keyed by stable IDs as wording or chapter order evolves. When an assessment changes materially, retain the learner’s original work and show which revision produced the result.

For later topics, add a course folder under `src/courses/`, register it in the catalog, and ship the updated app. Each course declares its runtime, dependencies, difficulty levels, and official documentation. Add a runtime when a course needs it. The candidate topics after LangChain are Python, scikit-learn, PyTorch, Angular, TypeScript, C#, .NET, NumPy, and pandas. The dedicated Python course covers the language itself. Its libraries and frameworks have their own courses.
