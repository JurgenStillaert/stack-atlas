import React, { useCallback, useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  BookMarked,
  BookOpenText,
  ChevronRight,
  LayoutDashboard,
  LibraryBig,
  UsersRound,
  Monitor,
} from "lucide-react";
import { api, coursePath } from "./api";
import { flushActiveDraft } from "./drafts";
import { Overview } from "./overview";
import { Lesson } from "./lesson";
import { Quiz } from "./quiz";
import { CourseLibrary } from "./course-library";
import { Brand, Dialog, Pending, Problem } from "./shared";
import "./style.css";
import "./shell.css";

function Navigation({ data, view, go, switchProfile }) {
  const [profilesOpen, setProfilesOpen] = useState(false);
  const [switchError, setSwitchError] = useState("");
  const [switching, setSwitching] = useState(false);
  const profiles = data?.profiles ?? [];
  const course = data?.course;
  const lessons = course?.chapters.flatMap((chapter) => chapter.lessons) ?? [];
  const resume =
    lessons.find((lesson) => lesson.id === data?.progress?.lastLesson) ??
    lessons[0];
  const inCourse = isAssessment(view) || view.startsWith("lesson/");
  return (
    <aside className="atlas-rail" aria-label="Workspace sidebar">
      <a
        className="atlas-brand-link"
        href="#/"
        onClick={(e) => {
          e.preventDefault();
          go("");
        }}
        aria-label="Stack Atlas dashboard"
      >
        <Brand />
      </a>
      <nav className="rail-nav" aria-label="Main navigation">
        <span className="rail-label">Workspace</span>
        <button
          className={"rail-link" + (view === "" ? " is-current" : "")}
          aria-current={view === "" ? "page" : undefined}
          onClick={() => go("")}
        >
          <LayoutDashboard size={17} /> Dashboard
        </button>
        <button
          className={"rail-link" + (view === "syllabus" ? " is-current" : "")}
          aria-current={view === "syllabus" ? "page" : undefined}
          onClick={() => go("syllabus")}
        >
          <LibraryBig size={17} /> Course outline
        </button>
        <button
          className={"rail-link" + (view === "library" ? " is-current" : "")}
          aria-current={view === "library" ? "page" : undefined}
          onClick={() => go("library", "")}
        >
          <BookMarked size={17} /> Browse courses
        </button>
      </nav>
      {course && resume && (
        <div className="rail-course">
          <span className="rail-label">Current course</span>
          <button
            className={"rail-course-link" + (inCourse ? " is-current" : "")}
            onClick={() => go("lesson/" + encodeURIComponent(resume.id))}
          >
            <BookOpenText size={16} /> <span>{course.title}</span>
          </button>
        </div>
      )}
      {profiles.length > 1 && (
        <div className="rail-account">
          <button className="account-button" onClick={() => { setSwitchError(""); setProfilesOpen(true); }}>
            <UsersRound size={17} /> Saved profiles
          </button>
        </div>
      )}
      {profilesOpen && (
        <Dialog title="Saved profiles" onClose={() => setProfilesOpen(false)}>
          <h2>Saved profiles</h2>
          <p className="muted">Open work saved by an earlier version on this computer.</p>
          <div className="profile-choices">
            {profiles.map(profile => (
              <button type="button" key={profile.id} className="button outline"
                disabled={switching || profile.id === data.user.id}
                onClick={async () => {
                  setSwitching(true);
                  setSwitchError("");
                  try { await switchProfile(profile.id); }
                  catch (error) { setSwitchError(error.message); setSwitching(false); }
                }}>
                {profile.label}{profile.id === data.user.id ? " (current)" : ""}
              </button>
            ))}
          </div>
          {switchError && <Problem>{switchError}</Problem>}
        </Dialog>
      )}
    </aside>
  );
}

function WorkspaceBar({ view }) {
  const location =
    isAssessment(view)
      ? "Assessment"
      : view.startsWith("lesson/")
        ? "Lesson workspace"
        : view === "syllabus"
          ? "Course outline"
          : view === "library" ? "Browse courses" : "Dashboard";
  return (
    <header className="workspace-bar">
      <div className="workspace-location">
        <span>Workspace</span>
        <ChevronRight aria-hidden="true" size={13} />
        <strong>{location}</strong>
      </div>
      <span className="workspace-local">
        <Monitor size={15} />
        Local workspace
      </span>
    </header>
  );
}

