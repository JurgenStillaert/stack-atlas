import React, { useState } from "react";
import { Activity, ArrowRight, Check, ChevronDown, Circle, CircleCheck, RotateCcw } from "lucide-react";
import "./skill-evidence.css";

const states = {
  "passed-alone": { label: "Passed without in-app help", icon: CircleCheck, tone: "independent" },
  "passed-helped": { label: "Passed with help", icon: Check, tone: "assisted" },
  completed: { label: "Completion recorded", icon: Check, tone: "assisted" },
  "self-reviewed": { label: "Self-review recorded", icon: Check, tone: "assisted" },
  retry: { label: "Ready for another check", icon: RotateCcw, tone: "practice" },
  practicing: { label: "Practicing", icon: Activity, tone: "practice" },
  reviewed: { label: "Guidance opened", icon: Activity, tone: "practice" },
  unseen: { label: "No checks yet", icon: Circle, tone: "unseen" },
};

const date = new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric", year: "numeric" });

export function SkillEvidence({ skills, openLesson }) {
  const [filter, setFilter] = useState("all");
  if (!skills?.length) return null;
  const statuses = {
    passed: ["passed-alone", "passed-helped", "completed"],
    practice: ["retry", "practicing", "reviewed", "unseen"],
    "self-review": ["self-reviewed"],
  };
  const rows = filter === "all" ? skills : skills.filter(item => statuses[filter].includes(item.status));
  return <section className="skill-evidence" aria-labelledby="skill-evidence-title">
    <header>
      <div><h2 id="skill-evidence-title">Skill evidence</h2><p>Your saved work and behavior checks for each course skill.</p></div>
      <label className="evidence-filter">Show
        <select aria-label="Filter skill evidence" value={filter} onChange={e => setFilter(e.target.value)}>
          <option value="all">All skills</option><option value="practice">Skills to practice</option><option value="passed">Passed skills</option>
          {skills.some(item => item.status === "self-reviewed") && <option value="self-review">Self-reviewed skills</option>}
        </select>
      </label>
    </header>
    <ul>{rows.map(item => {
      const state = states[item.status] || states.unseen;
      const Icon = state.icon;
      return <li key={item.lessonId}>
        <div className="evidence-name"><strong>{item.skill}</strong>
          <small>{item.checks} {item.checks === 1 ? "check" : "checks"}{item.lastCheck && " · Last checked " + date.format(new Date(item.lastCheck))}</small>
        </div>
        <span className={"evidence-status " + state.tone}><Icon size={14} />{state.label}</span>
        <button type="button" onClick={() => openLesson(item.lessonId)} aria-label={"Open lesson for " + item.skill}>Open lesson <ArrowRight size={14}/></button>
      </li>;
    })}</ul>
    {rows.length === 0 && <p className="evidence-empty">No skills match this filter yet.</p>}
    <details className="evidence-legend">
      <summary>How this evidence is recorded <ChevronDown size={14}/></summary>
      <p>A passing check records whether you used the lesson tutor, opened exercise hints or viewed the reference solution before submitting. Running a worked example leaves your skill evidence unchanged. Your strongest recorded result stays visible when you revisit a skill.</p>
    </details>
  </section>;
}

