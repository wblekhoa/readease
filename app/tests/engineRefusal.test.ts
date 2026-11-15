/** The engine's refusal reaches the panel in the shell's own wording
 * (engine.rs: `engine refused {method}: {said}`); the older
 * `{method} failed: {said}` form must still read the same. */
import { test } from "node:test";
import assert from "node:assert/strict";
import { appleErrorKey, refusalToken } from "../src/ui/engineRefusal.ts";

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

test("a sentence that merely ends like a refusal is not one", () => {
  assert.equal(refusalToken("the upload failed: timeout"), null);
  assert.equal(refusalToken("Copy failed: x"), null);
  assert.equal(refusalToken("engine refused applebooks.shelf: not_permitted and more words"), null);
  assert.equal(refusalToken("please note engine refused applebooks.shelf: not_permitted"), null);
});

test("an Error wrapper in front still reads", () => {
  assert.equal(refusalToken(new Error("engine refused applebooks.shelf: not_permitted")), "not_permitted");
});

test("only the panel's own tokens name a message; prototype names do not", () => {
  assert.equal(appleErrorKey("engine refused applebooks.import: book_gone"), "apple.error.book_gone");
  assert.equal(appleErrorKey("engine refused applebooks.shelf: not_permitted"), "apple.error.not_permitted");
  assert.equal(appleErrorKey("engine refused applebooks.shelf: constructor"), null);
  assert.equal(appleErrorKey("engine refused applebooks.shelf: toString"), null);
  assert.equal(appleErrorKey("engine refused applebooks.shelf: unheard_of"), null);
  assert.equal(appleErrorKey("engine timeout"), null);
});
