# Create a Stack Atlas course

Open this repository in Codex, replace the two values, and send this message.

```text
Use docs/course-prompt.md to build the course in this Stack Atlas project.
Topic: <topic>
Official documentation start URL: <url>
```

## Instructions for Codex

Implement a complete, English-language course for the supplied topic. Work in the existing local Docker app. Add code and course material under `src/` and the course plan under `docs/`. If the topic already exists, extend that course using its existing identifiers. Carry the work through implementation and testing. Make ordinary curriculum and runtime decisions from the topic, the official documentation and the project conventions.

### Establish the scope and sources

Read `docs/implementation-plan.md`, `docs/local-development.md` and an existing course. Open the supplied URL and follow official links to the relevant guides, tutorials, API references and migration notes. Choose a documented stable version compatible with the local runtime. Record the versions tested, verification date and a direct official section link for each lesson. Write original explanations, examples and exercises. If the supplied documentation is inaccessible, report exactly which material you could verify.

List the prerequisites and offer a short practical readiness check with targeted refreshers. Use the language and runtime indicated by the topic and docs. For LangChain, use Python. For a language course such as Python, teach the language in depth. For a framework or library, focus on using it to build, debug, test and maintain applications. Put background skills in the prerequisite list.

### Design for independent work

Create a plan in `docs/<course-slug>-curriculum.md`. Sequence chapters from foundations through intermediate, advanced and expert work. Give each chapter an observable outcome. Map each major skill to its introduction, later practice and an unfamiliar task that demonstrates independent use. Choose the number of chapters from the breadth of the topic.

Build and verify complete chapters in sequence. Each published lesson needs an objective, a worked example, a direct source, an exercise, observable success criteria, graded hints and a reference outcome. For programming topics, place the explanation alongside Monaco and progress from predicting code to writing and debugging it independently. For application topics, name the tested desktop version, supply original practice files, and describe actions using the application's own controls. Check an exported result where the outcome is measurable. For visual or procedural work, show the reference outcome and a self-review checklist. Use the lesson tutor in both workspaces.

Close **every chapter** with its own quiz and a larger practical assignment that combines current and earlier skills. Explain wrong answers and link back to the relevant lesson. After **each consecutive block of five chapters**, add a separate retrieval quiz covering all five chapters in that block. Finish with multiple challenging projects that start in an empty workspace. Give each a brief, acceptance cases, a rubric and a later change request that tests whether the learner can adapt their design.

### Integrate the course

Make the course installable from the local library. Reuse the app’s lesson, feedback, notebook, quiz and resume features. Keep lessons, assessments, drafts, tutor context and progress scoped to their course and chapter. Preserve existing links and saved work when introducing identifiers or migrations. Give each publication a version. Generate its downloadable ZIP and the public catalog with `python src/publish_catalog.py --output dist/catalog`.

Run exercises from the browser on the learner’s own machine. Use the runtime the examples actually require and pin compatible dependencies. Provide small local fixtures for automated checks. For courses using a paid provider, make live requests explicit and support local practice and grading without a provider key.

### Verify delivery

1. Run the worked examples. Check each grader with the reference solution, a different correct implementation and a plausible mistake. Verify that feedback identifies the failing behavior.
2. Check the curriculum against the published material, including each chapter’s quiz and assignment, every five-chapter review and all final projects. Only mark content as published when the learner can use it.
3. Run the relevant test suites and start the app with Docker Compose using an isolated Compose project and volume. In the browser, install the course, complete a practical task, request help, submit a quiz and resume after reloading. Verify that different chapters open their own assessments and switching courses preserves each course’s work. For file-based tasks, exercise the starter download, submission and reference outcome.
4. Report what the learner can open, the sources and versions verified, the tests run and any concrete gaps. Link directly to the course and its curriculum plan.
