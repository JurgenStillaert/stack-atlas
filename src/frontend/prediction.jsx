import React, { useState } from "react";
import { CheckCircle2, Lightbulb, Play, RotateCcw } from "lucide-react";
import "./prediction.css";

export function Prediction({ prediction, runExample, busy }) {
  const [choice, setChoice] = useState(null);
  const [reviewed, setReviewed] = useState(false);
  if (!prediction) return null;

  const correct = choice === prediction.answer;
  return (
    <section className="prediction-card" aria-labelledby="prediction-title">
      <h3 id="prediction-title"><Lightbulb size={17} />Predict the output</h3>
      <fieldset disabled={reviewed}>
        <legend>{prediction.prompt}</legend>
        {prediction.options.map(([answer], index) => (
          <label className={choice === index ? "chosen" : ""} key={answer}>
            <input name="prediction" type="radio" checked={choice === index}
              onChange={() => setChoice(index)} />
            <span>{answer}</span>
          </label>
        ))}
      </fieldset>
      {reviewed ? <>
        <div className="prediction-feedback" role="status">
          <strong>{correct ? "Prediction confirmed." : "Look at the code again."}</strong>
          <span>{prediction.options[choice][1]}</span>
        </div>
        <div className="prediction-actions">
          <button className="button outline small" disabled={busy} onClick={runExample}>
            <Play size={15} /> Run to verify
          </button>
          <button className="text-action" onClick={() => { setChoice(null); setReviewed(false); }}>
            <RotateCcw size={14} /> Try again
          </button>
        </div>
      </> : <button className="button outline small" disabled={choice === null}
        onClick={() => setReviewed(true)}>
        <CheckCircle2 size={15} /> Check prediction
      </button>}
    </section>
  );
}
