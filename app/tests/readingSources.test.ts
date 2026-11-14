import assert from "node:assert/strict";
import { test } from "node:test";

import {
  anythingReadable,
  firstRunNeeded,
  initialReadingLanguage,
  languageHint,
  languageOfVoice,
  librariesJustReady,
  offeredFor,
  readable,
  sourcesLine,
  voiceForTab,
  voicesFor,
  voxcpmRow,
  type ModelStatus,
} from "../src/ui/readingSources.ts";
import type { Voice } from "../src/ui/voiceShortlist.ts";
import { setLanguage } from "../src/i18n.ts";

const ADAM: Voice = { id: "Adam", label: "Adam — Nam · Nam · Giọng đọc tự nhiên", languages: ["vi"] };
const LY: Voice = { id: "Trúc Ly", label: "Trúc Ly — Nữ · Bắc · Phong cách tự nhiên", languages: ["vi"] };
const HEART: Voice = { id: "af_heart", label: "Heart — Nữ · Mỹ", languages: ["en"] };
const MICHAEL: Voice = { id: "am_michael", label: "Michael — Nam · Mỹ", languages: ["en"] };
const ALLOY: Voice = { id: "openai:gpt-4o-mini-tts:alloy", label: "Alloy", languages: [] };
const NHU: Voice = { id: "elevenlabs:eleven_v3:nhu", label: "Nhu · ElevenLabs", languages: ["vi"] };
const ALL = [ADAM, LY, HEART, MICHAEL, ALLOY, NHU];

const BOTH: ModelStatus = {
  ready: true, precision: "fp32", installed: { fp32: 1 },
  english: { ready: true, installed: 1, download_bytes: 1 },
};

test("a language's voices are its own model's and the paid ones that fit", () => {
  assert.deepEqual(voicesFor(ALL, "vi").map((v) => v.id), ["Adam", "Trúc Ly", ALLOY.id, NHU.id]);
  assert.deepEqual(voicesFor(ALL, "en").map((v) => v.id), ["af_heart", "am_michael", ALLOY.id]);
});

test("a tab offers the marked voices that fit, the one in use included", () => {
  assert.deepEqual(
    offeredFor(ALL, ["Trúc Ly", "af_heart"], "Adam", "vi").map((v) => v.id),
    ["Adam", "Trúc Ly"],
  );
});

test("a tab with no marked voice that fits offers every voice that fits", () => {
  // The starting five are Vietnamese: a fresh English download must not
  // open on an empty select.
  assert.deepEqual(
    offeredFor(ALL, ["Adam", "Trúc Ly"], "Adam", "en").map((v) => v.id),
    ["af_heart", "am_michael", ALLOY.id],
  );
});

test("switching to a language brings back its last voice, else a local one, else any", () => {
  const english = offeredFor(ALL, [], "Adam", "en");
  assert.equal(voiceForTab("am_michael", english), "am_michael");
  assert.equal(voiceForTab("Trúc Ly", english), "af_heart");
  assert.equal(voiceForTab(null, english), "af_heart");
  assert.equal(voiceForTab(null, [ALLOY]), ALLOY.id);
  assert.equal(voiceForTab("af_heart", []), null);
});

test("a voice's language is the one it names, and only when it names one", () => {
  assert.equal(languageOfVoice(ADAM), "vi");
  assert.equal(languageOfVoice(HEART), "en");
  assert.equal(languageOfVoice(ALLOY), null);
  assert.equal(languageOfVoice({ languages: ["vi", "en"] }), null);
  assert.equal(languageOfVoice(undefined), null);
});

test("the tab opens on what was stored, else the voice's language, else the interface's", () => {
  assert.equal(initialReadingLanguage("en", ADAM, "vi"), "en");
  assert.equal(initialReadingLanguage("nonsense", HEART, "vi"), "en");
  assert.equal(initialReadingLanguage(null, ALLOY, "en"), "en");
  assert.equal(initialReadingLanguage(undefined, undefined, "vi"), "vi");
});

