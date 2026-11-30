import React, { useEffect, useRef } from "react";
import { X, LoaderCircle, TriangleAlert } from "lucide-react";

export function Brand() {
  return (
    <span className="atlas-brand">
      <svg
        className="atlas-mark"
        width="35"
        height="35"
        viewBox="0 0 36 36"
        fill="none"
        aria-hidden="true"
      >
        <path d="M3 13 18 4l15 9-15 9L3 13Z" fill="#C0B2FF" />
        <path
          d="m3 19 4.5-2.6L18 22.7l10.5-6.3L33 19l-15 9-15-9Z"
          fill="#9980FB"
        />
        <path
          d="m3 25 4.5-2.6L18 28.7l10.5-6.3L33 25l-15 9-15-9Z"
          fill="#745BE7"
        />
      </svg>
      Stack Atlas
    </span>
  );
}

export function Dialog({ title, onClose, children }) {
  const ref = useRef(null);
  const close = useRef(onClose);
  close.current = onClose;
  useEffect(() => {
    const el = ref.current;
    const opener = document.activeElement;
    el.showModal();
    function cancel(event) {
      event.preventDefault();
      close.current();
    }
    el.addEventListener("cancel", cancel);
    return () => {
      el.removeEventListener("cancel", cancel);
      el.close();
      opener?.focus?.();
    };
  }, []);
  return (
    <dialog
      ref={ref}
      className="dialog"
      aria-label={title}
      onClick={(e) => {
        if (e.target === ref.current) onClose();
      }}
    >
      <div className="dialog-inner">
        <button
          className="icon-button close"
          onClick={onClose}
          aria-label="Close"
        >
          <X />
        </button>
        {children}
      </div>
    </dialog>
  );
}

export function Problem({ children }) {
  return (
    <div className="problem" role="alert">
      <TriangleAlert size={16} />
      <span>{children}</span>
    </div>
  );
}

export function Pending({ label = "Loading…" }) {
  return (
    <div className="pending" role="status">
      <LoaderCircle className="spin" size={18} />
      {label}
    </div>
  );
}

export function InlineText({ children }) {
  return String(children ?? "")
    .split(/(`[^`]+`)/)
    .map((piece, i) =>
      piece.startsWith("`") ? <code key={i}>{piece.slice(1, -1)}</code> : piece,
    );
}
