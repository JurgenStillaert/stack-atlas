import React from "react";
import { ChevronDown, ListChecks } from "lucide-react";
import "./success-criteria.css";

export function SuccessCriteria({ criteria }) {
  if (!criteria?.length) return null;
  return (
    <details className="success-criteria">
      <summary>
        <ListChecks size={17} aria-hidden="true" />
        <span>Success criteria</span>
        <ChevronDown className="criteria-toggle" size={15} aria-hidden="true" />
      </summary>
      <ul>
        {criteria.map((item, index) => <li key={index}>
          {Array.isArray(item) ? <><strong>{item[0]}</strong><span>{item[1]}</span></> : <span>{item}</span>}
        </li>)}
      </ul>
    </details>
  );
}
