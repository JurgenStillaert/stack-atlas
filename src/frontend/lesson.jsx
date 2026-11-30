import React, { useEffect, useImperativeHandle, useRef, useState } from "react";
import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  Check,
  CheckCircle2,
  ChevronRight,
  Code2,
  Copy,
  ExternalLink,
  FileCode2,
  GripVertical,
  Lightbulb,
  ListChecks,
  Maximize2,
  MessageCircle,
  Minimize2,
  Play,
  Radio,
  Square,
  Terminal,
} from "lucide-react";
import { api, lessonPath } from "./api";
import { draftWriter, useActiveWriter } from "./drafts";
import { FixturePlayground, InputPlayground } from "./input-playground";
import { CheckReport } from "./check-report";
import { Dialog, InlineText, Pending, Problem } from "./shared";
import "./lesson-studio.css";
import { SuccessCriteria } from "./success-criteria";
import { Prediction } from "./prediction";
import { SolutionComparison } from "./solution-comparison";
import { NotebookButton } from "./notebook";
import { LessonTutor } from "./lesson-tutor";
import { ApplicationLesson } from "./application-lesson";

function PythonEditor({ initialCode, placeholder, editorRef, writer, onRun }) {
  const el = useRef(null),
    fallback = useRef(null),
    instance = useRef(null),
    run = useRef(onRun);
  run.current = onRun;
  const [ready, setReady] = useState(false),
    [unavailable, setUnavailable] = useState(false);
  useEffect(() => {
    let active = true;
    import("./editor")
      .then(({ mountEditor }) => {
        if (!active) return;
        instance.current = mountEditor(
          el.current,
          writer.value(),
          placeholder,
          (v) => writer.update(v),
          () => run.current(),
        );
        setReady(true);
      })
      .catch(() => setUnavailable(true));
    return () => {
      active = false;
      instance.current?.dispose();
      instance.current = null;
    };
  }, [writer, placeholder]);
  useImperativeHandle(editorRef, () => ({
    focus() {
      if (instance.current) instance.current.focus();
      else fallback.current?.focus();
    },
  }), []);
  return (
    <div className="editor-host">
      <div ref={el} className="monaco-mount" aria-hidden={!ready} />
      {!ready && (
        <textarea
          ref={fallback}
          aria-label="Python exercise editor"
          placeholder={placeholder}
          className="fallback-editor"
          spellCheck="false"
          defaultValue={initialCode}
          onChange={(e) => writer.update(e.target.value)}
          onKeyDown={(e) => {
            if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
              e.preventDefault();
              run.current();
            }
          }}
        />
      )}
      {unavailable && <span className="editor-notice">Text editor active</span>}
    </div>
  );
}

function Paragraphs({ text }) {
  return (Array.isArray(text) ? text : [text]).filter(Boolean).map((line, i) =>
    <p key={i}><InlineText>{line}</InlineText></p>
  );
}

function StarterDialog({ code, onClose }) {
  const [status, setStatus] = useState("");
  const source = useRef(null);
  async function copy() {
    try {
      await navigator.clipboard.writeText(code);
      setStatus("Starter code copied.");
    } catch {
      const range = document.createRange();
      range.selectNodeContents(source.current);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      setStatus("The starter code is selected. Use your device’s Copy command.");
    }
  }
  return <Dialog title="Starter code" onClose={onClose}>
    <h2>Starter code</h2>
    <p className="muted">Copy any lines you need into your draft.</p>
    <pre className="starter-source" tabIndex={0}><code ref={source}>{code}</code></pre>
    <button className="button outline small" onClick={copy}><Copy size={15} /> Copy starter code</button>
    {status && <p role="status">{status}</p>}
  </Dialog>;
}