test("what can read a language: its model, or a paid voice that fits", () => {
  assert.deepEqual(readable("vi", BOTH, [ADAM], {}), { local: true, api: 0, keyed: false });
  const englishOnly: ModelStatus = { ...BOTH, ready: false, installed: {} };
  assert.deepEqual(readable("vi", englishOnly, [HEART], { openai: true }), { local: false, api: 0, keyed: true });
  assert.deepEqual(readable("vi", englishOnly, [HEART, ALLOY], { openai: true }), { local: false, api: 1, keyed: true });
  assert.equal(anythingReadable(englishOnly, [HEART], {}), true);
  assert.equal(anythingReadable({ ready: false, precision: null, installed: {} }, [], {}), false);
  assert.equal(anythingReadable(null, [ALLOY], { openai: true }), true);
});

// RE-VOICE-001
test("the first-run screen is due only while nothing at all can read", () => {
  const nothing: ModelStatus = { ready: false, precision: null, installed: {} };
  assert.equal(firstRunNeeded(nothing, {}), true);
  assert.equal(firstRunNeeded(nothing, { openai: false }), true);
  // A key counts before its voices are listed.
  assert.equal(firstRunNeeded(nothing, { openai: true }), false);
  assert.equal(firstRunNeeded({ ...nothing, english: { ready: true, installed: 1, download_bytes: 1 } }, {}), false);
  assert.equal(firstRunNeeded(BOTH, {}), false);
  // No answer from the engine at all: not a reason to hold the door.
  assert.equal(firstRunNeeded(null, {}), true);
});

// RE-VOICE-007
test("the hint: a voice on text it was not made for, and what to do about it", () => {
  // The voice fits: nothing to say.
  assert.equal(languageHint("vi", ADAM, [HEART]), null);
  // A paid voice that names nothing reads both: nothing to say.
  assert.equal(languageHint("en", ALLOY, []), null);
  // The Vietnamese voice on an English chapter, with an English voice to hand.
  assert.deepEqual(languageHint("en", ADAM, [HEART]), { content: "en", kind: "switch" });
  // ... and with none: the download is the way.
  assert.deepEqual(languageHint("en", ADAM, []), { content: "en", kind: "get" });
  // The other way round.
  assert.deepEqual(languageHint("vi", HEART, [ADAM]), { content: "vi", kind: "switch" });
  // No voice at all, on a known language.
  assert.deepEqual(languageHint("vi", undefined, []), { content: "vi", kind: "get" });
  // No language known: nothing to hint from.
  assert.equal(languageHint(null, ADAM, [HEART]), null);
});

const BOX = (extra: object = {}) => ({
  ready: false, supported: true, runtime: true, installed: 0, download_bytes: 3_225_461_623, ...extra,
});

// RE-VOICE-017: the six checks, in order, one test per state.
test("VoxCPM2 row 1: ready is ready, whatever else is missing", () => {
  assert.deepEqual(voxcpmRow(BOX({ ready: true, installed: 3_225_463_910 })), { state: "ready", download: false, remove: true });
  assert.deepEqual(voxcpmRow(BOX({ ready: true, supported: false, runtime: false, installed: 3_225_463_910 })), { state: "ready", download: false, remove: true });
});

test("VoxCPM2 row 2: a Mac that cannot run it gets the reason, and Remove only for what is on disk", () => {
  assert.deepEqual(voxcpmRow(BOX({ supported: false })), { state: "unsupported", download: false, remove: false });
  assert.deepEqual(voxcpmRow(BOX({ supported: false, installed: 3_000_000_000 })), { state: "unsupported", download: false, remove: true });
});

test("VoxCPM2 row 3: no runtime and no way to fetch one", () => {
  assert.deepEqual(voxcpmRow(BOX({ runtime: false })), { state: "no_runtime", download: false, remove: false });
  assert.deepEqual(voxcpmRow(BOX({ runtime: false, installed: 3_000_000_000 })), { state: "no_runtime", download: false, remove: true });
  // A runtime the download can bring is not a missing one.
  assert.deepEqual(voxcpmRow(BOX({ runtime: false, runtime_download: true })), { state: "missing", download: true, remove: false });
});

test("VoxCPM2 row 4: whole weights without the runtime to fetch are an unfinished download", () => {
  // A pin is set (`runtime_download`), the weights are whole, the runtime is not here: Resume, not ready.
  assert.deepEqual(
    voxcpmRow(BOX({ runtime: false, runtime_download: true, runtime_current: false, weights_ready: true, installed: 3_225_463_910 })),
    { state: "partial", download: true, remove: true },
  );
  // An older engine says nothing about `runtime_current`: `runtime` stands in for it.
  assert.deepEqual(
    voxcpmRow(BOX({ runtime: false, runtime_download: true, weights_ready: true, installed: 3_225_463_910 })),
    { state: "partial", download: true, remove: true },
  );
});

