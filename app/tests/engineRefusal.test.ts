/** The engine's refusal reaches the panel in the shell's own wording
 * (engine.rs: `engine refused {method}: {said}`); the older
 * `{method} failed: {said}` form must still read the same. */
import { test } from "node:test";
import assert from "node:assert/strict";
import { refusalToken } from "../src/ui/engineRefusal.ts";

test("the shell's wrapped form yields the engine's token", () => {
  assert.equal(refusalToken("engine refused applebooks.shelf: not_permitted"), "not_permitted");
  assert.equal(refusalToken(new Error("engine refused applebooks.import: book_gone")), "book_gone");
});

test("the older failed form yields the same token", () => {
  assert.equal(refusalToken("applebooks.shelf failed: not_permitted"), "not_permitted");
});

test("anything else has no token", () => {
  assert.equal(refusalToken("engine timeout on applebooks.shelf"), null);
  assert.equal(refusalToken("engine refused library.import: PDF không có lớp văn bản."), null);
  assert.equal(refusalToken(undefined), null);
});
