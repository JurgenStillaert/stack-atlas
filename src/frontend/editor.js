import * as monaco from "monaco-editor/esm/vs/editor/editor.api";
import "monaco-editor/esm/vs/basic-languages/python/python.contribution";
import "monaco-editor/esm/vs/editor/contrib/placeholderText/browser/placeholderText.contribution.js";
import EditorWorker from "monaco-editor/esm/vs/editor/editor.worker?worker";

self.MonacoEnvironment = { getWorker: () => new EditorWorker() };
monaco.editor.defineTheme("stack-atlas", {
  base: "vs-dark",
  inherit: true,
  rules: [
    { token: "comment", foreground: "98A4BC", fontStyle: "italic" },
    { token: "keyword", foreground: "C4A7FF" },
    { token: "string", foreground: "9EE8C8" },
    { token: "number", foreground: "F7C08E" },
    { token: "delimiter", foreground: "AABAD2" },
  ],
  colors: {
    "editor.background": "#0F1521",
    "editor.foreground": "#E5EAFA",
    "editorLineNumber.foreground": "#78859E",
    "editorLineNumber.activeForeground": "#C6CEEB",
    "editor.lineHighlightBackground": "#171F31",
    "editorCursor.foreground": "#C4B4FF",
    "editor.selectionBackground": "#36345E",
  },
});

export function mountEditor(container, code, placeholder, onChange, onRun) {
  const editor = monaco.editor.create(container, {
    value: code,
    language: "python",
    theme: "stack-atlas",
    automaticLayout: true,
    minimap: { enabled: false },
    fontSize: 15,
    lineHeight: 25,
    fontFamily: "Consolas, 'Liberation Mono', monospace",
    tabSize: 4,
    insertSpaces: true,
    scrollBeyondLastLine: false,
    lineNumbersMinChars: 3,
    glyphMargin: false,
    folding: true,
    renderLineHighlight: "line",
    padding: { top: 22, bottom: 18 },
    wordWrap: "on",
    ariaLabel: "Python exercise editor",
    placeholder,
    fixedOverflowWidgets: true,
    accessibilitySupport: "auto",
    overviewRulerBorder: false,
  });
  editor.onDidChangeModelContent(() => onChange(editor.getValue()));
  editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter, onRun);
  const model = editor.getModel();
  return {
    focus: () => editor.focus(),
    dispose() {
      editor.dispose();
      model?.dispose();
    },
  };
}
