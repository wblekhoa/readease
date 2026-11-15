/** The Apple Books panel's access state: refused, then readable, then a
 * relaunch that brings the panel back once. */
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  START, accessView, armReopen, clearReopen, peekReopen, shouldPoll, step, type KeyValueStore,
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

test("a read that works after a refusal offers the relaunch and stops polling", () => {
  const state = step(step(START, "refused"), "ok");
  assert.equal(accessView(state), "relaunch");
  assert.equal(shouldPoll(state), false);
});

test("the relaunch offer stays once earned", () => {
  const state = step(step(step(START, "refused"), "ok"), "other");
  assert.equal(accessView(state), "relaunch");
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
