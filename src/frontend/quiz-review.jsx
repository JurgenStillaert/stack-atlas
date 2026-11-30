import React from "react";
import { ArrowRight, BookOpen, CircleCheck, CornerUpLeft, RotateCcw } from "lucide-react";

export function QuizReview({ result, quiz, answers, chapter, course, go, retry }) {
  const feedback = new Map(result.feedback.map((item) => [item.id, item]));
  const missed = quiz.questions.filter((question) => !feedback.get(question.id)?.correct);
  const correct = quiz.questions.filter((question) => feedback.get(question.id)?.correct);
  const assignment = quiz.kind === "quiz" && chapter.lessons.find((lesson) => lesson.kind === "assignment");
  const nextChapter = course.chapters[course.chapters.indexOf(chapter) + 1];
  const lessons = course.chapters.flatMap(item => item.lessons);
  return <section className="quiz-review" aria-label="Your quiz results">
    <div className="quiz-review-summary" role="status">
      <div>
        <p className="quiz-position">{result.passed ? "Quiz passed" : "Practice recommended"}</p>
        <h2>{result.score} of {result.total} correct</h2>
        <p>{missed.length ? "Revisit the skills below, then try this assessment again." : "You answered every question correctly."}</p>
      </div>
      <div className="actions"><button className="button outline" onClick={retry}><RotateCcw size={15} />Try again</button>
        {assignment && <button className="button primary" onClick={() => go("lesson/" + assignment.id)}>Chapter project <ArrowRight size={16} /></button>}
        {!assignment && <button className="button primary" onClick={() => go(nextChapter?.lessons[0]
          ? "lesson/" + nextChapter.lessons[0].id : "syllabus")}>
          {nextChapter?.lessons[0] ? nextChapter.title : "Course outline"} <ArrowRight size={16} /></button>}
      </div>
    </div>
    {missed.length > 0 && <section className="quiz-review-group">
      <h3>Skills to revisit <span>{missed.length}</span></h3>
      <div className="quiz-review-grid">
        {missed.map((question) => {
          const lesson = lessons.find((item) => item.id === question.practiceLesson);
          return <article key={question.id} className="quiz-skill-card">
            <div className="quiz-skill-heading"><CornerUpLeft size={17}/><h4>{question.skill || question.prompt}</h4></div>
            <p className="quiz-choice-summary"><strong>Your answer</strong> {question.options[answers[question.id]]}</p>
            <p>{feedback.get(question.id)?.explanation}</p>
            {lesson && <button className="quiz-review-link" onClick={() => go("lesson/" + lesson.id)}><BookOpen size={15}/>{lesson.title}<ArrowRight size={14}/></button>}
          </article>;
        })}
      </div>
    </section>}
    {correct.length > 0 && <section className="quiz-review-group">
      <h3>Correctly applied <span>{correct.length}</span></h3>
      <div className="quiz-correct-list">{correct.map((question) => <details key={question.id}>
        <summary><CircleCheck size={17}/>{question.skill || question.prompt}</summary>
        <p>{feedback.get(question.id)?.explanation}</p>
        {question.practiceLesson && <button className="quiz-review-link" onClick={() => go("lesson/" + question.practiceLesson)}>
          <BookOpen size={15}/>Revisit the lesson<ArrowRight size={14}/></button>}
      </details>)}</div>
    </section>}
  </section>;
}
