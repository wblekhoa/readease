import { strict as assert } from "node:assert";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { placeLayer } from "../src/ui/anchor.ts";

const viewport = { width: 800, height: 600 };
const gap = 12;
const margin = 8;

test("a menu with room below opens below, right-aligned to its button", () => {
  const at = placeLayer({ anchor: { top: 100, bottom: 132, left: 500, right: 532 }, width: 240, height: 90, viewport, gap, margin });
  assert.equal(at.side, "below");
  assert.equal(at.top, 144);
  assert.equal(at.left, 292);
  assert.ok(at.fits);
});

test("a menu near the bottom of the window flips above instead of being cut off", () => {
  // The Apple Books "Đồng bộ" menu: its button sits ~40px over the window's bottom edge.
  const at = placeLayer({ anchor: { top: 540, bottom: 572, left: 600, right: 632 }, width: 240, height: 90, viewport, gap, margin });
  assert.equal(at.side, "above");
  assert.equal(at.top, 540 - gap - 90);
  assert.ok(at.top + 90 <= viewport.height - margin);
  assert.ok(at.fits);
});

test("a menu that prefers above flips below when the top has no room", () => {
  const at = placeLayer({ anchor: { top: 30, bottom: 62, left: 10, right: 42 }, width: 240, height: 90, viewport, prefer: "above", align: "left", gap, margin });
  assert.equal(at.side, "below");
  assert.equal(at.left, 10);
});

test("when neither side holds it, the roomier side is taken and capped", () => {
  const at = placeLayer({ anchor: { top: 250, bottom: 282, left: 100, right: 132 }, width: 240, height: 500, viewport, gap, margin });
  assert.equal(at.side, "below");
  assert.equal(at.fits, false);
  assert.equal(at.maxHeight, 600 - 282 - gap - margin);
  assert.ok(at.top + at.maxHeight <= viewport.height - margin);
});

test("a layer is kept inside the window horizontally", () => {
  const right = placeLayer({ anchor: { top: 100, bottom: 132, left: 780, right: 800 }, width: 240, height: 50, viewport, align: "left", gap, margin });
  assert.equal(right.left, 800 - 240 - margin);
  const leftEdge = placeLayer({ anchor: { top: 100, bottom: 132, left: 0, right: 30 }, width: 240, height: 50, viewport, gap, margin });
  assert.equal(leftEdge.left, margin);
});

test("MenuButton and the voice picker both place themselves with placeLayer", () => {
  for (const [file, use] of [["../src/ui/useAnchoredLayer.ts", /placeLayer\(/], ["../src/ui/VoicePicker.tsx", /placeLayer\(/], ["../src/ui/patterns.tsx", /useAnchoredLayer\(/]] as const) {
    const source = readFileSync(new URL(file, import.meta.url), "utf8");
    assert.match(source, use, `${file} does not place itself with placeLayer`);
  }
  const patterns = readFileSync(new URL("../src/ui/patterns.tsx", import.meta.url), "utf8");
  assert.doesNotMatch(patterns, /"bottom-full mb-\[var\(--layer-gap\)\]"/, "MenuButton still positions itself by CSS alone");
});
