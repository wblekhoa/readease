/** Removing a library or the translator, in the order the engine needs.
 *
 * One case has steps: the VieNeu build the engine is configured for, while
 * the other build is whole on disk. The other build takes over first (set the
 * precision, restart, check it came up ready) and only then does the old one
 * go. If any step of that switch fails, the precision is set back, the engine
 * restarted and nothing is removed - a Mac is never left configured for a
 * build that cannot load (RE-VOICE-020). The engine calls are parameters, so
 * every failure point has a test without a shell.
 */
import type { LibraryId, ModelStatus } from "./readingSources.ts";
import { text } from "../i18n.ts";
import { buildWhole, canSwitchBeforeRemove } from "./voiceLibrary.ts";

export type RemovalCalls = {
  setPrecision: (precision: string) => Promise<unknown>;
  restart: () => Promise<unknown>;
  status: () => Promise<ModelStatus>;
  /** `model.remove_build` with these params; the engine answers `{removed}`. */
  remove: (params: Record<string, string>) => Promise<{ removed?: boolean } | null | undefined>;
  /** The switch has started restarting the engine (the row says so). */
  onRestarting?: () => void;
};

export type RemovalOutcome =
  | { kind: "removed" }
  /** The engine answered `removed: false`: it could not finish (part of the files may be gone). */
  | { kind: "not_removed" }
  /** The switch to the other build failed: nothing was removed. `restored`
   * says whether setting the precision back and restarting worked. */
  | { kind: "switch_failed"; restored: boolean }
  /** The removal itself threw. After a good switch the engine stays on the
   * other build, which came up ready; both builds are still on disk. */
  | { kind: "failed"; error: unknown };

export type RemovalTarget = LibraryId | "translator";

function paramsOf(target: RemovalTarget): Record<string, string> {
  if (target === "translator") return { engine: "translator" };
  if (target === "kokoro") return { engine: "english" };
  if (target === "voxcpm") return { engine: "voxcpm" };
  return { precision: target === "vieneu-fp32" ? "fp32" : "int8" };
}

/** Put the engine back on the build it was on. False when that failed too. */
async function rollBack(build: string, calls: RemovalCalls): Promise<boolean> {
  try {
    await calls.setPrecision(build);
    await calls.restart();
    return true;
  } catch {
    return false;
  }
}

export async function removeModel(
  target: RemovalTarget,
  status: ModelStatus | null,
  calls: RemovalCalls,
): Promise<RemovalOutcome> {
  const params = paramsOf(target);
  const build = params.precision;
  const other = build && status ? canSwitchBeforeRemove(status, build) : null;
  if (build && other) {
    try {
      await calls.setPrecision(other);
      calls.onRestarting?.();
      await calls.restart();
      const now = await calls.status();
      if (!now.ready || now.precision !== other) throw new Error("the other build did not come up ready");
    } catch {
      return { kind: "switch_failed", restored: await rollBack(build, calls) };
    }
  }
  try {
    const answer = await calls.remove(params);
    return answer?.removed === false ? { kind: "not_removed" } : { kind: "removed" };
  } catch (error) {
    return { kind: "failed", error };
  }
}

/** How a VieNeu build download that switched the engine to another build
 * ended. Starting one sets the precision to the build being fetched and
 * restarts the engine, so a download that does not finish would leave the Mac
 * configured for a build that is not here (RE-VOICE-021). */
export type DownloadEnd = "done" | "cancelled" | "failed";

export type DownloadSettled =
  /** Nothing to put back: the download finished, or no switch was made. */
  | { kind: "kept"; /** The status was read and no VieNeu build is whole: nothing to choose. */ none?: boolean }
  | { kind: "restored" }
  /** Setting the precision back or the restart failed: the person is told. */
  | { kind: "restore_failed" };

/** Put the precision in use before the download back when it was cancelled or
 * failed, and only when that build is whole on disk: a Mac that never had it
 * would restart the engine for a build that cannot read. `previous` is null
 * when the download did not switch builds. When the status cannot be read the
 * build is not known to be whole, so it is left as it is. */
export async function endBuildDownload(
  end: DownloadEnd,
  previous: string | null,
  calls: Pick<RemovalCalls, "setPrecision" | "restart" | "status">,
): Promise<DownloadSettled> {
  if (end === "done" || !previous) return { kind: "kept" };
  if (previous === "fp32" || previous === "int8") {
    const status = await calls.status().catch(() => null);
    if (!status) return { kind: "kept" };
    if (!buildWhole(status, previous)) {
      // No build to put back. With the other one whole too there is a build to choose; with neither, none.
      return { kind: "kept", none: !(["fp32", "int8"] as const).some((build) => buildWhole(status, build)) };
    }
  }
  return (await rollBack(previous, calls as RemovalCalls)) ? { kind: "restored" } : { kind: "restore_failed" };
}

/** The engine's message, closed with a mark, then the sentence after it. */
function joined(note: string | null, sentence: string): string {
  const said = note?.trim();
  return said ? `${/[.!?…]$/.test(said) ? said : `${said}.`} ${sentence}` : sentence;
}

/** What the person reads when a build download that switched builds ends
 * without finishing. Set back: the note the end already had (the engine is
 * where it was). Kept: the engine stays on the build that was being fetched,
 * so the person is asked to choose a build, unless no build is whole at all
 * (`none`): then the note says none is ready, as there is nothing to choose.
 * `note` is null for a failure the
 * engine gave no message for. */
export function downloadEndNote(
  settled: DownloadSettled,
  end: DownloadEnd,
  switched: boolean,
  note: string | null,
): string | null {
  if (settled.kind === "restore_failed") return text("model.restore_failed");
  if (settled.kind !== "kept" || !switched || end === "done") return note;
  if (settled.none) return end === "cancelled" ? text("model.cancelled_none") : joined(note, text("model.none_ready"));
  if (end === "cancelled") return text("model.cancelled_kept");
  return joined(note, text("model.choose_build"));
}

/** The note for a build download that ended without finishing: put the
 * earlier build back when that applies, then say what happened. `previous` is
 * null when no switch was made (the engine was not set to the new build, e.g.
 * setting the precision itself failed), so nothing is put back and no build
 * is asked for. */
export async function settleBuildDownload(
  end: DownloadEnd,
  previous: string | null,
  note: string | null,
  calls: Pick<RemovalCalls, "setPrecision" | "restart" | "status">,
): Promise<string | null> {
  return downloadEndNote(await endBuildDownload(end, previous, calls), end, previous !== null, note);
}
