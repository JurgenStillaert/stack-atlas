import React, { useState } from "react";
import { Copy, Download, FileCode2, GitCompareArrows } from "lucide-react";
import { Dialog } from "./shared";
import "./solution-comparison.css";

const previewLimit = 150;

function previewLines(source) {
  if (!source) return [];
  return source.replace(/\r\n/g, "\n").replace(/\n$/, "").split("\n");
}

// Match identical lines in their original order, even when an insertion shifts the rest.
function alignedLines(left, right) {
  const lengths = Array.from({ length: left.length + 1 }, () => new Uint16Array(right.length + 1));
  for (let i = left.length - 1; i >= 0; i--) {
    for (let j = right.length - 1; j >= 0; j--) {
      lengths[i][j] = left[i] === right[j]
        ? 1 + lengths[i + 1][j + 1]
        : Math.max(lengths[i + 1][j], lengths[i][j + 1]);
    }
  }
  const leftMatches = new Set();
  const rightMatches = new Set();
  let i = 0;
  let j = 0;
  while (i < left.length && j < right.length) {
    if (left[i] === right[j]) {
      leftMatches.add(i++);
      rightMatches.add(j++);
    } else if (lengths[i + 1][j] >= lengths[i][j + 1]) {
      i++;
    } else {
      j++;
    }
  }
  return [leftMatches, rightMatches];
}

function SourcePane({ title, lines, matches, reference = false }) {
  return <section className={"compare-pane " + (reference ? "reference" : "learner")} aria-label={title}>
    <h3><FileCode2 size={16} />{title}</h3>
    {lines.length ? <ol aria-label={title + " source"}>
      {lines.slice(0, previewLimit).map((line, i) => (
        <li key={i} className={matches.has(i) ? "" : "different"}>
          <span className="source-line-no" aria-hidden="true">{i + 1}</span>
          <code>{line || " "}</code>
        </li>
      ))}
    </ol> : <p className="compare-empty">This draft is empty.</p>}
    {lines.length > previewLimit && <p className="compare-empty">Showing the first {previewLimit} of {lines.length} lines.</p>}
  </section>;
}

export function SolutionComparison({ draft, solution, onClose, onDownload }) {
  const [copyState, setCopyState] = useState("");
  const left = previewLines(draft);
  const right = previewLines(solution);
  const [leftMatches, rightMatches] = alignedLines(left.slice(0, previewLimit), right.slice(0, previewLimit));
  async function copyDraft() {
    try {
      await navigator.clipboard.writeText(draft);
      setCopyState("Draft copied.");
    } catch {
      setCopyState("Clipboard access is unavailable. Use Download draft to keep a copy.");
    }
  }
  return <Dialog title="Compare solutions" onClose={onClose}>
    <div className="solution-comparison">
      <h2><GitCompareArrows size={23} />Compare solutions</h2>
      <p>Highlighted lines differ between the two versions. Other implementations can pass the same checks.</p>
      <div className="compare-grid">
        <SourcePane title="Your draft" lines={left} matches={leftMatches} />
        <SourcePane title="Reference solution" lines={right} matches={rightMatches} reference />
      </div>
      <div className="compare-actions">
        <button className="button outline small" onClick={copyDraft}><Copy size={15} />Copy my draft</button>
        <button className="button outline small" onClick={onDownload}><Download size={15} />Download draft</button>
        <button className="button primary small" onClick={onClose}>Return to editor</button>
      </div>
      {copyState && <p role="status">{copyState}</p>}
    </div>
  </Dialog>;
}
