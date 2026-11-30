import React, { useEffect, useState } from "react";
import { ArrowRight, BookOpen, CheckCircle2, ChevronRight, Download, FileSpreadsheet, Lightbulb, ListChecks, MessageCircle } from "lucide-react";
import { api, lessonPath } from "./api";
import { LessonTutor } from "./lesson-tutor";
import { NotebookButton } from "./notebook";
import { Dialog, InlineText, Problem } from "./shared";
import "./application-lesson.css";

function downloadTable(asset) {
  const quote = value => '"' + String(value).replaceAll('"', '""') + '"';
  const table = asset.rows.map(row => row.map(quote).join(",")).join("\r\n");
  const url = URL.createObjectURL(new Blob(["\ufeff", table, "\r\n"], { type: "text/csv;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = asset.name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function TablePreview({ asset }) {
  const [header, ...rows] = asset.rows;
  return <div className="activity-table"><table aria-label={asset.name}><thead><tr>
    {header.map((cell, i) => <th key={i} scope="col">{cell}</th>)}
  </tr></thead><tbody>{rows.slice(0, 6).map((row, i) => <tr key={i}>{row.map((cell, j) => <td key={j}>{cell}</td>)}</tr>)}</tbody></table></div>;
}

function assetUrl(courseId, asset) {
  return "/api/courses/" + encodeURIComponent(courseId) + "/assets/" +
    asset.path.split("/").map(encodeURIComponent).join("/");
}

function AssetDownload({ courseId, asset }) {
  return <a className="button outline" href={assetUrl(courseId, asset)} download>
    <Download size={15}/>{asset.label || asset.path}</a>;
}

function VisualComparison({ courseId, asset }) {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState("");
  const [error, setError] = useState("");
  useEffect(() => {
    if (!file) { setPreview(""); return; }
    const url = URL.createObjectURL(file);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);
  return <div className="visual-comparison">
    <label className="activity-file">Compare a screenshot of your work
      <input type="file" accept="image/png,image/jpeg,image/webp" onChange={e => {
        const image = e.target.files[0];
        const valid = !image || (["image/png", "image/jpeg", "image/webp"].includes(image.type) && image.size <= 10 * 1024 * 1024);
        setError(valid ? "" : "Choose a PNG, JPEG or WebP up to 10 MiB.");
        setFile(valid ? image : null);
      }}/>
    </label>
    {error && <Problem>{error}</Problem>}
    <div className="comparison-figures">
      <figure><figcaption>Course reference</figcaption><a href={assetUrl(courseId, asset)} target="_blank" rel="noreferrer">
        <img src={assetUrl(courseId, asset)} alt={asset.label}/></a></figure>
      {preview && <figure><figcaption>Your screenshot · browser preview</figcaption><a href={preview} target="_blank" rel="noreferrer"><img src={preview} alt="Your selected screenshot"/></a></figure>}
    </div>
  </div>;
}

export function ApplicationLesson({ id, data, go, refresh, record }) {
  const { lesson } = record, { activity } = lesson;
  const base = lessonPath(data.course.id, id);
  const chapter = data.course.chapters.find(item => item.lessons.some(l => l.id === id));
  const position = chapter.lessons.findIndex(item => item.id === id);
  const nextLesson = chapter.lessons[position + 1];
  const nextChapter = data.course.chapters[data.course.chapters.indexOf(chapter) + 1];
  const nextAssessment = chapter.assessments.find(item => item.kind ===
    (lesson.kind === "assignment" ? "review" : "quiz"));
  const nextQuiz = nextAssessment && (!nextLesson || nextLesson.kind === "assignment");
  const next = nextQuiz ? "quiz/" + nextAssessment.id : nextLesson ? "lesson/" + nextLesson.id :
    nextChapter?.lessons[0] ? "lesson/" + nextChapter.lessons[0].id : "syllabus";
  const nextLabel = nextQuiz ? nextAssessment.title : nextLesson?.title || nextChapter?.title || "Course outline";
  const fileTask = activity.type === "csv-table";
  const [file, setFile] = useState(null);
  const [checked, setChecked] = useState(() => activity.criteria.map(() => !fileTask && record.completed));
  const [help, setHelp] = useState(record.seenHints || []);
  const [solution, setSolution] = useState(null);
  const [completed, setCompleted] = useState(record.completed);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [tutor, setTutor] = useState(false);
  const [setup, setSetup] = useState(false);

  async function handle(action) {
    setBusy(true);
    setError("");
    try { await action(); }
    catch (e) { setError(e.message); }
    finally { setBusy(false); }
  }

  function getHelp(kind) {
    return handle(async () => {
      const reply = await api(base + "/help", "POST", { kind });
      if (kind === "hint") setHelp(previous => [...previous, reply.hint]);
      else setSolution(reply);
    });
  }

  function submit(event) {
    event.preventDefault();
    return handle(async () => {
      if (fileTask && (!file || file.size > 131072)) throw new Error("Choose a UTF-8 CSV up to 128 KiB.");
      const payload = fileTask ? { text: await file.text() } : { checked };
      const reply = await api(base + "/activity", "POST", payload);
      setResult(reply);
      setCompleted(reply.completed);
      await refresh();
    });
  }

  return <main className="page lesson-page lesson-studio application-lesson">
    <nav className="crumbs" aria-label="Lesson location"><button onClick={() => go("syllabus")}><BookOpen size={15}/>{data.course.title}</button>
      <ChevronRight size={14}/><span>{chapter.title}</span></nav>
    <div className="lesson-title"><div>
      <div className="lesson-position">{lesson.kind === "assignment" ? "Chapter project" : "Lesson " + (position + 1)} / {chapter.level}</div>
      <h1>{lesson.title}</h1><p className="lesson-objective">{lesson.objective}</p>
      <NotebookButton courseId={data.course.id} lessonId={id}/>
    </div>{completed && <span className="passed-chip"><CheckCircle2 size={16}/>Completed</span>}</div>
    <div className="application-grid">
      <article className="activity-card">
        <div className="activity-tabs" role="group" aria-label="Lesson panel">
          <button onClick={() => setTutor(false)} aria-pressed={!tutor}><BookOpen size={16}/>Lesson notes</button>
          <button onClick={() => setTutor(true)} aria-pressed={tutor}><MessageCircle size={16}/>Ask tutor</button>
        </div>
        <LessonTutor courseId={data.course.id} lessonId={id} visible={tutor} liveAvailable={data.liveAvailable} onSetup={() => setSetup(true)}/>
        {!tutor && <div className="activity-body"><h2>How it works</h2>
          {lesson.explanation.map((item, i) => <p key={i}><InlineText>{item}</InlineText></p>)}
          <h2>In {activity.application}</h2><ol>{lesson.taskSteps.map((item, i) => <li key={i}><InlineText>{item}</InlineText></li>)}</ol>
          <a href={lesson.source.url} target="_blank" rel="noreferrer">{lesson.source.label} ↗</a>
        </div>}
      </article>
      <section className="activity-card" aria-label="Your activity">
        <div className="activity-heading"><FileSpreadsheet size={19}/><span>{activity.application}</span></div>
        <div className="activity-body"><h2>Your task</h2><p>{lesson.task}</p>
          {activity.starterFile && <>
            <TablePreview asset={activity.starterFile}/>
            <button className="button outline" onClick={() => downloadTable(activity.starterFile)}><Download size={15}/>Download starter CSV</button>
          </>}
          {activity.starterAsset && <AssetDownload courseId={data.course.id} asset={activity.starterAsset}/>}
          <form onSubmit={submit}>
            <h3>{fileTask ? "Check your file" : "Review your work"}</h3>
            {fileTask ? <><ul>{activity.criteria.map(item => <li key={item}>{item}</li>)}</ul>
              <label className="activity-file">Your exported CSV (UTF-8, up to 128 KiB)
                <input type="file" accept=".csv,text/csv" onChange={event => { setFile(event.target.files[0] || null); setResult(null); }}/>
              </label></> : <fieldset><legend>Confirm each observation in your application.</legend>
              {activity.criteria.map((item, i) => <label key={i} className="activity-observation"><input type="checkbox" checked={checked[i]}
                onChange={event => { setChecked(checked.map((v, j) => i === j ? event.target.checked : v)); setResult(null); }}/>{item}</label>)}</fieldset>}
            <button className="button primary" disabled={busy || (fileTask ? !file : !checked.every(Boolean))}>
              <ListChecks size={16}/>{fileTask ? "Check my file" : "Record self-review"}
            </button>
          </form>
          {result && <section className="activity-feedback" role="status"><strong>{fileTask ?
            (result.passed ? "File checks passed" : "Revise your file and try again") : "Self-review recorded"}</strong>
            {result.results.map(row => <p key={row.label}><b>{row.passed ? "Passed" : "Check"} · {row.label}</b>{!row.passed && " — " + row.detail}</p>)}</section>}
          <div className="activity-help">
            <button className="button outline" disabled={busy || help.length >= lesson.hintCount} onClick={() => getHelp("hint")}><Lightbulb size={15}/>Next hint</button>
            <button className="button outline" disabled={busy} onClick={() => solution ? setSolution(null) : getHelp("solution")}>{solution ? "Hide reference" : "Show reference"}</button>
          </div>
          {help.length > 0 && <ol aria-label="Hints">{help.map((hint, i) => <li key={i}>{hint}</li>)}</ol>}
          {solution && <section className="activity-reference"><h3>Reference outcome</h3><p>{solution.solution}</p>
            {solution.referenceAsset && (/\.(png|jpe?g|webp)$/i.test(solution.referenceAsset.path)
              ? <VisualComparison courseId={data.course.id} asset={solution.referenceAsset}/>
              : <AssetDownload courseId={data.course.id} asset={solution.referenceAsset}/>)}
            {solution.referenceFile && <><TablePreview asset={solution.referenceFile}/><button className="button outline" onClick={() => downloadTable(solution.referenceFile)}>
              <Download size={15}/>Download reference CSV</button></>}</section>}
          {error && <Problem>{error}</Problem>}
        </div>
      </section>
    </div>
    <div className="activity-navigation"><button className="button primary" onClick={() => go(next)}>{nextLabel}<ArrowRight size={15}/></button></div>
    {setup && <Dialog title="Set up OpenAI" onClose={() => setSetup(false)}><h2>Connect the lesson tutor</h2>
      <p>Set OPENAI_API_KEY in your local .env file, run docker compose up -d and refresh this page.</p></Dialog>}
  </main>;
}
