/** Where the Apple Books panel stands on macOS's Full Disk Access.
 *
 * macOS refuses the Books folder until the person turns the switch on in
 * System Settings; the panel asks again on focus and every 1.5 s. Some Macs
 * apply the grant to the running app at once, some only after a restart: a
 * read that works just shows the normal panel, and while it is still refused
 * after the person has been to Settings and come back, one quiet button
 * offers the restart. These are the pure parts: which row to show, when to
 * keep asking, when to offer the restart, and the one-shot note that brings
 * the panel back after a restart. */

/** What one read of the shelf came to. */
export type Outcome = "ok" | "refused" | "other";

/** The trip to System Settings: not made, started by "Open Settings", the
 * app left (Settings in front), the app in front again. */
export type Trip = "unopened" | "opened" | "away" | "returned";

export type Access = {
  /** The Books folder is refused right now. */
  refused: boolean;
  /** It reads now, after having been refused: the panel says so once. */
  granted: boolean;
  trip: Trip;
};

export const START: Access = { refused: false, granted: false, trip: "unopened" };

export function step(state: Access, outcome: Outcome): Access {
  if (outcome === "refused") return { refused: true, granted: false, trip: state.trip };
  if (outcome === "ok") return state.refused ? { refused: false, granted: true, trip: "unopened" } : state;
  return state;
}

/** "Open Settings" was pressed. Pressing it again keeps a trip already made. */
export function openedSettings(state: Access): Access {
  return state.trip === "returned" ? state : { ...state, trip: "opened" };
}

/** The window lost focus: only a trip that was started goes on. */
export function leftApp(state: Access): Access {
  return state.trip === "opened" ? { ...state, trip: "away" } : state;
}

/** The window has focus again: only a person who had gone away is back. */
export function backInApp(state: Access): Access {
  return state.trip === "away" ? { ...state, trip: "returned" } : state;
}

export type AccessView = "open" | "denied";

/** "open": the normal panel. "denied": hide Sync, show the access row. */
export function accessView(state: Access): AccessView {
  return state.refused ? "denied" : "open";
}

/** Keep asking only while refused. */
export function shouldPoll(state: Access): boolean {
  return state.refused;
}

/** The restart is offered only while still refused after a trip to Settings. */
export function canRelaunch(state: Access): boolean {
  return state.refused && state.trip === "returned";
}

/** The reopen note outlives the panel only while access is still refused:
 * macOS's own "Quit & Reopen" then brings the panel back. */
export function keepReopen(state: Access): boolean {
  return state.refused;
}

/** A restart while an export runs waits: the shell would keep the app open
 * for the export but remember the restart, so the next ordinary quit would
 * relaunch. A restart while a reading plays asks once first; no reading, or
 * an answered question, goes ahead. */
export function relaunchStep(reading: boolean, asked: boolean, exporting = false): "wait" | "ask" | "go" {
  if (exporting) return "wait";
  return reading && !asked ? "ask" : "go";
}

export interface KeyValueStore {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
  removeItem(key: string): void;
}

const REOPEN_KEY = "readease.applebooks.reopen";

/** How long after arming a start still counts as the relaunch it was for. */
const REOPEN_WINDOW_MS = 10 * 60_000;

/** Left when Settings opens, so the next start (macOS's own Quit & Reopen
 * or ours) opens the panel once. A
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
