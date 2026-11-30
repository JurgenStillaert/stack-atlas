import React, { useEffect, useState } from "react";
import { ArrowLeft, ArrowRight, Check, ListChecks } from "lucide-react";
import { api, coursePath } from "./api";
import { InlineText, Pending, Problem } from "./shared";
import { QuizReview } from "./quiz-review";
import "./quiz-practice.css";

function quizEdition(questions) {
  return JSON.stringify(questions.map(({ id, prompt, options }) => ({ id, prompt, options })));
}

function restoreDraft(key, questions) {
  const blank = { answers: {}, current: 0 };
  try {
    const saved = JSON.parse(localStorage.getItem(key));
    if (saved?.edition !== quizEdition(questions)) return blank;
    const answers = {};
    for (const question of questions) {
      const choice = saved.answers?.[question.id];
      if (Number.isInteger(choice) && choice >= 0 && choice < question.options.length) {
        answers[question.id] = choice;
      }
    }
    const current = Number.isInteger(saved.current) && saved.current >= 0 && saved.current < questions.length ? saved.current : 0;
    const grade = saved.result;
    const complete = Object.keys(answers).length === questions.length;
    const validGrade = complete && grade?.total === questions.length && Number.isInteger(grade.score)
      && grade.score >= 0 && grade.score <= grade.total && Array.isArray(grade.feedback)
      && questions.every(q => grade.feedback.some(item => item?.id === q.id && typeof item.correct === "boolean"));
    return { answers, current, result: validGrade ? grade : null };
  } catch {
    return blank;
  }
}

function QuestionNavigator({ questions, answers, current, select, locked }) {
  const count = Object.keys(answers).length;
  return <aside className="quiz-navigator" aria-label="Question navigator">
    <h2>Question navigator</h2>
    <div className="quiz-progress-track" aria-hidden="true"><span style={{ width: `${100 * count / questions.length}%` }} /></div>
    <p aria-live="polite"><strong>{count} answered</strong> · {questions.length - count} remaining</p>
    <div className="quiz-numbers">
      {questions.map((question, index) => {
        const answered = answers[question.id] !== undefined;
        return <button key={question.id} type="button" disabled={locked}
          className={answered ? "answered" : ""}
          aria-current={index === current ? "step" : undefined}
          aria-label={`Question ${index + 1}, ${answered ? "answered" : "unanswered"}`}
          onClick={() => select(index)}>
          {index + 1}{answered && <Check size={11} />}
        </button>;
      })}
    </div>
  </aside>;
}

export function Quiz({ assessmentId, data, go, refresh }) {
  const chapter = data.course.chapters.find(item => item.assessments.some(assessment => assessment.id === assessmentId));
  const draftKey = JSON.stringify(["stack-atlas", "quiz", data.user.email, data.course.id, assessmentId]);
  const path = coursePath(data.course.id) + "/quizzes/" + encodeURIComponent(assessmentId);
  const [quiz, setQuiz] = useState(null);
  const [error, setError] = useState("");
  const [answers, setAnswers] = useState({});
  const [current, setCurrent] = useState(0);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let active = true;
    api(path).then((nextQuiz) => {
      if (!active) return;
      const draft = restoreDraft(draftKey, nextQuiz.questions);
      setAnswers(draft.answers);
      setCurrent(draft.current);
      setResult(draft.result ?? null);
      setQuiz(nextQuiz);
    }).catch((failure) => { if (active) setError(failure.message); });
    return () => { active = false; };
  }, [draftKey, path]);
  useEffect(() => {
    if (!quiz) return;
    try {
      localStorage.setItem(draftKey, JSON.stringify({ edition: quizEdition(quiz.questions), current, answers, result }));
    } catch { /* The quiz also works when local browser storage is unavailable. */ }
  }, [answers, current, draftKey, quiz, result]);

  async function submit() {
    setBusy(true);
    setError("");
    try {
      setResult(await api(path, "POST", { answers }));
      await refresh();
    } catch (failure) {
      setError(failure.message);
    } finally {
      setBusy(false);
    }
  }
  function retry() {
    setResult(null);
    setAnswers({});
    setCurrent(0);
  }
  const question = quiz?.questions[current];
  const ready = quiz && Object.keys(answers).length === quiz.questions.length;
  return <main className="page quiz-page focused-quiz">
    <button className="backlink" onClick={() => go("syllabus")}><ArrowLeft size={16} /> Course outline</button>
    <h1>{quiz?.title || "Assessment"}</h1>
    {quiz && <p className="lead">{chapter?.title} · {quiz.questions.length} questions · {quiz.passMark} correct to pass</p>}
    {error && <Problem>{error}</Problem>}
    {!quiz && !error && <Pending />}
    {result && <QuizReview result={result} quiz={quiz} answers={answers} chapter={chapter} course={data.course} go={go} retry={retry} />}
    {question && !result && <div className="quiz-study-grid">
      <section className="quiz-study-card" aria-label="Current question">
        <div className="quiz-position">Question {current + 1} of {quiz.questions.length}</div>
        <fieldset key={question.id} disabled={busy || Boolean(result)}>
          <legend><InlineText>{question.prompt}</InlineText></legend>
          {question.options.map((option, index) => <label key={option} className={"choice" + (answers[question.id] === index ? " chosen" : "")}>
            <input type="radio" name={question.id} checked={answers[question.id] === index}
              onChange={() => setAnswers({ ...answers, [question.id]: index })} />
            <span><InlineText>{option}</InlineText></span>
          </label>)}
        </fieldset>
        <div className="quiz-step-actions"><button className="button outline" disabled={busy || current === 0} onClick={() => setCurrent(current - 1)}>
          <ArrowLeft size={15} /> Previous</button>
          {current < quiz.questions.length - 1 && <button className="button outline" disabled={busy} onClick={() => setCurrent(current + 1)}>Next question <ArrowRight size={15} /></button>}
          {current === quiz.questions.length - 1 && !ready && <button className="button outline" disabled={busy} onClick={() => setCurrent(quiz.questions.findIndex(q => answers[q.id] === undefined))}>Go to unanswered question</button>}
          {ready && !result && <button className="button primary" disabled={busy} onClick={submit}><ListChecks size={16} />{busy ? "Checking…" : "Check my answers"}</button>}
        </div>
      </section>
      <QuestionNavigator questions={quiz.questions} answers={answers} current={current} select={setCurrent} locked={busy} />
    </div>}
  </main>;
}

