/** Where the Apple Books panel stands on macOS's Full Disk Access.
 *
 * macOS refuses the Books folder until the person turns the switch on in
 * System Settings; the panel asks again on focus and every 1.5 s, and once
 * the folder reads after a refusal, the app is relaunched so the grant holds
 * for the whole process. These are the pure parts: which row to show, when
 * to keep asking, and the one-shot note that brings the panel back after the
 * relaunch. */

/** What one read of the shelf came to. */
export type Outcome = "ok" | "refused" | "other";

export type Access = {
  /** The Books folder was refused at some point in this session. */
  refused: boolean;
  /** It reads now, after having been refused. */
  ready: boolean;
};

export const START: Access = { refused: false, ready: false };

export function step(state: Access, outcome: Outcome): Access {
  if (outcome === "refused") return { refused: true, ready: false };
  if (outcome === "ok") return state.refused ? { refused: true, ready: true } : state;
  return state;
}

export type AccessView = "open" | "denied" | "relaunch";

/** "open": the normal panel. "denied": hide Sync, show the access row.
 * "relaunch": the folder reads now; one button restarts the app. */
export function accessView(state: Access): AccessView {
  if (state.ready) return "relaunch";
  return state.refused ? "denied" : "open";
}

/** Keep asking only while refused. */
export function shouldPoll(state: Access): boolean {
  return state.refused && !state.ready;
}

export interface KeyValueStore {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
  removeItem(key: string): void;
}

const REOPEN_KEY = "readease.applebooks.reopen";

/** How long after arming a start still counts as the relaunch it was for. */
const REOPEN_WINDOW_MS = 10 * 60_000;

/** Left just before the relaunch: the next start opens the panel once. A
 * store that throws (blocked storage) only costs that convenience. */
export function armReopen(store: KeyValueStore, now: number = Date.now()): void {
  try { store.setItem(REOPEN_KEY, String(now)); } catch { /* the panel just stays closed */ }
}

/** True while the note is fresh: a note left days ago, from a relaunch that
 * never happened, must not open the panel on some later visit. */
export function peekReopen(store: KeyValueStore, now: number = Date.now()): boolean {
  try {
    const armed = Number(store.getItem(REOPEN_KEY));
    return Number.isFinite(armed) && armed > 0 && now >= armed && now - armed <= REOPEN_WINDOW_MS;
  } catch { return false; }
}

export function clearReopen(store: KeyValueStore): void {
  try { store.removeItem(REOPEN_KEY); } catch { /* nothing to clear */ }
}
