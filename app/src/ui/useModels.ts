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
import { useCallback, useEffect, useMemo, useState } from "react";
import { invoke } from "@tauri-apps/api/core";
import { listen } from "@tauri-apps/api/event";
import { engineMessage, text } from "../i18n";
import type { Language, LibraryId, ModelStatus } from "./readingSources";
import { canSwitchBeforeRemove } from "./voiceLibrary";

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
  /** The library being removed, and what it says while it goes. */
  removing: { id: LibraryId; message: string | null } | null;
  /** Remove one library. Only ever called from the confirm dialog. */
  removeLibrary: (id: LibraryId) => Promise<void>;
};

export function useModels(): Models {
  const [status, setStatus] = useState<ModelStatus | null>(null);
  const [job, setJob] = useState<ModelJob | null>(null);
  const [note, setNote] = useState<string | null>(null);
  const [removing, setRemoving] = useState<Models["removing"]>(null);

  const refresh = useCallback(() => {
    invoke<{ result: ModelStatus }>("engine_request", { method: "model.status", params: {} })
      .then((reply) => setStatus(reply.result))
      .catch(() => undefined);
  }, []);

  useEffect(() => {
    const progress = listen<{ progress: number; message: string }>(
      "engine:model_progress",
      (event) => {
        setJob((current) => ({
          target: current?.target ?? null,
          build: current?.build,
          progress: event.payload.progress,
          message: event.payload.message,
        }));
      },
    );
    const finished = listen<{ ok: boolean; error?: string; result?: { cancelled?: boolean } }>(
      "engine:orphan_reply",
      (event) => {
        setJob(null);
        setNote(
          event.payload.result?.cancelled
            ? text("model.cancelled")
            : event.payload.ok
              ? null
              : event.payload.error ? engineMessage(event.payload.error) : null,
        );
        refresh();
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
      setNote(engineMessage(error));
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
    try {
      await invoke("engine_request", { method: "model.remove_build", params: { engine: "translator" } });
    } catch (error) {
      setNote(engineMessage(error));
    }
    refresh();
  }, [refresh]);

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
     the one case with steps: the other build takes over first (set the
     precision, restart), and the old one goes only if the other came up
     ready - a Mac is never left with a build that cannot load. */
  const removeLibrary = useCallback(async (id: LibraryId) => {
    setNote(null);
    setRemoving({ id, message: null });
    try {
      if (id === "kokoro") {
        await invoke("engine_request", { method: "model.remove_build", params: { engine: "english" } });
      } else if (id === "voxcpm") {
        await invoke("engine_request", { method: "model.remove_build", params: { engine: "voxcpm" } });
      } else {
        const build = id === "vieneu-fp32" ? "fp32" : "int8";
        const other = status ? canSwitchBeforeRemove(status, build) : null;
        if (other) {
          await invoke("engine_request", { method: "model.set_precision", params: { precision: other } });
          setRemoving({ id, message: text("model.restarting") });
          await invoke("restart_engine");
          const now = await invoke<{ result: ModelStatus }>("engine_request", { method: "model.status", params: {} });
          if (!now.result.ready || now.result.precision !== other) {
            setNote(text("voicelib.switch_failed"));
            return;
          }
        }
        await invoke("engine_request", { method: "model.remove_build", params: { precision: build } });
      }
    } catch (error) {
      setNote(engineMessage(error));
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
