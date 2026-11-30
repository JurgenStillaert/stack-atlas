import React from "react";
import { CheckCircle2, CircleAlert, ChevronDown } from "lucide-react";
import "./check-report.css";

export function CheckReport({ cases, children }) {
  if (!Array.isArray(cases) || !cases.length) return children;
  const passedCount = cases.filter((item) => item.passed).length;
  const firstMismatch = cases.findIndex((item) => !item.passed);
  return (
    <section className="case-report" aria-label="Check results">
      <header><h3>Check results</h3><span>{passedCount} of {cases.length} passed</span></header>
      {cases.map((item, index) => {
        const Icon = item.passed ? CheckCircle2 : CircleAlert;
        return (
          <details className={item.passed ? "case-pass" : "case-fail"} key={item.name}
            open={index === firstMismatch}>
            <summary>
              <Icon size={16} aria-label={item.passed ? "Passed" : "Needs attention"} />
              <strong>{item.name}</strong><ChevronDown size={15} />
            </summary>
            <div className="case-evidence">
              <p><b>Input</b> <code>{item.input}</code></p>
              <dl><div><dt>Expected</dt><dd>{item.expected}</dd></div>
                <div><dt>Observed</dt><dd>{item.observed}</dd></div></dl>
              {item.action && <p className="case-action"><b>Next step</b> {item.action}</p>}
            </div>
          </details>
        );
      })}
      <details className="case-raw"><summary>Raw output</summary>{children}</details>
    </section>
  );
}
