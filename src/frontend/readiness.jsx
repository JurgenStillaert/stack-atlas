import React, { useState } from "react";
import { Dialog } from "./shared";
import "./readiness.css";

const pythonSkills = [
  {
    title: "Read a Python function",
    source: "https://docs.python.org/3/tutorial/datastructures.html#dictionaries",
    cases: [
      {
        code: 'def subject(ticket):\n    return ticket["subject"]\n\nticket = {"id": 14, "subject": "Late delivery"}\nprint(subject(ticket))',
        prompt: "What text does the caller receive?",
        answer: "Late delivery",
        explanation: "The argument is a dictionary. The function looks up its subject key and returns that value to the caller."
      },
      {
        code: 'def city(record):\n    return record["city"]\n\nprint(city({"name": "Ari", "city": "Ghent"}))',
        prompt: "What does the program print?",
        answer: "Ghent",
        explanation: "The city key selects Ghent. The name field is never read."
      }
    ]
  },
  {
    title: "Inspect parsed JSON",
    source: "https://docs.python.org/3/library/json.html#json.loads",
    cases: [
      {
        code: 'import json\n\nraw = \'{"replies":[{"text":"Ready"},{"text":"Waiting"}]}\'\ndata = json.loads(raw)\nprint(data["replies"][1]["text"])',
        prompt: "Which reply will appear?",
        answer: "Waiting",
        explanation: "After parsing, replies is a Python list. Index 1 selects its second dictionary, and the text key gives Waiting."
      },
      {
        code: 'import json\n\nraw = \'{"cities":[{"label":"Bruges"},{"label":"Lille"}]}\'\nprint(json.loads(raw)["cities"][0]["label"])',
        prompt: "Which city will appear?",
        answer: "Bruges",
        explanation: "Python list indexing starts at zero. The first dictionary holds the label Bruges."
      }
    ]
  },
  {
    title: "Locate a failing line",
    source: "https://docs.python.org/3/tutorial/errors.html#exceptions",
    cases: [
      {
        code: 'Traceback (most recent call last):\n  File "client.py", line 12, in <module>\n    preview(item)\n  File "client.py", line 5, in preview\n    return item["text"]\nKeyError: \'text\'',
        prompt: "Which line number should you inspect first?",
        answer: "5",
        explanation: "The last frame points to the dictionary lookup that raised KeyError. Line 12 shows who called the function."
      },
      {
        code: 'Traceback (most recent call last):\n  File "report.py", line 28, in <module>\n    render(records)\n  File "report.py", line 9, in render\n    print(records[0])\nIndexError: list index out of range',
        prompt: "Which line number contains the failing operation?",
        answer: "9",
        explanation: "The last frame shows the indexing operation. The exception tells you the requested element was unavailable."
      }
    ]
  }
];

function normalize(answer) {
  return answer.trim().replace(/^(['"])(.*)\1$/, "$2").toLowerCase();
}

export function ReadinessCheck({ readiness, onClose }) {
  const skills = readiness === "python" ? pythonSkills : readiness;
  const [step, setStep] = useState(0);
  const [variant, setVariant] = useState(0);
  const [answer, setAnswer] = useState("");
  const [feedback, setFeedback] = useState(null);
  const [results, setResults] = useState([]);
  const skill = skills[step];
  const task = skill?.cases[variant];

  function check(event) {
    event.preventDefault();
    setFeedback(normalize(answer) === normalize(task.answer));
  }

  function next() {
    setResults([...results, feedback]);
    setStep(step + 1);
    setVariant(0);
    setAnswer("");
    setFeedback(null);
  }

  return <Dialog title="Check my starting point" onClose={onClose}>
    <div className="readiness">
      {task ? <>
        <p className="readiness-step">Prerequisite {step + 1} of {skills.length}</p>
        <h2>{skill.title}</h2>
        <pre><code>{task.code}</code></pre>
        <form onSubmit={check}>
          <label htmlFor="readiness-answer">{task.prompt}</label>
          <input id="readiness-answer" autoComplete="off" value={answer} required
            readOnly={feedback !== null} onChange={e => setAnswer(e.target.value)}/>
          {feedback === null && <button type="submit" disabled={!answer.trim()}>Check answer</button>}
        </form>
        {feedback !== null && <>
          <div className="readiness-feedback" role="status">
            <strong>{feedback ? "Correct." : "Take another look."}</strong> {task.explanation}
            {!feedback && <> <a href={skill.source} target="_blank" rel="noreferrer">Open the refresher</a>.</>}
          </div>
          <div className="readiness-actions">
            {!feedback && variant === 0 && <button type="button" onClick={() => {
              setVariant(1); setAnswer(""); setFeedback(null);
            }}>Practice another example</button>}
            <button type="button" onClick={next}>{step === skills.length - 1 ? "See results" : "Next skill"}</button>
          </div>
        </>}
      </> : <>
        <h2>Your starting point</h2>
        <ul>{skills.map((item, i) => <li key={item.title}>
          <strong>{item.title}</strong>
          {results[i] ? <span>Ready</span> : <a href={item.source} target="_blank" rel="noreferrer">Review this skill</a>}
        </li>)}</ul>
        <button type="button" onClick={onClose}>Return to course</button>
      </>}
    </div>
  </Dialog>;
}