const PIN = { runtime_download: true };
const GB3 = 3_225_463_910;

test("VoxCPM2 row 4b: the states a pin and a runtime make", () => {
  // No pin ships today: a Mac with its own runtime and nothing else offers the weights.
  assert.deepEqual(voxcpmRow(BOX({ runtime_current: true })), { state: "missing", download: true, remove: false });
  // No pin and no runtime: the not-available copy, no button.
  assert.deepEqual(voxcpmRow(BOX({ runtime: false, runtime_current: false })), { state: "no_runtime", download: false, remove: false });
  // A pin and nothing here: Download.
  assert.deepEqual(voxcpmRow(BOX({ ...PIN, runtime: false, runtime_current: false })), { state: "missing", download: true, remove: false });
  // A pin and a hand-installed runtime (no marker, so not current), weights whole: Resume.
  assert.deepEqual(
    voxcpmRow(BOX({ ...PIN, runtime: false, runtime_current: false, weights_ready: true, installed: GB3 })),
    { state: "partial", download: true, remove: true },
  );
  // A pin, everything current: ready, no button (the pin stays true when the runtime is current).
  assert.deepEqual(
    voxcpmRow(BOX({ ...PIN, ready: true, runtime: true, runtime_current: true, weights_ready: true, installed: GB3 })),
    { state: "ready", download: false, remove: true },
  );
  // A pin, the runtime current, the weights partial: Resume.
  assert.deepEqual(
    voxcpmRow(BOX({ ...PIN, runtime: true, runtime_current: true, installed: 1_400_000_000 })),
    { state: "partial", download: true, remove: true },
  );
  // A pin, the runtime current, the weights missing: Download (the pin alone must not hide it).
  assert.deepEqual(voxcpmRow(BOX({ ...PIN, runtime: true, runtime_current: true })), { state: "missing", download: true, remove: false });
});

test("VoxCPM2 row 4c: a Mac that cannot run it never offers the runtime", () => {
  // The engine reports `runtime_download` only for a Mac that can run the runtime, so it is false here.
  assert.deepEqual(
    voxcpmRow(BOX({ supported: false, runtime: false, runtime_download: false, runtime_current: false, weights_ready: true, installed: GB3 })),
    { state: "unsupported", download: false, remove: true },
  );
});

test("VoxCPM2 row 5: part of the weights is a partial download that can resume", () => {
  assert.deepEqual(voxcpmRow(BOX({ installed: 1_400_000_000 })), { state: "partial", download: true, remove: true });
});

test("VoxCPM2 row 6: under a megabyte is not on disk at all", () => {
  assert.deepEqual(voxcpmRow(BOX()), { state: "missing", download: true, remove: false });
  assert.deepEqual(voxcpmRow(BOX({ installed: 900 })), { state: "missing", download: true, remove: false });
  assert.deepEqual(voxcpmRow(BOX({ installed: 999_999 })), { state: "missing", download: true, remove: false });
  assert.deepEqual(voxcpmRow(BOX({ installed: 1_000_000 })), { state: "partial", download: true, remove: true });
});

const BAO: Voice = { id: "voxcpm:bao-lam", label: "Bảo Lâm", languages: ["vi"], engine: "voxcpm" };
const EN_BOX: Voice = { id: "voxcpm:test-en", label: "Test", languages: ["en"], engine: "voxcpm" };
const NOTHING: ModelStatus = { ready: false, precision: null, installed: {} };
const VOX_READY: ModelStatus = { ...NOTHING, voxcpm: { ready: true, supported: true, runtime: true, installed: 3_225_463_910, download_bytes: 1 } };

// RE-VOICE-001
test("VoxCPM2 counts as a local reader by each voice's own languages", () => {
  assert.deepEqual(readable("vi", VOX_READY, [BAO], {}), { local: true, api: 0, keyed: false });
  // Vietnamese-only voices do not make English readable.
  assert.deepEqual(readable("en", VOX_READY, [BAO], {}), { local: false, api: 0, keyed: false });
  // A voice declared English does.
  assert.equal(readable("en", VOX_READY, [BAO, EN_BOX], {}).local, true);
  // Not listed (not ready) means no voices, so nothing to count.
  assert.equal(readable("vi", NOTHING, [], {}).local, false);
  assert.equal(anythingReadable(VOX_READY, [BAO], {}), true);
});

