import React, { useEffect, useRef, useState } from "react";
import {
  Activity,
  BookOpen,
  Check,
  ChevronDown,
  ChevronRight,
  CircleCheck,
  Code2,
  FileCode2,
  Flag,
  GraduationCap,
  Layers3,
  ListChecks,
  Play,
  RotateCcw,
  Search,
} from "lucide-react";
import { ReadinessCheck } from "./readiness";
import { NotebookButton } from "./notebook";
import { SkillEvidence } from "./skill-evidence";
import { InlineText } from "./shared";
import "./dashboard.css";

const projectKinds = new Set(["assignment", "project", "revision"]);
const quizKinds = new Set(["quiz", "review"]);

function ProgressCard({
  completedLessons,
  lessonCount,
  completedAssessments,
  assessmentCount,
}) {
  const done = completedLessons + completedAssessments;
  const total = lessonCount + assessmentCount;
  const percentage = total ? Math.round((100 * done) / total) : 0;
  return (
    <section className="atlas-progress" aria-labelledby="atlas-progress-title">
      <h2 id="atlas-progress-title">
        <Activity size={18} /> Course progress
      </h2>
      <div className="atlas-progress-inner">
        <div
          className="atlas-ring"
          style={{ "--amount": percentage + "%" }}
          role="progressbar"
          aria-label="Course progress"
          aria-valuenow={percentage}
          aria-valuemin={0}
          aria-valuemax={100}
        >
          <strong>
            {percentage}
            <small>%</small>
          </strong>
        </div>
        <div className="atlas-progress-details">
          <p>
            {done} of {total} activities completed
          </p>
          <dl>
            <div>
              <dt>Lessons</dt>
              <dd>
                {completedLessons} / {lessonCount}
              </dd>
            </div>
            <div>
              <dt>Assessments</dt>
              <dd>
                {completedAssessments} / {assessmentCount}
              </dd>
            </div>
          </dl>
        </div>
      </div>
    </section>
  );
}

function CurrentLesson({ course, chapter, lesson, hasStarted, openLesson }) {
  const lessonIndex =
    chapter?.lessons.findIndex((item) => item.id === lesson?.id) ?? -1;
  return (
    <article className="atlas-current">
      <div className="atlas-current-copy">
        <p className="atlas-course-name">
          <Layers3 size={17} /> {course.title}
        </p>
        <h2>{lesson?.title || course.title}</h2>
        {chapter && (
          <p className="atlas-current-meta">
            {chapter.title}
            <span aria-hidden="true"> / </span>
            {projectKinds.has(lesson.kind)
              ? (lesson.kind === "assignment" ? "Chapter project" : lesson.kind === "revision" ? "Change request" : "Final project")
              : `Lesson ${lessonIndex + 1}`}
          </p>
        )}
        <button
          className="atlas-launch"
          disabled={!lesson}
          onClick={() => openLesson(lesson.id)}
        >
          <Play size={15} /> {hasStarted ? "Resume learning" : "Start learning"}
        </button>
      </div>
      <div className="atlas-stack" aria-hidden="true">
        <i />
        <i />
        <i />
        <div>
          <Code2 size={42} />
        </div>
      </div>
    </article>
  );
}

