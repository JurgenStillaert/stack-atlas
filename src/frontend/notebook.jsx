import React, { useEffect, useState } from "react";
import { ArrowLeft, BookMarked, BookOpen, Clock, Save } from "lucide-react";
import { api, coursePath } from "./api";
import { Dialog, Pending, Problem } from "./shared";
import "./notebook.css";

function noteDate(value) {
  return new Intl.DateTimeFormat("en", {dateStyle: "medium", timeStyle: "short"}).format(new Date(value));
}

function NotebookDialog({ courseId, lessonId, onClose, openLesson }) {
  const notebookPath = coursePath(courseId) + "/notebook";
  const [active, setActive] = useState(lessonId);
  const [notes, setNotes] = useState([]);
  const [saved, setSaved] = useState(null);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [latest, setLatest] = useState(null);
  const [discard, setDiscard] = useState(null);
  const [requestVersion, setRequestVersion] = useState(0);
  const dirty = saved !== null && draft !== saved.text;

  useEffect(() => {
    let current = true;
    setBusy(true);
    setError("");
    setSaved(null);
    setLatest(null);
    api(active ? notebookPath + "/" + encodeURIComponent(active) : notebookPath).then(result => {
      if (!current) return;
      if (active) {
        setSaved(result);
        setDraft(result.text);
      } else setNotes(result.notes);
    }).catch(e => {if (current) setError(e.message);})
      .finally(() => {if (current) setBusy(false);});
    return () => {current = false;};
  }, [active, notebookPath, requestVersion]);

  function leave(target) {
    if (dirty) setDiscard(() => target);
    else target();
  }

  async function save() {
    setBusy(true);
    setError("");
    try {
      const updated = await api(notebookPath + "/" + encodeURIComponent(active), "PUT",
        {text: draft, baseRevision: saved.revision});
      setSaved(updated);
      setLatest(null);
    } catch (e) {
      setError(e.message);
      if (e.status === 409) setLatest(e.detail.latest);
    } finally { setBusy(false); }
  }

  return <Dialog title="Lab notebook" onClose={() => leave(onClose)}>
    <div className="lab-notebook">
      <h2><BookMarked size={22} />Lab notebook</h2>
      {busy && !saved ? <Pending label="Opening notebook…" /> : null}
      {error && <Problem>{error}</Problem>}
      {!busy && error && !saved && <button className="button outline small" onClick={() => setRequestVersion(v => v + 1)}>Retry</button>}
      {!active && !busy && !error && <>
        {!notes.length && <p>Open any lesson and choose <strong>Lesson note</strong> to record an insight.</p>}
        <ul className="notebook-index">{notes.map(note => <li key={note.lessonId}>
          <button className="notebook-entry" onClick={() => setActive(note.lessonId)}>
            <strong>{note.title}</strong><span>{note.text}</span><small>{noteDate(note.updatedAt)}</small>
          </button>
          <button className="text-action" onClick={() => {onClose(); openLesson(note.lessonId);}}>
            <BookOpen size={14} />Open lesson
          </button>
        </li>)}</ul>
      </>}
      {active && saved && <>
        {!lessonId && <button className="text-action notebook-back" onClick={() => leave(() => setActive(null))}>
          <ArrowLeft size={14} />All notes
        </button>}
        <h3>{saved.title}</h3>
        <label htmlFor="lesson-note-text">What did you discover?</label>
        <textarea id="lesson-note-text" value={draft} maxLength={4000} readOnly={busy} rows={7}
          placeholder="Record a mistake, an explanation in your own words, or a question to revisit."
          onChange={event => setDraft(event.target.value)} />
        {latest && <section className="notebook-conflict">
          <strong>Latest saved version</strong><p>{latest.text || "Empty note"}</p>
          <button className="button outline small" onClick={() => {
            setSaved(latest); setLatest(null); setError("");
          }}>Continue editing my draft</button>
        </section>}
        <div className="notebook-controls">
          <button className="button primary small" disabled={busy || !dirty || Boolean(latest)} onClick={save}>
            <Save size={15} />{busy ? "Saving…" : "Save note"}
          </button>
          <span role="status"><Clock size={14} />{dirty ? "Unsaved changes" : saved.updatedAt ? "Saved " + noteDate(saved.updatedAt) : "New note"}</span>
        </div>
      </>}
      {discard && <div className="notebook-conflict" role="alert">
        <strong>Leave without saving these changes?</strong>
        <div className="notebook-controls">
          <button className="button outline small" onClick={() => setDiscard(null)}>Keep editing</button>
          <button className="text-action" onClick={() => {setDiscard(null); discard();}}>Discard changes</button>
        </div>
      </div>}
    </div>
  </Dialog>;
}

export function NotebookButton({ courseId, lessonId = null, openLesson }) {
  const [open, setOpen] = useState(false);
  return <>
    <button className="atlas-secondary notebook-trigger" onClick={() => setOpen(true)}>
      <BookMarked size={16} />{lessonId ? "Lesson note" : "Lab notebook"}
    </button>
    {open && <NotebookDialog courseId={courseId} lessonId={lessonId} openLesson={openLesson} onClose={() => setOpen(false)} />}
  </>;
}