function Splitter({ work, split, setSplit }) {
  const change = (coordinate) => {
    const rect = work.current.getBoundingClientRect();
    setSplit(
      Math.max(29, Math.min(62, ((coordinate - rect.left) * 100) / rect.width)),
    );
  };
  return (
    <div
      className="splitter"
      role="separator"
      tabIndex="0"
      aria-label="Resize explanation and editor"
      aria-orientation="vertical"
      aria-valuemin={29}
      aria-valuemax={62}
      aria-valuenow={Math.round(split)}
      onPointerDown={(e) => {
        e.currentTarget.setPointerCapture(e.pointerId);
        change(e.clientX);
      }}
      onPointerMove={(e) => {
        if (e.currentTarget.hasPointerCapture(e.pointerId)) change(e.clientX);
      }}
      onKeyDown={(e) => {
        if (["ArrowLeft", "ArrowRight"].includes(e.key)) {
          e.preventDefault();
          setSplit((s) =>
            Math.min(62, Math.max(29, s + (e.key === "ArrowRight" ? 2 : -2))),
          );
        }
      }}
    >
      <GripVertical size={15} />
    </div>
  );
}

export function Lesson({ id, data, go, refresh }) {
  const [record, setRecord] = useState(null),
    [loadError, setLoadError] = useState("");
  useEffect(() => {
    let active = true;
    api(lessonPath(data.course.id, id))
      .then((r) => {
        if (active) setRecord(r);
      })
      .catch((e) => {
        if (active) setLoadError(e.message);
      });
    return () => {
      active = false;
    };
  }, [data.course.id, id]);
  if (loadError)
    return (
      <main className="page">
        <Problem>{loadError}</Problem>
        <button className="backlink" onClick={() => go("syllabus")}>
          Return to course outline
        </button>
      </main>
    );
  if (!record)
    return (
      <main>
        <Pending label="Opening lesson…" />
      </main>
    );
  if (record.lesson.activity)
    return <ApplicationLesson id={id} data={data} go={go} refresh={refresh} record={record}/>;
  return (
    <LessonWorkspace
      id={id}
      data={data}
      go={go}
      refresh={refresh}
      record={record}
    />
  );
}

