/** The two models on this Mac, and any download in flight - one owner.
 *
 * Three places show the same facts (the first-run screen, the hub on the
 * home screen, the settings panel's empty tab) and any of them can start a
 * download; each used to keep its own copy of "what is installed" and
 * "what is being fetched", so a download started in one was invisible from
 * the others and a panel closed over a running download forgot it. The
 * engine's progress arrives as events, and the completion as an orphan
 * reply (a download outlives any sane request timeout), so this listens
 * once for the whole app.
 */
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { invoke } from "@tauri-apps/api/core";
import { listen } from "@tauri-apps/api/event";
import { engineMessage, text } from "../i18n";
import type { Language, LibraryId, ModelStatus } from "./readingSources";
import { downloadEndNote, endBuildDownload, removeModel, type RemovalCalls, type RemovalOutcome } from "./modelRemoval";
import { jobAfterProgress, type RemovalId } from "./voiceLibrary";

export type ModelJob = {
  /** Which language's model, when this app started the download; null for
   * one already running when the app looked (the message says which). */
  target: Language | "translator" | "voxcpm" | null;
  /** The VieNeu build a "vi" job fetches ("fp32" or "int8"): the status still
   * names the old precision while a switch is under way, so the row cannot
   * read it from there. */
  build?: string;
  progress: number | null;
  message: string | null;
};

export type Models = {
  status: ModelStatus | null;
  setStatus: (status: ModelStatus) => void;
  refresh: () => void;
  job: ModelJob | null;
  /** The last outcome worth a sentence - a cancellation, a failure - until
   * the next action clears it. */
  note: string | null;
  downloadVietnamese: (precision: string) => Promise<void>;
  downloadEnglish: () => Promise<void>;
  downloadTranslator: () => Promise<void>;
  removeTranslator: () => Promise<void>;
  cancel: () => void;
  downloadVoxcpm: () => Promise<void>;
  /** The library (or the translator) being removed, and what it says while it goes. */
  removing: { id: RemovalId; message: string | null } | null;
  /** Remove one library. Only ever called from the confirm dialog. */
  removeLibrary: (id: LibraryId) => Promise<void>;
};

/** The engine calls a removal makes, through the shell. */
function engineCalls(): RemovalCalls {
  const request = <T,>(method: string, params: Record<string, string>) =>
    invoke<{ result: T }>("engine_request", { method, params }).then((reply) => reply?.result);
  return {
    setPrecision: (precision) => request("model.set_precision", { precision }),
    restart: () => invoke("restart_engine"),
    status: () => request<ModelStatus>("model.status", {}),
    remove: (params) => request<{ removed?: boolean }>("model.remove_build", params),
  };
}

/** What the person is told after a removal; nothing when it went. */
function noteFor(outcome: RemovalOutcome): string | null {
  if (outcome.kind === "switch_failed") return text("voicelib.switch_failed");
  if (outcome.kind === "not_removed") return text("voicelib.not_removed");
  if (outcome.kind === "failed") return engineMessage(outcome.error);
  return null;
}