function currentRoute() {
  return window.location.hash.replace(/^#\/?/, "");
}
function isAssessment(view) {
  return view === "quiz" || view.startsWith("quiz/");
}

function App() {
  const [data, setData] = useState(null),
    [location, setRoute] = useState(currentRoute);
  const scoped = /^courses\/([^/]+)(?:\/(.*))?$/.exec(location);
  const courseId = scoped?.[1] || "";
  const route = scoped ? scoped[2] || "" : location;
  const [error, setError] = useState("");
  const requestNumber = useRef(0);
  const selectedCourse = useRef(courseId);
  selectedCourse.current = courseId;
  const refresh = useCallback(async () => {
    if (selectedCourse.current !== courseId) return;
    const number = ++requestNumber.current;
    const next = await api(coursePath(courseId) + "/bootstrap");
    if (number === requestNumber.current && courseId === selectedCourse.current)
      setData({ ...next, requestedCourse: courseId });
    return next;
  }, [courseId]);
  useEffect(() => {
    let current = true;
    setError("");
    refresh().catch((e) => { if (current) setError(e.message); });
    return () => { current = false; requestNumber.current += 1; };
  }, [refresh]);
  useEffect(() => {
    const listener = () => setRoute(currentRoute());
    window.addEventListener("hashchange", listener);
    return () => window.removeEventListener("hashchange", listener);
  }, []);
  const navigate = useCallback((target, selectedCourse) => {
    const path = selectedCourse ? "courses/" + encodeURIComponent(selectedCourse) + "/" + target : target;
    if (currentRoute() === path) {
      if (target === "syllabus")
        document
          .getElementById("course-outline")
          ?.scrollIntoView({ behavior: "smooth" });
      else window.scrollTo({ top: 0 });
      return;
    }
    window.location.hash = "/" + path;
  }, []);
  useEffect(() => {
    if (route !== "syllabus") window.scrollTo({ top: 0 });
  }, [route]);
  const go = async (target, selectedCourse = data?.course.id) => {
    try {
      await flushActiveDraft();
    } catch (e) {
      setError(e.message);
      return;
    }
    navigate(target, selectedCourse);
    if (selectedCourse === courseId && (target === "" || target === "syllabus"))
      refresh().catch((e) => setError(e.message));
  };
  async function switchProfile(profileId) {
    await flushActiveDraft();
    await api("/profile", "POST", { profileId });
    window.history.replaceState(null, "", "#/");
    window.location.reload();
  }
  const loaded = data && data.requestedCourse === courseId;
  return (
    <>
      <a
        className="skip"
        href="#main-content"
        onClick={(e) => {
          e.preventDefault();
          const target = document.querySelector("main");
          if (target) {
            target.tabIndex = -1;
            target.focus();
          }
        }}
      >
        Skip to content
      </a>
      <Navigation
        data={loaded ? data : null}
        view={route}
        go={go}
        switchProfile={switchProfile}
      />
      <div className="workspace-content">
        <WorkspaceBar view={route} />
        {error && (
          <div className="page error-wrap">
            <Problem>
              {error}{" "}
              <button
                onClick={() => {
                  setError("");
                  refresh().catch((e) => setError(e.message));
                }}
              >
                Retry
              </button>
            </Problem>
          </div>
        )}
        {!loaded ? (
          !error && <Pending label="Opening the learning studio…" />
        ) : route === "library" ? (
          <CourseLibrary openCourse={(id) => go("", id)} onInstalled={refresh} />
        ) : route.startsWith("lesson/") ? (
          <Lesson
            key={[data.user.id, data.course.id, route].join("/")}
            id={route.slice(7)}
            data={data}
            go={go}
            refresh={refresh}
          />
        ) : isAssessment(route) ? (
          <Quiz key={[data.user.id, data.course.id, route].join("/")}
            assessmentId={route === "quiz" ? data.course.chapters[0]?.id : route.slice(5)}
            data={data} go={go} refresh={refresh} />
        ) : (
          <Overview
            key={data.course.id}
            data={data}
            section={route}
            navigate={go}
            selectCourse={(id) => go("syllabus", id)}
            openLesson={(id) => go("lesson/" + encodeURIComponent(id))}
          />
        )}
      </div>
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);