function LessonWorkspace({ id, data, go, refresh, record }) {
  const { lesson } = record;
  const initialCode = record.draft ?? lesson.starter ?? "";
  const [saved, setSaved] = useState("Saved"),
    [error, setError] = useState(""),
    [completed, setCompleted] = useState(record.completed);
  const [writer] = useState(() =>
    draftWriter(data.course.id, id, initialCode, record.draftRevision, setSaved),
  );
  const [hints, setHints] = useState(record.seenHints || []),
    [helpBusy, setHelpBusy] = useState(false),
    [solution, setSolution] = useState(null);
  const [showSolution, setShowSolution] = useState(false),
    [run, setRun] = useState(null),
    [runBusy, setRunBusy] = useState(false);
  const [full, setFull] = useState(false),
    [split, setSplit] = useState(42),
    [panel, setPanel] = useState("exercise"),
    [starterOpen, setStarterOpen] = useState(false),
    [exampleResult, setExampleResult] = useState(null),
    [liveSetup, setLiveSetup] = useState(false);
  const pane = useRef(null),
    editor = useRef(null),
    practice = useRef(null),
    work = useRef(null),
    output = useRef(null),
    here = useRef(true),
    activeRun = useRef(null);
  const chapter = data.course.chapters.find((c) =>
    c.lessons.some((l) => l.id === id),
  );
  const lessons = chapter?.lessons || [],
    index = lessons.findIndex((l) => l.id === id);
  const assignment = lesson.kind === "assignment";
  const capstone = ["project", "revision"].includes(lesson.kind);
  const regular = lessons.filter((item) => !["assignment", "project", "revision"].includes(item.kind));
  const followingChapter = data.course.chapters[data.course.chapters.indexOf(chapter) + 1];
  const nextLesson = lessons[index + 1] || (assignment ? followingChapter?.lessons[0] : null);
  const assessment = chapter.assessments.find((item) => item.kind === (assignment ? "review" : "quiz"));
  const showQuiz = assessment && (assignment || nextLesson?.kind === "assignment" || !nextLesson);
  const next = showQuiz ? "quiz/" + assessment.id : nextLesson ? "lesson/" + nextLesson.id : "syllabus";
  const nextLabel = showQuiz ? assessment.title : nextLesson
    ? (assignment ? followingChapter?.title : capstone ? nextLesson.title : "Next lesson")
    : "Course outline";
  useEffect(() => {
    here.current = true;
    const unregister = useActiveWriter(writer);
    const pageHide = () => writer.onPageHide();
    const leave = (e) => {
      if (writer.dirty()) {
        writer.onPageHide();
        e.preventDefault();
        e.returnValue = "";
      }
    };
    window.addEventListener("pagehide", pageHide);
    window.addEventListener("beforeunload", leave);
    return () => {
      here.current = false;
      unregister();
      window.removeEventListener("pagehide", pageHide);
      window.removeEventListener("beforeunload", leave);
      writer.flush().catch(pageHide);
    };
  }, [writer]);
  useEffect(() => {
    function esc(e) {
      if (e.key === "Escape") setFull(false);
    }
    if (full) {
      document.body.classList.add("editor-open");
      window.addEventListener("keydown", esc);
    }
    return () => {
      document.body.classList.remove("editor-open");
      window.removeEventListener("keydown", esc);
    };
  }, [full]);
  useEffect(() => {
    if (output.current && run?.status === "running")
      output.current.scrollTop = output.current.scrollHeight;
  }, [run?.output]);
  useEffect(() => {
    if (!record.activeRunId) return;
    activeRun.current = record.activeRunId;
    setRunBusy(true);
    monitor(record.activeRunId, record.activeRunMode)
      .catch((e) => {
        if (here.current) setError(e.message);
      })
      .finally(() => {
        activeRun.current = null;
        if (here.current) setRunBusy(false);
      });
  }, []);
  async function monitor(runId, mode) {
    while (true) {
      const state = await api("/runs/" + encodeURIComponent(runId));
      if (here.current) {
        setRun(state);
        if (mode === "example") setExampleResult(state);
      }
      if (state.status !== "running") {
        if (state.status === "passed" && here.current) setCompleted(true);
        await refresh();
        return;
      }
      await new Promise((resolve) => setTimeout(resolve, 400));
    }
  }
  async function execute(mode, preview) {
    if (activeRun.current || runBusy) return;
    activeRun.current = "starting";
    setRunBusy(true);
    setError("");
    setRun({ status: "running", output: "" });
    try {
      let payload = { mode };
      if (mode === "example") {
        setExampleResult({ status: "running", output: "" });
      } else {
        await writer.flush();
        payload = {
          mode,
          code: writer.value(),
          baseRevision: writer.revision(),
          ...(preview ? { preview } : {}),
        };
      }
      const started = await api(lessonPath(data.course.id, id) + "/runs", "POST", payload);
      activeRun.current = started.id;
      await monitor(started.id, mode);
    } catch (e) {
      if (here.current) {
        setError(e.message);
        setRun({ status: "error", output: e.message });
        if (mode === "example") setExampleResult({ status: "error", output: e.message });
      }
    } finally {
      activeRun.current = null;
      if (here.current) setRunBusy(false);
    }
  }
  async function stop() {
    if (!activeRun.current || activeRun.current === "starting") return;
    try {
      const state = await api(
        "/runs/" + encodeURIComponent(activeRun.current) + "/stop",
        "POST",
      );
      if (here.current) setRun(state);
    } catch (e) {
      setError(e.message);
    }
  }
  async function help(kind) {
    setHelpBusy(true);
    setError("");
    try {
      if (kind === "solution" && solution !== null) {
        setShowSolution((s) => !s);
        return;
      }
      const answer = await api(lessonPath(data.course.id, id) + "/help", "POST", { kind });
      if (kind === "hint" && answer.hint)
        setHints((list) =>
          list.includes(answer.hint) ? list : [...list, answer.hint],
        );
      if (kind === "solution") {
        setSolution(answer.solution);
        setShowSolution(true);
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setHelpBusy(false);
    }
  }
  async function leave(target) {
    try {
      await writer.flush();
      go(target);
    } catch (e) {
      setError("Your work could not be saved. " + e.message);
    }
  }
  function downloadDraft() {
    const url = URL.createObjectURL(
      new Blob([writer.value()], { type: "text/x-python" }),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = "main.py";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  function focusEditor() {
    pane.current?.scrollIntoView({ block: "start" });
    editor.current?.focus();
  }
  function openTask() {
    setPanel("exercise");
    requestAnimationFrame(() => {
      practice.current?.focus();
      practice.current?.scrollIntoView({ block: "start" });
    });
  }
  const status =
    {
      running: "Running…",
      passed: "Checks passed",
      failed: "Check failed",
      finished: "Finished",
      stopped: "Stopped",
      error: "Execution error",
    }[run?.status] || "Ready";
  return (
    <main className="page lesson-page lesson-studio">
      <nav className="crumbs" aria-label="Lesson location">
        <button onClick={() => leave("syllabus")}>
          <BookOpen size={15} />
          {data.course.title}
        </button>
        <ChevronRight size={14} />
        <span>{chapter?.title}</span>
      </nav>
      <div className="lesson-title">
        <div>
          <div className="lesson-position">
            {capstone ? (lesson.kind === "revision" ? "Project change request" : "Final project") : assignment
              ? "Chapter project"
              : `Lesson ${index + 1} of ${regular.length}`}
            {chapter?.level && <><span aria-hidden="true">/</span>{chapter.level}</>}
          </div>
          <h1>{lesson.title}</h1>
          <p className="lesson-objective"><InlineText>{lesson.objective}</InlineText></p>
          <NotebookButton courseId={data.course.id} lessonId={id} />
          <button className="studio-jump" onClick={openTask}><ListChecks size={15} /> Jump to exercise</button>
          <button className="studio-jump" onClick={focusEditor}><Code2 size={15} /> Jump to editor</button>
        </div>
        {completed && (
          <span className="passed-chip">
            <CheckCircle2 size={16} />
            Completed
          </span>
        )}
      </div>
      {error && <Problem>{error}</Problem>}
      {saved === "Draft conflict" && (
        <Problem>
          Another tab saved newer code.{" "}
          <button onClick={downloadDraft}>Download this draft</button> before
          you{" "}
          <button onClick={() => writer.reloadSaved()}>
            load the other tab’s version
          </button>
          .
        </Problem>
      )}
      <article className="lesson-reading instruction-copy" aria-labelledby="concept-title">
        <header className="reading-heading">
          <h2 id="concept-title">How it works</h2>
          {lesson.source?.url && <a href={lesson.source.url} target="_blank" rel="noreferrer" title={lesson.source.label}>
            Official docs <ExternalLink size={14} /></a>}
        </header>
        <div className="concept-text"><Paragraphs text={lesson.explanation} /></div>
        {lesson.example && <section className="reading-example" aria-labelledby="worked-example-title">
          <div className="example-heading">
            <h2 id="worked-example-title">Worked example</h2>
            <button className="text-action" disabled={runBusy} onClick={() => execute("example")}>
              <Play size={14} /> Run example
            </button>
          </div>
          <div className={"example-walkthrough" + (lesson.exampleExplanation ? " has-explanation" : "")}>
            <pre className="example" tabIndex={0}><code>{lesson.example}</code></pre>
            {lesson.exampleExplanation && <div className="example-explanation">
              <h3>Follow the example</h3><Paragraphs text={lesson.exampleExplanation} />
            </div>}
          </div>
          {exampleResult && <div className="example-result" role="status">
            <h3>Example output</h3>
            <pre>{exampleResult.output || (exampleResult.status === "running" ? "Running…" : "No printed output.")}</pre>
          </div>}
          <Prediction prediction={lesson.prediction} busy={runBusy} runExample={() => execute("example")} />
        </section>}
      </article>
      <div className="work-grid" ref={work} style={{ "--split": split + "%" }}>
        <article className="instructions">
          <div className="pane-label">
            <div className="lesson-pane-options" role="group" aria-label="Lesson panel">
              <button type="button" aria-pressed={panel === "exercise"} aria-controls="exercise-instructions"
                onClick={() => setPanel("exercise")}>
                <ListChecks size={16} /> Exercise
              </button>
              <button type="button" aria-pressed={panel === "notes"} aria-controls="lesson-notes"
                onClick={() => setPanel("notes")}>
                <BookOpen size={16} /> Lesson notes
              </button>
              <button type="button" aria-pressed={panel === "tutor"} aria-controls="lesson-tutor"
                onClick={() => setPanel("tutor")}>
                <MessageCircle size={16} /> Ask tutor
              </button>
            </div>
          </div>
          <div className="instruction-copy" id="lesson-notes" hidden={panel !== "notes"}>
            {panel === "notes" && <>
              <h2>{lesson.title}</h2>
              <Paragraphs text={lesson.explanation} />
              {lesson.example && <details className="success-criteria"><summary>Revisit the worked example</summary>
                <pre className="example"><code>{lesson.example}</code></pre>
                <Paragraphs text={lesson.exampleExplanation} />
              </details>}
            </>}
          </div>
          <LessonTutor courseId={data.course.id} lessonId={id} visible={panel === "tutor"}
            liveAvailable={data.liveAvailable} getCode={writer.value} onSetup={() => setLiveSetup(true)} />
          <div className="instruction-copy" id="exercise-instructions" hidden={panel !== "exercise"}>
            <section className="task-brief">
              <div><Code2 size={17} /><h2 ref={practice} tabIndex={-1}>Your task</h2></div>
              <p><InlineText>{lesson.task}</InlineText></p>
              {lesson.taskSteps?.length > 0 && <ol className="task-steps">{lesson.taskSteps.map((step, i) =>
                <li key={i}><InlineText>{step}</InlineText></li>
              )}</ol>}
            </section>
            <div className="task-editor-actions">
              <button className="button primary small" onClick={focusEditor}><Code2 size={15} /> Open editor</button>
              {lesson.starter && <button className="text-action" onClick={() => setStarterOpen(true)}>View starter code</button>}
            </div>
            {(lesson.expectedResult || lesson.inputs?.length > 0) && <section className="expected-result">
              <h3>Expected result</h3>
              {lesson.expectedResult ? <Paragraphs text={lesson.expectedResult} /> :
                <pre className="example"><code>{lesson.inputs[0]}</code></pre>}
            </section>}
            <SuccessCriteria criteria={lesson.criteria} />
            {lesson.inputs?.length > (lesson.expectedResult ? 0 : 1) && <details className="success-criteria">
              <summary>Example inputs and outputs</summary>
              {lesson.inputs.slice(lesson.expectedResult ? 0 : 1).map((item, i) =>
                <pre className="example" key={i}><code>{item}</code></pre>
              )}
            </details>}
            {lesson.rubric?.length > 0 && <section><h3>Project rubric</h3>
              <ul>{lesson.rubric.map(item => <li key={item}><InlineText>{item}</InlineText></li>)}</ul>
            </section>}
            {record.previousRelease && <details className="success-criteria">
              <summary>Your first release</summary>
              {record.previousRelease.draft ? <pre className="example"><code>{record.previousRelease.draft}</code></pre>
                : <p>Your first release is still empty.</p>}
              <button className="text-action" onClick={() => leave("lesson/" + record.previousRelease.id)}>
                Open {record.previousRelease.title}
              </button>
            </details>}
            <div className="help-actions">
              <button
                className="button outline small"
                disabled={
                  helpBusy || hints.length >= (lesson.hintCount ?? Infinity)
                }
                onClick={() => help("hint")}
              >
                <Lightbulb size={15} />
                {hints.length ? "Next hint" : "Get a hint"}
              </button>
              <button
                className="text-action"
                disabled={helpBusy}
                onClick={() => help("solution")}
              >
                Show solution
              </button>
            </div>
            {hints.map((t, i) => (
              <p className="hint" key={i}>
                <strong>Hint {i + 1}</strong> <InlineText>{t}</InlineText>
              </p>
            ))}
            {showSolution && (
              <SolutionComparison draft={writer.value()} solution={solution}
                onClose={() => setShowSolution(false)} onDownload={downloadDraft} />
            )}
          </div>
        </article>
        <Splitter work={work} split={split} setSplit={setSplit} />
        <section
          ref={pane}
          className={"code-pane " + (full ? "workspace-full" : "")}
          aria-label="Coding workspace"
          tabIndex={-1}
        >
          <div className="editor-header">
            <span className="studio-file">
              <FileCode2 size={16} /> main.py
            </span>
            <div>
              <span className="studio-language">Python</span>
              <button
                className="save-state"
                onClick={() => writer.flush().catch((e) => setError(e.message))}
                title="Save current work"
              >
                {saved === "Saved" && <Check size={13} />} {saved}
              </button>
              <button
                className="editor-icon"
                aria-label={full ? "Exit fullscreen" : "Enter fullscreen"}
                onClick={() => setFull(!full)}
              >
                {full ? <Minimize2 size={16} /> : <Maximize2 size={16} />}
              </button>
            </div>
          </div>
          <PythonEditor
            writer={writer}
            initialCode={initialCode}
            placeholder={lesson.editorPlaceholder || "# TODO: Write your Python code here."}
            editorRef={editor}
            onRun={() => execute("run")}
          />
          <div className="editor-tools">
            <div className="actions">
              {runBusy ? (
                <button className="button editor-run" onClick={stop}>
                  <Square size={13} /> Stop
                </button>
              ) : (
                <button
                  className="button editor-run"
                  title="Ctrl or Command + Enter"
                  onClick={() => execute("run")}
                >
                  <Play size={14} /> Run
                </button>
              )}
              <button
                className="button editor-check"
                disabled={runBusy}
                onClick={() => execute("check")}
              >
                <ListChecks size={16} /> Check exercise
              </button>
            </div>
            {lesson.previewKind === "chat" && data.liveExercisesAllowed && <button
              className="editor-live"
              disabled={runBusy}
              onClick={() =>
                data.liveAvailable ? execute("live") : setLiveSetup(true)
              }
              title={
                data.liveAvailable
                  ? "Run with your configured provider key"
                  : "Set up a live provider"
              }
            >
              <Radio size={15} />{" "}
              {data.liveAvailable ? "Run with live model" : "Set up live model"}
            </button>}
          </div>
          {lesson.previewKind === "chat" && <InputPlayground multiple={lesson.multipleQuestions} sample={lesson.samplePreview} busy={runBusy} onRun={(preview) => execute("run", preview)} />}
          {Array.isArray(lesson.sampleArgs) && <FixturePlayground sampleArgs={lesson.sampleArgs} busy={runBusy} onRun={(preview) => execute("run", preview)} />}
          <div className="console-caption">
            <span>
              <Terminal size={15} /> Output
            </span>
            <strong className={run?.status || ""} aria-live="polite">
              {status}
            </strong>
          </div>
          <CheckReport cases={run?.cases}>
          <pre
            ref={output}
            className="console"
            tabIndex={0}
            aria-label="Execution output"
          >
            {run?.output ||
              (runBusy
                ? "Waiting for Python…"
                : "Run your code to see its output.")}
          </pre>
          </CheckReport>
        </section>
      </div>
      <div className="lesson-footer">
        <button className="text-action" onClick={() => leave("syllabus")}>
          <ArrowLeft size={15} /> Course outline
        </button>
        <button className="button primary" onClick={() => leave(next)}>
          {nextLabel}
          <ArrowRight size={15} />
        </button>
      </div>
      {starterOpen && <StarterDialog code={lesson.starter} onClose={() => setStarterOpen(false)} />}
      {liveSetup && (
        <Dialog title="Set up a live model" onClose={() => setLiveSetup(false)}>
          <div className="dialog-symbol">
            <Radio />
          </div>
          <h2>Set up a live model</h2>
          <p className="muted">
            Set <code>OPENAI_API_KEY</code> in your local environment or in the
            project’s <code>.env</code> file. Run{" "}
            <code>docker compose up -d</code> again, then refresh this page.
          </p>
          <p className="live-note">
            The tutor and live exercise runs use your OpenAI account. The tutor
            includes your draft when you select Include editor code. Run and
            Check exercise use the local test model.
          </p>
        </Dialog>
      )}
    </main>
  );
}
