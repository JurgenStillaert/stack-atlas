import React, { useEffect, useRef, useState } from "react";
import { BookOpen, Code2, FileCode2, Footprints, Lightbulb, MessageCircle, Send, Settings2 } from "lucide-react";
import { api, lessonPath } from "./api";
import { InlineText } from "./shared";
import "./lesson-tutor.css";

const helpChoices = [
  { level: "hint", label: "Small hint", icon: Lightbulb },
  { level: "guide", label: "Walk me through it", icon: Footprints },
  { level: "solution", label: "Full solution", icon: FileCode2 },
];

function TutorAnswer({ answer }) {
  return answer.split(/(```[^\n]*\n[\s\S]*?(?:```|$))/g).map((part, index) => {
    if (part.startsWith("```")) {
      return <pre key={index}><code>{part.slice(part.indexOf("\n") + 1).replace(/\n?```$/, "")}</code></pre>;
    }
    return part.trim() && <p key={index}><InlineText>{part.trim()}</InlineText></p>;
  });
}

export function LessonTutor({ courseId, lessonId, visible, liveAvailable, getCode, onSetup }) {
  const [question, setQuestion] = useState("");
  const [includeCode, setIncludeCode] = useState(false);
  const [turns, setTurns] = useState([]);
  const [pending, setPending] = useState("");
  const [error, setError] = useState("");
  const log = useRef(null);
  const activeRequest = useRef(null);

  useEffect(() => () => activeRequest.current?.abort(), []);
  useEffect(() => {
    if (visible && log.current) log.current.scrollTop = log.current.scrollHeight;
  }, [turns.length, pending, visible]);

  async function ask(level) {
    if (activeRequest.current) return;
    const isQuestion = level === "question";
    const prompt = isQuestion ? question.trim() : helpChoices.find(item => item.level === level).label;
    if (!prompt || (isQuestion && !liveAvailable)) return;
    const code = includeCode && liveAvailable && level !== "solution" ? getCode() : "";
    if (code.length > 12000) {
      setError("Editor code is limited to 12,000 characters. Deselect Include editor code to continue.");
      return;
    }
    const controller = new AbortController();
    activeRequest.current = controller;
    setPending(prompt);
    setError("");
    const history = turns.slice(-3).flatMap(turn => [
      { role: "user", content: turn.prompt.slice(0, 6000) },
      { role: "assistant", content: turn.answer.slice(0, 6000) },
    ]);
    try {
      const reply = await api(lessonPath(courseId, lessonId) + "/tutor", "POST", {
        level, question: isQuestion ? prompt : "", code, history,
      }, { signal: controller.signal });
      setTurns(previous => [...previous, { prompt, answer: reply.answer, source: reply.source, solution: reply.solution, notice: reply.notice }]);
      if (isQuestion) setQuestion("");
    } catch (failure) {
      if (!controller.signal.aborted) setError(failure.message);
    } finally {
      if (!controller.signal.aborted) setPending("");
      activeRequest.current = null;
    }
  }

  return (
    <section className="lesson-tutor" id="lesson-tutor" aria-labelledby="lesson-tutor-title" hidden={!visible}>
      <header className="tutor-heading">
        <div className="tutor-symbol" aria-hidden="true"><MessageCircle size={22} /></div>
        <div><h2 id="lesson-tutor-title">Lesson tutor</h2>
          <p>Ask about the lesson or work through the exercise one step at a time.</p></div>
      </header>
      <div className="tutor-help">
        <h3>Choose your level of help</h3>
        <div className="tutor-choices">
          {helpChoices.map(({ level, label, icon: Icon }) => (
            <button type="button" key={level} onClick={() => ask(level)} disabled={Boolean(pending)}>
              <Icon size={15} aria-hidden="true" /> {label}
            </button>
          ))}
        </div>
      </div>
      <div className="tutor-log" role="log" aria-label="Tutor conversation" aria-live="polite"
        tabIndex={turns.length || pending ? 0 : undefined} ref={log}>
        {turns.map((turn, index) => (
          <div className="tutor-turn" key={index}>
            <div className="tutor-prompt"><strong>You</strong><p>{turn.prompt}</p></div>
            <div className="tutor-reply">
              <div className="tutor-speaker">{turn.source === "openai" ? <MessageCircle size={14} /> : <BookOpen size={14} />}
                <strong>{turn.source === "openai" ? "OpenAI" : "Course guidance"}</strong>
              </div>
              <TutorAnswer answer={turn.answer} />
              {turn.solution && (getCode ? <pre aria-label="Full reference solution"><code>{turn.solution}</code></pre> :
                <p aria-label="Reference outcome">{turn.solution}</p>)}
              {turn.notice && <p className="tutor-notice">{turn.notice}</p>}
            </div>
          </div>
        ))}
        {pending && <p className="tutor-wait">Getting a reply…</p>}
      </div>
      <form className="tutor-form" onSubmit={event => { event.preventDefault(); ask("question"); }}>
        <label htmlFor="lesson-tutor-question">Your question</label>
        <textarea id="lesson-tutor-question" rows="3" maxLength={2000} value={question}
          onChange={event => setQuestion(event.target.value)} readOnly={Boolean(pending)}
          aria-describedby="tutor-connection" placeholder="What would you like to understand?" />
        <div className="tutor-send-row">
          {getCode && <label className="tutor-attach"><input type="checkbox" checked={includeCode}
            disabled={!liveAvailable || Boolean(pending)} onChange={event => setIncludeCode(event.target.checked)} />
            <Code2 size={14} aria-hidden="true" /> Include editor code</label>}
          <button type="submit" disabled={!liveAvailable || !question.trim() || Boolean(pending)}>
            <Send size={14} aria-hidden="true" /> Send question
          </button>
        </div>
      </form>
      {error && <p className="tutor-error" role="alert">{error}</p>}
      <div className="tutor-connection" id="tutor-connection">
        {liveAvailable ? <p>Questions, hints and walkthroughs use your OpenAI model.{getCode && " Attach code to discuss your draft."}</p> :
          <><p>Hints, walkthroughs and solutions are available locally. Connect OpenAI for personal answers.</p>
            <button type="button" onClick={onSetup}><Settings2 size={14} /> Set up OpenAI</button></>}
      </div>
    </section>
  );
}