function CourseChapter({
  chapter,
  number,
  completed,
  passedQuizzes,
  activeId,
  openLesson,
  navigate,
  filter,
  query,
}) {
  const lessons = chapter.lessons.filter(
    (lesson) => !projectKinds.has(lesson.kind),
  );
  const assessments = [
    ...chapter.assessments.filter(item => item.kind === "quiz"),
    ...chapter.lessons.filter((lesson) => projectKinds.has(lesson.kind)),
    ...chapter.assessments.filter(item => item.kind === "review"),
  ];
  const chapterComplete =
    chapter.lessons.every((lesson) => completed.has(lesson.id)) &&
    chapter.assessments.every(item => passedQuizzes.has(item.id));
  const activities = [...lessons, ...assessments].filter((item) => {
    const passed = quizKinds.has(item.kind) ? passedQuizzes.has(item.id) : completed.has(item.id);
    const label = item.kind === "assignment" ? "chapter project" : item.kind;
    const searchable = [chapter.title, item.title, label, item.objective, item.skill].join(" ").toLowerCase();
    return searchable.includes(query.trim().toLowerCase()) &&
      (filter === "All" || (filter === "Completed" ? passed : !passed));
  });
  if (!activities.length) return null;
  return (
    <article className="atlas-chapter">
      <header className="atlas-chapter-head">
        <div className="atlas-chapter-icon">
          <BookOpen size={21} />
        </div>
        <div>
          <span>
            {chapter.level === "Capstone" ? "Capstone" : `Chapter ${String(number).padStart(2, "0")} · ${chapter.level}`}
          </span>
          <h3>{chapter.title}</h3>
          {chapter.introduction && <p className="chapter-introduction"><InlineText>{chapter.introduction}</InlineText></p>}
          {chapter.outcome && <p className="chapter-outcome">{chapter.outcome}</p>}
        </div>
        {chapterComplete && (
          <CircleCheck size={19} aria-label="Chapter complete" />
        )}
      </header>
      <ul className="atlas-activity-list">
        {activities.map((lesson) => {
          const index = lessons.findIndex((item) => item.id === lesson.id);
          const isQuiz = quizKinds.has(lesson.kind);
          const passed = isQuiz ? passedQuizzes.has(lesson.id) : completed.has(lesson.id);
          const current = !passed && lesson.id === activeId;
          const Icon = isQuiz
            ? ListChecks
            : projectKinds.has(lesson.kind)
              ? Flag
              : FileCode2;
          const type = isQuiz
            ? (lesson.kind === "review" ? "Block review" : "Quiz")
            : lesson.kind === "revision" ? "Change request" : projectKinds.has(lesson.kind)
              ? "Project"
              : "Lesson " + String(index + 1).padStart(2, "0");
          return (
            <li key={lesson.id}>
              <button
                className={"atlas-activity" + (current ? " current" : "")}
                onClick={() =>
                  isQuiz ? navigate("quiz/" + lesson.id) : openLesson(lesson.id)
                }
              >
                <span className={"atlas-activity-icon " + lesson.kind}>
                  <Icon size={17} />
                </span>
                <span className="atlas-activity-name">
                  <small>{type}</small>
                  <strong>{lesson.title}</strong>
                </span>
                <span
                  className={
                    "atlas-status" +
                    (passed ? " passed" : current ? " current" : "")
                  }
                >
                  {passed ? <Check size={14} /> : <i />}
                  {passed ? "Completed" : current ? "Up next" : "To do"}
                </span>
                <ChevronRight className="atlas-chevron" size={16} />
              </button>
            </li>
          );
        })}
      </ul>
    </article>
  );
}