// RE-VOICE-001
test("the first-run screen is not due once VoxCPM2 is ready", () => {
  assert.equal(firstRunNeeded(VOX_READY, {}), false);
  assert.equal(firstRunNeeded({ ...NOTHING, voxcpm: { ...VOX_READY.voxcpm!, ready: false } }, {}), true);
});

const THU_HA: Voice = { id: "voxcpm:thu-ha", label: "Thu Hà", languages: ["vi"], engine: "voxcpm" };
const VIENEU_READY: ModelStatus = { ...NOTHING, ready: true, precision: "fp32", installed: { fp32: 626_000_000 } };

// RE-VOICE-019: the line under a language names every local engine that has a voice for it.
test("sourcesLine on a Mac with only VoxCPM2 names VoxCPM2 and its voices", () => {
  setLanguage("vi");
  assert.equal(sourcesLine("vi", VOX_READY, [BAO, THU_HA], {}), "VoxCPM2 trên máy · 2 giọng");
  setLanguage("en");
  assert.equal(sourcesLine("en", VOX_READY, [BAO], {}), "Download a model, or add an API key below.");
  assert.equal(sourcesLine("vi", VOX_READY, [BAO], {}), "VoxCPM2 on this Mac · 1 voice");
  setLanguage("vi");
});

test("sourcesLine lists the engines in their own order and counts all their voices", () => {
  setLanguage("vi");
  const status: ModelStatus = { ...VIENEU_READY, voxcpm: VOX_READY.voxcpm };
  assert.equal(sourcesLine("vi", status, [ADAM, LY, BAO], {}), "VieNeu, VoxCPM2 trên máy · 3 giọng");
  // The English tab sees Kokoro only: VoxCPM2's voices are Vietnamese.
  const both: ModelStatus = { ...status, english: { ready: true, installed: 1, download_bytes: 1 } };
  setLanguage("en");
  const kokoro = [HEART, MICHAEL].map((voice) => ({ ...voice, engine: "kokoro" }));
  assert.equal(sourcesLine("en", both, [ADAM, LY, BAO, ...kokoro], {}), "Kokoro on this Mac · 2 voices");
  setLanguage("vi");
});

test("sourcesLine adds the paid voices, and says how to read when nothing does", () => {
  setLanguage("vi");
  assert.equal(
    sourcesLine("vi", VIENEU_READY, [ADAM, NHU], { elevenlabs: true }),
    "VieNeu trên máy · 1 giọng · API · 1 giọng",
  );
  assert.equal(sourcesLine("vi", NOTHING, [], {}), "Tải mô hình về máy, hoặc nhập khoá API bên dưới.");
});

// RE-VOICE-021
test("librariesJustReady: no earlier status means nothing just arrived", () => {
  assert.deepEqual(librariesJustReady(null, VOX_READY), []);
});

test("librariesJustReady reports a library that went from not ready to ready", () => {
  const before: ModelStatus = { ...NOTHING, voxcpm: { ...VOX_READY.voxcpm!, ready: false } };
  assert.deepEqual(librariesJustReady(before, VOX_READY), ["voxcpm"]);
  assert.deepEqual(librariesJustReady(VOX_READY, VOX_READY), []);
  const english: ModelStatus = { ...NOTHING, english: { ready: true, installed: 1, download_bytes: 1 } };
  assert.deepEqual(librariesJustReady(NOTHING, english), ["kokoro"]);
  // Removing a library is not arriving.
  assert.deepEqual(librariesJustReady(VOX_READY, NOTHING), []);
});

test("librariesJustReady reports the build a precision switch brought in", () => {
  const fp32: ModelStatus = { ...NOTHING, ready: true, precision: "fp32", installed: { fp32: 626_000_000, int8: 331_000_000 } };
  const int8: ModelStatus = { ...fp32, precision: "int8" };
  assert.deepEqual(librariesJustReady(fp32, int8), ["vieneu-int8"]);
  // The first download of a build on a Mac with none.
  assert.deepEqual(librariesJustReady(NOTHING, fp32), ["vieneu-fp32"]);
});
