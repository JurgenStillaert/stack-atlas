import React, { useState } from "react";
import { ChevronDown, FlaskConical, Play } from "lucide-react";
import "./input-playground.css";

export function FixturePlayground({ sampleArgs, busy, onRun }) {
  const [text, setText] = useState(() => JSON.stringify(sampleArgs, null, 2));
  const [error, setError] = useState("");
  function submit(event) {
    event.preventDefault();
    try {
      const args = JSON.parse(text);
      if (!Array.isArray(args)) throw new Error();
      setError("");
      onRun({ args });
    } catch {
      setError("Enter the function arguments as a JSON array.");
    }
  }
  return <details className="input-playground">
    <summary><FlaskConical size={16} /> Input playground <ChevronDown size={15} /></summary>
    <form onSubmit={submit}>
      <label>Function arguments (JSON array)
        <textarea rows={5} value={text} onChange={event => setText(event.target.value)} />
      </label>
      {error && <p role="alert">{error}</p>}
      <button className="button editor-check" disabled={busy}><Play size={14} /> Run with these inputs</button>
    </form>
  </details>;
}

export function InputPlayground({ multiple, sample, busy, onRun }) {
  const [question, setQuestion] = useState(
    (multiple ? sample?.questions?.join("\n") : sample?.questions?.[0]) ??
    (multiple ? "When does the studio open?\nCan I reserve a seat?" : "When does the studio open?"),
  );
  const [reply, setReply] = useState(sample?.replies?.[0] ?? "We open at nine.");
  const questions = multiple ? (question === "" ? [] : question.split("\n")) : [question];
  const tooLong = questions.length > 12 || questions.some((value) => value.length > 500);

  function submit(event) {
    event.preventDefault();
    if (!tooLong && !busy) onRun({ questions, reply });
  }

  return (
    <details className="input-playground">
      <summary><FlaskConical size={16} /> Input playground <ChevronDown size={15} /></summary>
      <form onSubmit={submit}>
        <p>Choose what reaches your function and what the offline model replies.</p>
        <label>{multiple ? "Questions (one per line)" : "Test question"}
          {multiple
            ? <textarea rows={3} value={question} maxLength={6011} onChange={(e) => setQuestion(e.target.value)} />
            : <input value={question} maxLength={500} onChange={(e) => setQuestion(e.target.value)} />}
        </label>
        <label>Scripted model reply
          <input value={reply} maxLength={500} onChange={(e) => setReply(e.target.value)} />
        </label>
        {tooLong && <p role="alert">Use up to 12 questions with up to 500 characters each.</p>}
        <button className="button editor-check" disabled={busy || tooLong}>
          <Play size={14} /> Run with these inputs
        </button>
      </form>
    </details>
  );
}