export function Overview({ data, section, navigate, openLesson, selectCourse }) {
  const [showPrereq, setPrereq] = useState(false);
  const [deferred, setDeferred] = useState(null);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState("All");
  const syllabus = useRef(null);
  const { course, progress } = data;
  const all = course.chapters.flatMap((chapter) => chapter.lessons);
  const lessons = all.filter((item) => !projectKinds.has(item.kind));
  const quizzes = course.chapters.flatMap(chapter => chapter.assessments);
  const assessmentCount = all.length - lessons.length + quizzes.length;
  const passedQuizzes = new Set(progress?.passedQuizzes || []);
  const completed = new Set(progress?.completed || []);
  const resume =
    all.find((item) => item.id === progress?.lastLesson) ||
    all.find((item) => !completed.has(item.id)) ||
    all[0];
  const nextLesson =
    resume && !completed.has(resume.id)
      ? resume
      : all.find((item) => !completed.has(item.id));
  const chapter = course.chapters.find((item) =>
    item.lessons.some((lesson) => lesson.id === resume?.id),
  );
  const completedLessons = lessons.filter((item) =>
    completed.has(item.id),
  ).length;
  const completedAssessments =
    all.filter((item) => projectKinds.has(item.kind) && completed.has(item.id))
      .length + quizzes.filter(item => passedQuizzes.has(item.id)).length;
  const recommendation = progress?.recommendation;

  useEffect(() => {
    if (section === "syllabus")
      syllabus.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [section]);

  return (
    <main className="page atlas-dashboard">
      <div className="atlas-page-heading">
        <h1>Learning dashboard</h1>
        <NotebookButton courseId={course.id} openLesson={openLesson} />
        {course.readiness && <button className="atlas-secondary" onClick={() => setPrereq(true)}>
          <GraduationCap size={17} /> Check my starting point
        </button>}
      </div>
      <nav className="course-library" aria-label="Select a course">
        <strong>Course library</strong>
        {data.catalog.map(item => <button className="atlas-secondary" key={item.id}
          aria-current={course.id === item.id ? "true" : undefined} onClick={() => selectCourse(item.id)}>
          <BookOpen size={16} />{item.title}<ChevronRight size={15} />
        </button>)}
      </nav>
      {course.introduction?.length > 0 && <section id="course-outline" ref={syllabus}
        className="course-introduction" aria-labelledby="course-introduction-title">
          <div className="course-intro-copy">
            <h2 id="course-introduction-title">{course.title}</h2>
            {course.introduction.map((line, i) => <p key={i}><InlineText>{line}</InlineText></p>)}
            {progress?.lastLesson && all[0] && <button className="atlas-link" onClick={() => openLesson(all[0].id)}>
              Revisit the first lesson <ChevronRight size={16} />
            </button>}
          </div>
          {course.learningPath?.length > 0 && <div className="course-path">
            <h3>What you will build</h3>
            <ol>{course.learningPath.map((line, i) => <li key={i}><InlineText>{line}</InlineText></li>)}</ol>
          </div>}
      </section>}
      <div className="atlas-summary">
        <CurrentLesson
          course={course}
          chapter={chapter}
          lesson={resume}
          hasStarted={Boolean(progress?.lastLesson)}
          openLesson={openLesson}
        />
        <ProgressCard
          completedLessons={completedLessons}
          lessonCount={lessons.length}
          completedAssessments={completedAssessments}
          assessmentCount={assessmentCount}
        />
      </div>
      {recommendation && deferred !== recommendation.lessonId && (
        <aside className="atlas-recommendation">
          <RotateCcw size={18} />
          <div>
            <strong>Suggested practice</strong>
            <p>{recommendation.reason}</p>
          </div>
          <button
            className="atlas-secondary"
            onClick={() => openLesson(recommendation.lessonId)}
          >
            Practice
          </button>
          <button
            className="atlas-link"
            onClick={() => setDeferred(recommendation.lessonId)}
          >
            Later
          </button>
        </aside>
      )}
      <section className="atlas-course" id={course.introduction?.length ? undefined : "course-outline"}
        ref={course.introduction?.length ? null : syllabus}>
        <div className="atlas-course-heading">
          <h2>Course outline</h2>
          <span>
            {lessons.length} lessons <b>·</b>{" "}
            {assessmentCount} assessments
          </span>
        </div>
        <div className="outline-tools" role="search" aria-label="Find course activities">
          <label className="outline-query"><Search size={17} aria-hidden="true" />
            <input type="search" aria-label="Search activities" placeholder="Search by lesson or skill" value={query} onChange={(event) => setQuery(event.target.value)} />
          </label>
          <div className="outline-filters" role="group" aria-label="Activity status">
            {["All", "To do", "Completed"].map((value) => (
              <button key={value} type="button" aria-pressed={filter === value} onClick={() => setFilter(value)}>{value}</button>
            ))}
          </div>
          {(query || filter !== "All") && <button type="button" className="atlas-link" onClick={() => { setQuery(""); setFilter("All"); }}>Clear filters</button>}
        </div>
        <div className="chapter-results">{course.chapters.map((item, index) => (
          <CourseChapter
            key={item.id}
            chapter={item}
            number={index + 1}
            completed={completed}
            passedQuizzes={passedQuizzes}
            activeId={nextLesson?.id}
            openLesson={openLesson}
            navigate={navigate}
            query={query}
            filter={filter}
          />
        ))}<p className="outline-empty no-matches">No activities match these filters.</p></div>
        <SkillEvidence skills={progress?.skills} openLesson={openLesson} />
        <details className="atlas-prerequisites">
          <summary>
            <GraduationCap size={19} /> Course prerequisites{" "}
            <ChevronDown size={16} />
          </summary>
          <ul>
            {course.prerequisites.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
          {course.runtime && <p>Runtime: {course.runtime}.</p>}
          {course.verifiedOn && <p>Sources verified on {course.verifiedOn}.</p>}
          {course.testedWith && <p>Tested with {Object.entries(course.testedWith).map(([name, version]) => `${name} ${version}`).join(", ")}.</p>}
        </details>
      </section>
      {showPrereq && <ReadinessCheck readiness={course.readiness} onClose={() => setPrereq(false)} />}
    </main>
  );
}
