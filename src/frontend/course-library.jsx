import React, { useEffect, useRef, useState } from "react";
import { ArrowRight, Check, Code2, Download, PanelsTopLeft, RefreshCw, Upload } from "lucide-react";
import { api } from "./api";
import { Pending, Problem } from "./shared";
import "./course-library.css";

export function CourseLibrary({ openCourse, onInstalled }) {
  const [catalog, setCatalog] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");
  const [feedback, setFeedback] = useState("");
  const [refresh, setRefresh] = useState(0);
  const fileInput = useRef(null);
  const locked = useRef(false);

  useEffect(() => {
    const controller = new AbortController();
    api("/library", "GET", undefined, { signal: controller.signal })
      .then(setCatalog)
      .catch(failure => { if (!controller.signal.aborted) setError(failure.message); });
    return () => controller.abort();
  }, [refresh]);

  async function install(course, file) {
    if (locked.current || (!course && !file)) return;
    locked.current = true;
    setBusy(course?.id || "import");
    setFeedback("");
    setError("");
    try {
      let result;
      if (file) {
        const form = new FormData();
        form.append("package", file);
        result = await api("/library/import", "POST", form);
      } else {
        result = await api("/library/install", "POST", { id: course.id });
      }
      setFeedback(`Installed ${course?.title || result.id} · v${result.version}`);
      const next = await api("/library");
      setCatalog(next);
      await onInstalled();
    } catch (failure) {
      setError(failure.message);
    } finally {
      if (fileInput.current) fileInput.current.value = "";
      setBusy("");
      locked.current = false;
    }
  }

  return <main className="container atlas-dashboard atlas-library">
    <header className="library-heading">
      <div><h1>Browse courses</h1><p>Install a course on this computer to work through its lessons at your own pace.</p></div>
      <div className="library-import">
        <input hidden type="file" accept=".zip,application/zip" ref={fileInput}
          aria-label="Course package" onChange={event => install(null, event.target.files?.[0])} />
        <button className="button outline" disabled={Boolean(busy)} onClick={() => fileInput.current?.click()}>
          <Upload size={16} /> {busy === "import" ? "Importing…" : "Import ZIP"}
        </button>
      </div>
    </header>
    {error && <Problem>{error} <button type="button" className="library-link" onClick={() => {setError(""); setRefresh(v => v + 1);}}>Refresh catalog</button></Problem>}
    {feedback && <p className="library-feedback" role="status"><Check size={16} />{feedback}</p>}
    {!catalog && !error && <Pending label="Loading courses…" />}
    {catalog && <>
      {catalog.notice && <p className="library-notice">{catalog.notice}</p>}
      <ul className="library-grid">{catalog.courses.map(course => {
        const installed = Boolean(course.installedVersion);
        const update = course.status === "update";
        const application = course.courseType === "application";
        const Icon = application ? PanelsTopLeft : Code2;
        return <li key={course.id}><article className="library-card">
          <header><span className="library-type"><Icon size={18} aria-hidden="true" />{application ? "Application skills" : "Programming"}</span><span>{installed ? `Installed · v${course.installedVersion}` : `Available · v${course.version}`}</span></header>
          <h2>{course.title}</h2>
          <p>{course.description}</p>
          <div className="library-meta">{course.chapters} {course.chapters === 1 ? "section" : "sections"} · {course.lessons} {course.lessons === 1 ? "activity" : "activities"}</div>
          <footer>
            {installed && <button className="button primary" disabled={Boolean(busy)} onClick={() => openCourse(course.id)}>Open course <ArrowRight size={15}/></button>}
            {(!installed || update) && <button className={`button ${installed ? "outline" : "primary"}`} disabled={Boolean(busy)} onClick={() => install(course)}>
              {update ? <RefreshCw size={15}/> : <Download size={15}/>}
              {busy === course.id ? "Installing…" : update ? `Update to v${course.version}` : "Install course"}
            </button>}
          </footer>
        </article></li>;
      })}</ul>
      {catalog.courses.length === 0 && <p>No courses are available. Import a downloaded ZIP to get started.</p>}
    </>}
  </main>;
}
