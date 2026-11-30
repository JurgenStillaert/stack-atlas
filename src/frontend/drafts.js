import { api, lessonPath } from "./api";

let activeWriter = null;
export function useActiveWriter(writer) {
  activeWriter = writer;
  return () => {
    if (activeWriter === writer) activeWriter = null;
  };
}
export function flushActiveDraft() {
  return activeWriter?.flush() ?? Promise.resolve();
}

export function draftWriter(courseId, id, initialCode, initialRevision, notify) {
  const path = lessonPath(courseId, id) + "/draft";
  let saved = initialCode,
    current = initialCode,
    revision = initialRevision,
    timer,
    writing,
    conflict;
  function flush() {
    clearTimeout(timer);
    if (conflict) return Promise.reject(conflict);
    if (writing) return writing;
    if (saved === current) return Promise.resolve();
    writing = (async () => {
      while (saved !== current) {
        const snapshot = current;
        notify("Saving…");
        const result = await api(path, "PUT", {
          code: snapshot,
          baseRevision: revision,
        });
        revision = result.draftRevision;
        saved = snapshot;
      }
      notify("Saved");
    })()
      .catch((error) => {
        if (error.status === 409) {
          conflict = error;
          notify("Draft conflict");
        } else notify("Save failed · retry");
        throw error;
      })
      .finally(() => {
        writing = undefined;
      });
    return writing;
  }
  const delayed = () => flush().catch(() => {});
  return {
    update(value) {
      current = value;
      if (conflict) return;
      clearTimeout(timer);
      notify("Unsaved");
      timer = setTimeout(delayed, 380);
    },
    value: () => current,
    revision: () => revision,
    dirty: () => saved !== current,
    flush,
    reloadSaved() {
      clearTimeout(timer);
      current = saved;
      window.location.reload();
    },
    onPageHide() {
      if (saved !== current && !conflict)
        api(
          path,
          "PUT",
          { code: current, baseRevision: revision },
          { keepalive: true },
        ).catch(() => {});
    },
  };
}
