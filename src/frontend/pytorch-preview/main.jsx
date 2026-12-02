import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { ArrowDownToLine, CircleCheck, Layers3, Play, Terminal } from "lucide-react";
import { mountEditor } from "../editor.js";
import "../style.css";
import "./preview.css";

const draftKey = "stack-atlas:pytorch-preview:mse";
const runnerUrl = "http://127.0.0.1:54897/run";
const starter = `import torch


def mean_squared_error(predictions, targets):
    # Vervang dit door je eigen berekening.
    raise NotImplementedError()
`;

function readDraft() {
  try {
    return localStorage.getItem(draftKey) ?? starter;
  } catch {
    return starter;
  }
}

function SetupInstructions() {
  return <section className="setup-card" aria-labelledby="setup-title">
    <h2 id="setup-title"><Terminal size={19} aria-hidden="true" /> Lokale runner starten</h2>
    <p>Je hebt Docker Desktop nodig, of Docker Engine met Compose.</p>
    <a className="preview-download" href="/downloads/stack-atlas-pytorch-runner.zip" download>
      <ArrowDownToLine size={17} aria-hidden="true" /> Download de runner
    </a>
    <ol>
      <li>Pak de ZIP uit en open een terminal in de uitgepakte map.</li>
      <li>Bouw en start de runner. De eerste start downloadt PyTorch.</li>
    </ol>
    <pre className="setup-command"><code>docker compose up --build -d --wait{"\n"}docker compose logs runner</code></pre>
    <p>Plak de code uit de log bij <strong>Koppelcode</strong>. Stop de runner na afloop met <code>docker compose stop</code>.</p>
  </section>;
}

function Preview() {
  const editor = useRef(null);
  const draft = useRef(readDraft());
  const runShortcut = useRef(null);
  const inFlight = useRef(false);
  const tokenInput = useRef(null);
  const [token, setToken] = useState("");
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(null);
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    const mounted = mountEditor(editor.current, draft.current, "", (text) => {
      draft.current = text;
      try {
        localStorage.setItem(draftKey, text);
      } catch {
        // The current draft remains available in the editor.
      }
    }, () => runShortcut.current?.());
    return () => mounted.dispose();
  }, []);

  async function execute(mode) {
    if (inFlight.current) return;
    const pairingCode = token.trim();
    if (!pairingCode) {
      setResult({ label: "Koppelcode nodig", text: "Start de lokale runner en plak de koppelcode uit de log.", error: true });
      tokenInput.current.focus();
      return;
    }

    inFlight.current = true;
    setBusy(mode);
    setResult(null);
    try {
      const response = await fetch(runnerUrl, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${pairingCode}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ code: draft.current, mode }),
        credentials: "omit",
        redirect: "error",
        targetAddressSpace: "loopback",
        signal: AbortSignal.timeout(45_000),
      });
      const payload = await response.json();
      if (!response.ok) {
        setConnected(false);
        setResult({
          label: "Uitvoering geweigerd",
          text: response.status === 401
            ? "Controleer de koppelcode in de log van je lokale runner."
            : payload.error || "De lokale runner kon de opdracht niet verwerken.",
          error: true,
        });
        return;
      }
      const labels = { finished: "Uitgevoerd", passed: "Checks geslaagd", failed: "Uitvoering mislukt" };
      setConnected(true);
      setResult({
        label: labels[payload.status] ?? "Resultaat",
        text: payload.output || "Geen uitvoer.",
        error: payload.status === "failed",
      });
    } catch (error) {
      setConnected(false);
      const text = error.name === "TimeoutError"
        ? "De lokale runner antwoordde niet op tijd. Controleer of Docker de runner gestart heeft."
        : "Controleer of de runner draait. Geef je browser toegang tot localhost als die daarom vraagt.";
      setResult({ label: "Lokale runner onbereikbaar", text, error: true });
    } finally {
      inFlight.current = false;
      setBusy(null);
    }
  }
  runShortcut.current = () => execute("run");

  return <>
    <header className="preview-top">
      <div className="preview-width preview-top-inner">
        <div className="preview-brand"><span className="preview-brand-mark"><Layers3 size={21} aria-hidden="true" /></span> Stack Atlas</div>
        <a href="#setup-title">Runner instellen</a>
      </div>
    </header>
    <main className="preview-width preview-page">
      <header className="preview-heading">
        <p>PyTorch · Lokale oefening</p>
        <h1>Mean squared error</h1>
      </header>
      <div className="preview-layout">
        <aside className="preview-sidebar" aria-label="Oefening en installatie">
          <section className="task-card" aria-labelledby="task-title">
            <h2 id="task-title">De opdracht</h2>
            <p>Bereken de gemiddelde gekwadrateerde fout tussen twee PyTorch-tensors.</p>
            <ul>
              <li>Trek de doelwaarden af van de voorspellingen.</li>
              <li>Kwadrateer de verschillen en bereken het gemiddelde.</li>
              <li>Geef één scalaire tensor terug. Hou de berekening in PyTorch zodat autograd de gradiënten kan berekenen.</li>
            </ul>
            <div className="exercise-example">
              Voor <code>[1, 3]</code> en <code>[2, 1]</code> is het resultaat <code>2.5</code>.
            </div>
          </section>
          <SetupInstructions />
        </aside>
        <section className="workbench" aria-label="Python-oefening">
          <div className="workbench-tools">
            <div className="connection-line">
              <label htmlFor="runner-token">Koppelcode</label>
              <span className={connected ? "connection-status connected" : "connection-status"}>
                <span aria-hidden="true" />{connected ? "Verbonden" : "Lokale runner"}
              </span>
            </div>
            <input id="runner-token" ref={tokenInput} type="password" placeholder="Plak de code uit de runnerlog"
              autoComplete="off" spellCheck={false} value={token} disabled={Boolean(busy)}
              onChange={(event) => {
                setToken(event.target.value);
                setConnected(false);
              }} />
          </div>
          <div className="editor-heading">
            <span>main.py</span>
            <span>Python</span>
          </div>
          <div className="preview-editor" ref={editor} />
          <div className="workbench-actions">
            <div className="run-buttons">
              <button type="button" className="preview-run" onClick={() => execute("run")} disabled={Boolean(busy)}>
                <Play size={16} aria-hidden="true" /> {busy === "run" ? "Draait…" : "Run"}
              </button>
              <button type="button" className="preview-check" onClick={() => execute("check")} disabled={Boolean(busy)}>
                <CircleCheck size={17} aria-hidden="true" /> {busy === "check" ? "Controleert…" : "Check"}
              </button>
            </div>
            <span>Je concept wordt in deze browser bewaard.</span>
          </div>
          <div className="workbench-output" aria-live="polite" aria-busy={Boolean(busy)}>
            <h2>Uitvoer{result ? <span className={result.error ? "result-error" : "result-ok"}>{result.label}</span> : null}</h2>
            {result ? <pre>{result.text}</pre> : <p>{busy ? "Je lokale runner voert de opdracht uit…" : "Gebruik Run voor een voorbeeld en Check om je oplossing te testen."}</p>}
          </div>
        </section>
      </div>
    </main>
  </>;
}

createRoot(document.getElementById("root")).render(<Preview />);
