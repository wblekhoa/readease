/** The Apple Books panel's access state: refused, then readable, then a
 * relaunch that brings the panel back once. */
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  START, accessView, armReopen, backInApp, canRelaunch, clearReopen, keepReopen, leftApp, openedSettings,
  peekReopen, relaunchStep, shouldPoll, step, type KeyValueStore,
} from "../src/ui/appleBooksAccess.ts";

function memory(): KeyValueStore & { data: Map<string, string> } {
  const data = new Map<string, string>();
  return {
    data,
    getItem: (key) => data.get(key) ?? null,
    setItem: (key, value) => void data.set(key, value),
    removeItem: (key) => void data.delete(key),
  };
}

test("a read that works with no refusal this session is the normal panel", () => {
  const state = step(START, "ok");
  assert.equal(accessView(state), "open");
  assert.equal(shouldPoll(state), false);
});

test("a refusal shows the access row and keeps polling", () => {
  const state = step(START, "refused");
  assert.equal(accessView(state), "denied");
  assert.equal(shouldPoll(state), true);
  assert.equal(accessView(step(state, "refused")), "denied");
});

test("a read that works after a refusal is the normal panel, marked as just granted", () => {
  const state = step(step(START, "refused"), "ok");
  assert.equal(accessView(state), "open");
  assert.equal(state.granted, true);
  assert.equal(shouldPoll(state), false);
  assert.equal(canRelaunch(state), false);
});

test("a read that works with no refusal this session was never a grant", () => {
  assert.equal(step(START, "ok").granted, false);
});

test("a refusal after a grant takes the grant back", () => {
  const state = step(step(step(START, "refused"), "ok"), "refused");
  assert.equal(accessView(state), "denied");
  assert.equal(state.granted, false);
});

test("another failure while refused leaves the access row as it was", () => {
  const state = step(step(START, "refused"), "other");
  assert.equal(accessView(state), "denied");
  assert.equal(shouldPoll(state), true);
});

test("another failure before any refusal is not an access matter", () => {
  const state = step(START, "other");
  assert.equal(accessView(state), "open");
  assert.equal(shouldPoll(state), false);
});

test("Relaunch shows only after Settings was opened and the window came back, still refused", () => {
  let state = step(START, "refused");
  assert.equal(canRelaunch(state), false, "before Open Settings");
  state = openedSettings(state);
  assert.equal(canRelaunch(state), false, "Settings opened, still here");
  state = backInApp(state);
  assert.equal(canRelaunch(state), false, "focus without having left is not a return");
  state = leftApp(state);
  assert.equal(canRelaunch(state), false, "gone to Settings");
  state = backInApp(state);
  assert.equal(canRelaunch(state), true, "back, still refused");
  assert.equal(accessView(state), "denied");
});

test("pressing Open Settings again keeps Relaunch once earned", () => {
  const state = openedSettings(backInApp(leftApp(openedSettings(step(START, "refused")))));
  assert.equal(canRelaunch(state), true);
});

test("leaving the window without having opened Settings earns nothing", () => {
  const state = backInApp(leftApp(step(START, "refused")));
  assert.equal(canRelaunch(state), false);
});

test("a grant clears Relaunch and the Settings trip", () => {
  const state = step(backInApp(leftApp(openedSettings(step(START, "refused")))), "ok");
  assert.equal(canRelaunch(state), false);
  assert.equal(state.trip, "unopened");
});

test("the reopen note is kept only while access is still refused", () => {
  assert.equal(keepReopen(step(START, "refused")), true);
  assert.equal(keepReopen(START), false);
  assert.equal(keepReopen(step(step(START, "refused"), "ok")), false);
});

test("Relaunch while a reading plays asks once, then goes", () => {
  assert.equal(relaunchStep(false, false), "go");
  assert.equal(relaunchStep(true, false), "ask");
  assert.equal(relaunchStep(true, true), "go");
});

test("Relaunch during an export waits, whatever else is true", () => {
  assert.equal(relaunchStep(false, false, true), "wait");
  assert.equal(relaunchStep(true, true, true), "wait");
});

test("the reopen flag is one-shot: peeked, then cleared", () => {
  const store = memory();
  assert.equal(peekReopen(store), false);
  armReopen(store);
  assert.equal(peekReopen(store), true);
  assert.equal(peekReopen(store), true, "peeking does not consume it");
  clearReopen(store);
  assert.equal(peekReopen(store), false);
});

test("the reopen note goes stale: a start long after the relaunch does not open the panel", () => {
  const store = memory();
  armReopen(store, 1_000);
  assert.equal(peekReopen(store, 1_000 + 9 * 60_000), true);
  assert.equal(peekReopen(store, 1_000 + 11 * 60_000), false);
  armReopen(store, 5_000);
  assert.equal(peekReopen(store, 4_000), false, "a note from the future is not trusted");
});

test("a store that throws never breaks the panel", () => {
  const broken: KeyValueStore = {
    getItem: () => { throw new Error("blocked"); },
    setItem: () => { throw new Error("blocked"); },
    removeItem: () => { throw new Error("blocked"); },
  };
  assert.doesNotThrow(() => armReopen(broken));
  assert.equal(peekReopen(broken), false);
  assert.doesNotThrow(() => clearReopen(broken));
});