export function useModels(): Models {
  const [status, setStatus] = useState<ModelStatus | null>(null);
  const [job, setJob] = useState<ModelJob | null>(null);
  const [note, setNote] = useState<string | null>(null);
  const [removing, setRemoving] = useState<Models["removing"]>(null);
  /** The VieNeu precision in use when a download switched the engine to another
   * build; put back if that download does not finish. Null: nothing to put back. */
  const switchedFrom = useRef<string | null>(null);

  const refresh = useCallback(() => {
    invoke<{ result: ModelStatus }>("engine_request", { method: "model.status", params: {} })
      .then((reply) => setStatus(reply.result))
      .catch(() => undefined);
  }, []);

  useEffect(() => {
    const progress = listen<{ progress: number; message: string }>(
      "engine:model_progress",
      (event) => {
        // Thousands of unpack events must not re-render the app each: an
        // event that changes nothing visible keeps the job as it is.
        setJob((current) => jobAfterProgress(current, {
          progress: event.payload.progress,
          message: event.payload.message,
        }));
      },
    );
    const finished = listen<{ ok: boolean; error?: string; result?: { cancelled?: boolean } }>(
      "engine:orphan_reply",
      (event) => {
        const cancelled = Boolean(event.payload.result?.cancelled);
        const note = cancelled
          ? text("model.cancelled")
          : event.payload.ok
            ? null
            : event.payload.error ? engineMessage(event.payload.error) : null;
        const previous = switchedFrom.current;
        switchedFrom.current = null;
        if (!previous || (event.payload.ok && !cancelled)) {
          setJob(null);
          setNote(note);
          refresh();
          return;
        }
        // A build download that did not finish: the engine goes back to the build
        // that was in use. The job stays until it has, so nothing starts under it.
        setJob((current) => current && { ...current, progress: null, message: text("model.restarting") });
        const end = cancelled ? "cancelled" : "failed";
        void endBuildDownload(end, previous, engineCalls()).then((settled) => {
          setJob(null);
          setNote(downloadEndNote(settled, end, true, note));
          refresh();
        });
      },
    );
    return () => {
      progress.then((unlisten) => unlisten());
      finished.then((unlisten) => unlisten());
    };
  }, [refresh]);

  const downloadVietnamese = useCallback(async (precision: string) => {
    setNote(null);
    setJob({ target: "vi", build: precision, progress: null, message: text("model.preparing") });
    try {
      // The build loads at construction, so another build means another
      // engine process; the download then runs INSIDE the new process, so
      // the bytes land where it will look for them.
      if (precision !== status?.precision) {
        switchedFrom.current = status?.precision ?? null;
        await invoke("engine_request", {
          method: "model.set_precision",
          params: { precision },
        });
        setJob({ target: "vi", build: precision, progress: null, message: text("model.restarting") });
        await invoke("restart_engine");
        setJob({ target: "vi", build: precision, progress: null, message: text("model.preparing") });
      }
      await invoke("prepare_model");
    } catch (error) {
      // The switch or the download call itself failed: no orphan reply will come.
      const previous = switchedFrom.current;
      switchedFrom.current = null;
      const settled = await endBuildDownload("failed", previous, engineCalls());
      setNote(downloadEndNote(settled, "failed", previous !== null, engineMessage(error)));
      setJob(null);
    }
  }, [status?.precision]);

  const downloadEnglish = useCallback(async () => {
    setNote(null);
    setJob({ target: "en", progress: null, message: text("model.english_downloading") });
    try {
      await invoke("prepare_model", { model: "english" });
    } catch (error) {
      setNote(engineMessage(error));
      setJob(null);
    }
  }, []);

  // RE-PLAY-031: the translator downloads through the same job as a voice.
  const downloadTranslator = useCallback(async () => {
    setNote(null);
    setJob({ target: "translator", progress: null, message: text("hub.translator_downloading") });
    try {
      await invoke("prepare_model", { model: "translator" });
    } catch (error) {
      setNote(engineMessage(error));
      setJob(null);
    }
  }, []);

  const removeTranslator = useCallback(async () => {
    setNote(null);
    // Locks the rows (and the translator's own buttons) until it is gone.
    setRemoving({ id: "translator", message: null });
    try {
      setNote(noteFor(await removeModel("translator", status, engineCalls())));
    } finally {
      setRemoving(null);
      refresh();
    }
  }, [status, refresh]);

  // The download's own word (16/09). It used to be the reading's stop,
  // which also served a Dừng pressed while a download ran - and cancelled
  // the download nobody meant to cancel. The engine answers from inside
  // the download, and the orphan reply then says "cancelled".
  const cancel = useCallback(() => {
    void invoke("engine_request", { method: "model.cancel", params: {} }).catch(() => undefined);
  }, []);

  const downloadVoxcpm = useCallback(async () => {
    setNote(null);
    setJob({ target: "voxcpm", progress: null, message: text("model.voxcpm_downloading") });
    try {
      await invoke("prepare_model", { model: "voxcpm" });
    } catch (error) {
      setNote(engineMessage(error));
      setJob(null);
    }
  }, []);

  /* One removal, whichever library. The VieNeu build the engine is set to is
     the one case with steps; `removeModel` owns them and their rollback. */
  const removeLibrary = useCallback(async (id: LibraryId) => {
    setNote(null);
    setRemoving({ id, message: null });
    try {
      const outcome = await removeModel(id, status, {
        ...engineCalls(),
        onRestarting: () => setRemoving({ id, message: text("model.restarting") }),
      });
      setNote(noteFor(outcome));
    } finally {
      setRemoving(null);
      refresh();
    }
  }, [status, refresh]);

  return useMemo(() => ({
    status, setStatus, refresh, job, note, removing,
    downloadVietnamese, downloadEnglish, downloadTranslator, cancel, removeTranslator,
    downloadVoxcpm, removeLibrary,
  }), [status, refresh, job, note, removing, downloadVietnamese, downloadEnglish, downloadTranslator, cancel, removeTranslator, downloadVoxcpm, removeLibrary]);
}
