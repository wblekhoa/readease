import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { runtime, setLanguage, TEXT, text, type TextKey } from "../src/i18n.ts";
import type { ModelStatus } from "../src/ui/readingSources.ts";
import {
  buildWhole,
  statusWithout,
  canSwitchBeforeRemove,
  featuredAfterArrival,
  jobAfterProgress,
  libraryHeading,
  libraryLocked,
  libraryName,
  libraryOfJob,
  librariesForLanguage,
  libraryRows,
  removeDialogCopy,
  rowDimmed,
  rowInstalled,
  rowSubtitle,
  translationInUse,
  translatorRemoveCopy,
  vieneuReady,
  voiceAfterRemoval,
  voicesInUse,
  type LibraryRow,
  type VoiceUsage,
} from "../src/ui/voiceLibrary.ts";
import type { Voice } from "../src/ui/voiceShortlist.ts";

const MB = 1_000_000;
const VOX_BYTES = 3_225_463_910;

const vieneu = (id: string, label = id): Voice => ({ id, label: `${label} — Nam · Nam`, languages: ["vi"] });
const DUC_TRI = vieneu("Đức Trí");
const NGOC_LINH = vieneu("Ngọc Linh");
const ADAM = vieneu("Adam");
const kokoro = (id: string, label: string): Voice => ({ id, label: `${label} — Nữ · Mỹ`, languages: ["en"], engine: "kokoro" });
const HEART = kokoro("af_heart", "Heart");
const MICHAEL = kokoro("am_michael", "Michael");
const vox = (id: string, label: string): Voice => ({ id, label: `${label} — Nữ · Ấm áp`, languages: ["vi"], engine: "voxcpm" });
const BAO = vox("voxcpm:bao-lam", "Bảo Lâm");
const THU_HA = vox("voxcpm:thu-ha", "Thu Hà");
const HONG = vox("voxcpm:hong", "Hồng");
const MINH = vox("voxcpm:minh", "Minh");

const VOX_OK = { ready: false, supported: true, runtime: true, weights_ready: false, voices: 14, installed: 0, download_bytes: 3_225_461_623 };
const status = (extra: Partial<ModelStatus> = {}): ModelStatus => ({
  ready: true,
  precision: "fp32",
  installed: { fp32: 626 * MB },
  memory_bytes: 64 * 1024 ** 3,
  english: { ready: true, installed: 335 * MB, download_bytes: 335 * MB },
  voxcpm: { ...VOX_OK },
  ...extra,
});
const rowsOf = (st: ModelStatus | null, voices: Voice[] = [], over: { job?: { target: string | null; build?: string | null } | null; removing?: string | null; busy?: boolean } = {}) =>
  libraryRows({ status: st, voices, job: over.job ?? null, removing: (over.removing ?? null) as never, busy: over.busy ?? false });
const row = (rows: LibraryRow[], id: string) => rows.find((r) => r.id === id)!;

setLanguage("vi");

// RE-VOICE-019: the four rows, in the spec's order.
test("four libraries in a fixed order, nothing while the status is unknown", () => {
  assert.deepEqual(rowsOf(null), []);
  assert.deepEqual(rowsOf(status()).map((r) => r.id), ["vieneu-fp32", "vieneu-int8", "kokoro", "voxcpm"]);
  // A build of the engine without Kokoro or VoxCPM2 lists the rest only.
  assert.deepEqual(rowsOf(status({ english: undefined, voxcpm: undefined })).map((r) => r.id), ["vieneu-fp32", "vieneu-int8"]);
});

test("row: not downloaded offers Download, with the download size", () => {
  const r = row(rowsOf(status()), "vieneu-int8");
  assert.equal(r.state, "missing");
  assert.equal(r.bytes, 330 * MB);
  assert.equal(r.download, "download");
  assert.equal(r.remove, false);
  assert.equal(rowSubtitle(r), "tải 330 MB");
  const fp = row(rowsOf(status({ installed: {}, ready: false })), "vieneu-fp32");
  assert.equal(fp.bytes, 625 * MB);
  const v = row(rowsOf(status()), "voxcpm");
  assert.equal(v.state, "missing");
  assert.equal(v.voices, 14);
  assert.equal(rowSubtitle(v), "14 giọng · tải 3,2 GB");
});

test("row: the voice count is the live catalogue, Kokoro's six otherwise, VieNeu's left out when unknown", () => {
  const live = rowsOf(status(), [DUC_TRI, NGOC_LINH, ADAM, HEART, MICHAEL]);
  assert.equal(row(live, "vieneu-fp32").voices, 3);
  assert.equal(row(live, "kokoro").voices, 2);
  const none = rowsOf(status({ ready: false, installed: {}, english: { ready: false, installed: 0, download_bytes: 335 * MB } }), []);
  assert.equal(row(none, "vieneu-int8").voices, null);
  assert.equal(row(none, "kokoro").voices, 6);
  assert.equal(rowSubtitle(row(none, "kokoro")), "6 giọng · tải 335 MB");
});

test("row: downloaded shows the installed size, Remove, and no Download", () => {
  const r = row(rowsOf(status(), [DUC_TRI]), "vieneu-fp32");
  assert.equal(r.state, "ready");
  assert.equal(r.bytes, 626 * MB);
  assert.deepEqual([r.download, r.remove, r.use, r.inUse], [null, true, false, false]);
  assert.equal(rowSubtitle(r), "1 giọng · 626 MB trên máy");
});

test("row: with both builds on disk the configured one says In use and the other can be used", () => {
  const both = status({ installed: { fp32: 626 * MB, int8: 331 * MB } });
  const rows = rowsOf(both, [DUC_TRI]);
  assert.equal(row(rows, "vieneu-fp32").inUse, true);
  assert.equal(rowSubtitle(row(rows, "vieneu-fp32")), "1 giọng · 626 MB trên máy · Đang dùng");
  const spare = row(rows, "vieneu-int8");
  assert.deepEqual([spare.inUse, spare.use, spare.remove, spare.download], [false, true, true, null]);
  // Only one build on disk: nothing to say about which is in use.
  assert.equal(row(rowsOf(status(), [DUC_TRI]), "vieneu-fp32").inUse, false);
});

test("row: a build on disk that is not the configured one can be used even when it stands alone", () => {
  const alone = status({ precision: "int8", ready: false, installed: { fp32: 626 * MB } });
  const r = row(rowsOf(alone), "vieneu-fp32");
  assert.deepEqual([r.state, r.use, r.remove], ["ready", true, true]);
});

test("row: a VieNeu build cut off partway is partial, never the green dot, also when it is the build in use", () => {
  const cut = status({ precision: "int8", installed: { fp32: 626 * MB, int8: 40 * MB } });
  const rows = rowsOf(cut, [DUC_TRI]);
  const r = row(rows, "vieneu-int8");
  assert.equal(r.state, "partial");
  assert.deepEqual([r.download, r.remove, r.use, r.inUse], ["resume", true, false, false]);
  assert.equal(rowInstalled(r), false);
  assert.equal(rowSubtitle(r), "Tải chưa xong · 40 MB đã về máy");
  // The whole build beside it is not "in use" next to a build that cannot read.
  const whole = row(rows, "vieneu-fp32");
  assert.deepEqual([whole.state, whole.inUse, whole.use], ["ready", false, true]);
  assert.equal(rowInstalled(whole), true);
});

test("row: the same holds for the Highest build, and a cut-off spare never says In use", () => {
  const cut = status({ precision: "fp32", installed: { fp32: 200 * MB, int8: 331 * MB } });
  const rows = rowsOf(cut, [DUC_TRI]);
  const r = row(rows, "vieneu-fp32");
  assert.deepEqual([r.state, r.download, r.remove, r.use, r.inUse, rowInstalled(r)], ["partial", "resume", true, false, false, false]);
  assert.equal(rowSubtitle(r), "Tải chưa xong · 200 MB đã về máy");
  assert.deepEqual([row(rows, "vieneu-int8").state, row(rows, "vieneu-int8").inUse], ["ready", false]);
  assert.equal(rowsOf(status({ installed: { fp32: 626 * MB, int8: 40 * MB } })).find((x) => x.id === "vieneu-fp32")!.inUse, false);
});

test("row: only a library not on this Mac has the dimmed name", () => {
  const states = rowsOf(status({ precision: "int8", installed: { fp32: 626 * MB, int8: 40 * MB } }));
  assert.equal(rowDimmed(row(states, "vieneu-int8")), false, "partial");
  assert.equal(rowDimmed(row(states, "vieneu-fp32")), false, "ready");
  const missing = rowsOf(status({ installed: {} }));
  assert.equal(rowDimmed(row(missing, "vieneu-int8")), true, "missing");
  const downloading = rowsOf(status({ installed: {} }), [], { job: { target: "vi", build: "int8" } });
  assert.equal(row(downloading, "vieneu-int8").state, "downloading");
  assert.equal(rowDimmed(row(downloading, "vieneu-int8")), false, "downloading");
  const removing = rowsOf(status(), [], { removing: "vieneu-fp32" });
  assert.equal(rowDimmed(row(removing, "vieneu-fp32")), false, "removing");
  const kokoroPartial = rowsOf(status({ english: { ready: false, installed: 328 * MB, download_bytes: 335 * MB } }));
  assert.equal(rowDimmed(row(kokoroPartial, "kokoro")), false, "partial Kokoro");
});

test("row: Kokoro partial resumes or is removed, and says how much is on this Mac", () => {
  const partial = status({ english: { ready: false, installed: 328 * MB, download_bytes: 335 * MB } });
  const r = row(rowsOf(partial), "kokoro");
  assert.equal(r.state, "partial");
  assert.deepEqual([r.download, r.remove], ["resume", true]);
  assert.equal(rowSubtitle(r), "Tải chưa xong · 328 MB đã về máy");
  // Under a megabyte is not on disk.
  const stray = status({ english: { ready: false, installed: 900, download_bytes: 335 * MB } });
  assert.deepEqual([row(rowsOf(stray), "kokoro").state, row(rowsOf(stray), "kokoro").remove], ["missing", false]);
});

test("row: VoxCPM2 follows the six checks of voxcpmRow", () => {
  const ready = row(rowsOf(status({ voxcpm: { ...VOX_OK, ready: true, weights_ready: true, installed: VOX_BYTES } }), [BAO, THU_HA]), "voxcpm");
  assert.deepEqual([ready.state, ready.remove, ready.download, ready.voices], ["ready", true, null, 2]);
  const partial = row(rowsOf(status({ voxcpm: { ...VOX_OK, installed: 1_400 * MB } })), "voxcpm");
  assert.deepEqual([partial.state, partial.download, partial.remove, partial.subtitle], ["partial", "resume", true, "partial"]);
  assert.equal(rowSubtitle(partial), "Tải chưa xong · 1,4 GB đã về máy");
});

test("row: an unsupported Mac gets the reason, and Remove only for what is on disk", () => {
  const none = row(rowsOf(status({ voxcpm: { ...VOX_OK, supported: false } })), "voxcpm");
  assert.deepEqual([none.state, none.download, none.remove, none.subtitle], ["unsupported", null, false, "unsupported"]);
  assert.equal(rowSubtitle(none), "Cần Mac chip Apple và 16 GB bộ nhớ");
  const onDisk = row(rowsOf(status({ voxcpm: { ...VOX_OK, supported: false, installed: 3_000 * MB } })), "voxcpm");
  assert.deepEqual([onDisk.state, onDisk.download, onDisk.remove], ["unsupported", null, true]);
});

test("row: a missing runtime says so after the meta, and Remove only for what is on disk", () => {
  const none = row(rowsOf(status({ voxcpm: { ...VOX_OK, runtime: false } })), "voxcpm");
  assert.deepEqual([none.state, none.download, none.remove], ["no_runtime", null, false]);
  assert.equal(rowSubtitle(none), "14 giọng · 3,2 GB · Chưa có cho máy này");
  assert.equal(row(rowsOf(status({ voxcpm: { ...VOX_OK, runtime: false, installed: 3_000 * MB } })), "voxcpm").remove, true);
});

test("row: the library being removed says so and offers nothing", () => {
  const r = row(rowsOf(status({ voxcpm: { ...VOX_OK, ready: true, installed: VOX_BYTES } }), [], { removing: "voxcpm" }), "voxcpm");
  assert.deepEqual([r.state, r.download, r.remove, r.cancel, r.use], ["removing", null, false, false, false]);
  assert.equal(rowSubtitle(r), "Đang xóa…");
  assert.equal(rowSubtitle(r, "Đang khởi động lại giọng đọc…"), "Đang khởi động lại giọng đọc…");
});

test("row: a download shows on its own row with Cancel, whatever the others say", () => {
  const rows = rowsOf(status(), [], { job: { target: "voxcpm" } });
  const r = row(rows, "voxcpm");
  assert.deepEqual([r.state, r.cancel, r.download, r.remove], ["downloading", true, null, false]);
  // The others are locked, not cancelled.
  assert.equal(row(rows, "kokoro").disabled, true);
  assert.equal(row(rows, "vieneu-int8").disabled, true);
  // Cancel is the way out and stays pressable: `disabled` is for the other buttons.
  assert.equal(r.disabled, true);
});

test("which row a download belongs to: the build it carries, else the configured one", () => {
  const st = status({ precision: "fp32" });
  assert.equal(libraryOfJob({ target: "voxcpm" }, st), "voxcpm");
  assert.equal(libraryOfJob({ target: "en" }, st), "kokoro");
  assert.equal(libraryOfJob({ target: "vi", build: "int8" }, st), "vieneu-int8");
  assert.equal(libraryOfJob({ target: "vi" }, st), "vieneu-fp32");
  assert.equal(libraryOfJob({ target: "translator" }, st), null);
  assert.equal(libraryOfJob({ target: null }, st), null);
  // `downloadVietnamese` switches the precision first, so the job's build wins over a stale status.
  const row2 = row(rowsOf(st, [], { job: { target: "vi", build: "int8" } }), "vieneu-int8");
  assert.equal(row2.state, "downloading");
});

test("every button is locked while a reading or an export runs", () => {
  const rows = rowsOf(status({ voxcpm: { ...VOX_OK, ready: true, installed: VOX_BYTES } }), [], { busy: true });
  assert.ok(rows.every((r) => r.disabled));
  assert.ok(rowsOf(status()).every((r) => !r.disabled));
});

test("VieNeu Standard on an 8 GB Mac that is not downloaded is suggested", () => {
  const small = status({ memory_bytes: 8 * 1024 ** 3 });
  const r = row(rowsOf(small), "vieneu-int8");
  assert.equal(r.subtitle, "low_memory");
  assert.equal(r.download, "download");
  // The size stays, then a short reason (no voice count).
  setLanguage("vi");
  assert.equal(rowSubtitle(r), "330 MB · Hợp máy 8 GB");
  assert.equal(rowSubtitle(row(rowsOf(small, [DUC_TRI, NGOC_LINH]), "vieneu-int8")), "330 MB · Hợp máy 8 GB");
  setLanguage("en");
  assert.equal(rowSubtitle(r), "330 MB · Suits 8 GB Macs");
  setLanguage("vi");
  // Not on a 64 GB Mac, and not once it is downloaded.
  assert.equal(row(rowsOf(status()), "vieneu-int8").subtitle, "meta");
  const have = status({ memory_bytes: 8 * 1024 ** 3, installed: { fp32: 626 * MB, int8: 331 * MB } });
  assert.equal(row(rowsOf(have), "vieneu-int8").subtitle, "meta");
});

test("the heading names the total on disk and hides it at zero", () => {
  setLanguage("vi");
  const full = status({ installed: { fp32: 626 * MB, int8: 331 * MB }, voxcpm: { ...VOX_OK, ready: true, installed: VOX_BYTES } });
  assert.deepEqual(libraryHeading(rowsOf(full)), { title: "Thư viện giọng", used: "4,5 GB trên máy" });
  const empty = status({ ready: false, installed: {}, english: { ready: false, installed: 0, download_bytes: 335 * MB } });
  assert.deepEqual(libraryHeading(rowsOf(empty)), { title: "Thư viện giọng", used: null });
  setLanguage("en");
  assert.deepEqual(libraryHeading(rowsOf(full)), { title: "Voice libraries", used: "4.5 GB on this Mac" });
  setLanguage("vi");
});

test("the rows' names", () => {
  setLanguage("vi");
  assert.deepEqual(["vieneu-fp32", "vieneu-int8", "kokoro", "voxcpm"].map((id) => libraryName(id as never)),
    ["VieNeu Cao nhất", "VieNeu Tiêu chuẩn", "Kokoro", "VoxCPM2"]);
  setLanguage("en");
  assert.equal(libraryName("vieneu-fp32"), "VieNeu Highest");
  setLanguage("vi");
});

test("a tab lists the libraries that have a voice for its language", () => {
  assert.deepEqual(librariesForLanguage("vi", []), ["vieneu-fp32", "vieneu-int8", "voxcpm"]);
  assert.deepEqual(librariesForLanguage("en", []), ["kokoro"]);
  // VoxCPM2 follows what its listed voices declare.
  assert.deepEqual(librariesForLanguage("en", [{ ...BAO, languages: ["vi", "en"] }]), ["kokoro", "voxcpm"]);
});

// RE-VOICE-020: what the dialog says and what it counts.
const NO_USE: VoiceUsage = { selected: "", translation: null, favorites: [], books: [] };

test("voicesInUse: selected, translation, books (most first), then favourites; unrelated voices left out", () => {
  const voices = [BAO, THU_HA, HONG, MINH];
  const usage: VoiceUsage = {
    selected: HONG.id,
    translation: THU_HA.id,
    favorites: [MINH.id, BAO.id],
    books: [{ voice_id: BAO.id }, { voice_id: BAO.id }, { voice_id: MINH.id }, { voice_id: "af_heart" }, { voice_id: null }, {}],
  };
  const found = voicesInUse(voices, usage);
  assert.deepEqual(found.map((entry) => [entry.id, entry.reasons]), [
    [HONG.id, ["selected"]],
    [THU_HA.id, ["translation"]],
    [BAO.id, ["books", "favorite"]],
    [MINH.id, ["books", "favorite"]],
  ]);
  assert.equal(found[2].books, 2);
  assert.equal(found[3].books, 1);
  assert.deepEqual(voicesInUse(voices, NO_USE), []);
  assert.deepEqual(voicesInUse([], usage), []);
});

test("voicesInUse: a voice that is selected and starred carries both reasons, in order", () => {
  const found = voicesInUse([BAO], { ...NO_USE, selected: BAO.id, favorites: [BAO.id], translation: BAO.id });
  assert.deepEqual(found[0].reasons, ["selected", "translation", "favorite"]);
});

const full = (extra: Partial<ModelStatus> = {}) => status({
  ready: false, precision: null, installed: {},
  english: { ready: false, installed: 0, download_bytes: 335 * MB },
  voxcpm: { ...VOX_OK, ready: true, weights_ready: true, installed: VOX_BYTES },
  ...extra,
});
const withKokoro = () => full({ english: { ready: true, installed: 335 * MB, download_bytes: 335 * MB } });
const copyOf = (id: string, st: ModelStatus, voices: Voice[], usage: VoiceUsage = NO_USE, keys: Record<string, boolean> = {}) =>
  removeDialogCopy({ id: id as never, status: st, voices, keysSet: keys, usage });

test("dialog: the title, the size freed, voices lost and the voices in use, with reasons", () => {
  setLanguage("vi");
  const usage: VoiceUsage = { selected: BAO.id, translation: null, favorites: [THU_HA.id], books: [{ voice_id: BAO.id }, { voice_id: BAO.id }] };
  const copy = copyOf("voxcpm", withKokoro(), [BAO, THU_HA, HEART], usage);
  assert.equal(copy.title, "Xóa VoxCPM2?");
  assert.equal(copy.frees, "Trả lại 3,2 GB.");
  assert.equal(copy.lost, "2 giọng sẽ không dùng được.");
  assert.equal(copy.inUse, "Đang dùng: Bảo Lâm (giọng đang chọn, 2 cuốn sách), Thu Hà (yêu thích).");
  assert.equal(copy.spare, null);
  assert.equal(copy.last, null);
  setLanguage("en");
  const en = copyOf("voxcpm", withKokoro(), [BAO, THU_HA, HEART], usage);
  assert.equal(en.title, "Remove VoxCPM2?");
  assert.equal(en.frees, "Frees 3.2 GB.");
  assert.equal(en.lost, "2 voices will no longer be available.");
  assert.equal(en.inUse, "In use: Bảo Lâm (selected voice, 2 books), Thu Hà (favourite).");
  setLanguage("vi");
});

test("dialog: the plural follows the count in English, a single voice and a single book", () => {
  setLanguage("en");
  const copy = copyOf("voxcpm", full(), [BAO], { ...NO_USE, books: [{ voice_id: BAO.id }] });
  assert.equal(copy.lost, "1 voice will no longer be available.");
  assert.equal(copy.inUse, "In use: Bảo Lâm (1 book).");
  setLanguage("vi");
  assert.equal(copyOf("voxcpm", full(), [BAO], { ...NO_USE, books: [{ voice_id: BAO.id }] }).inUse, "Đang dùng: Bảo Lâm (1 cuốn sách).");
});

test("dialog: the first three voices in use by name, the rest collapse into 'and N more'", () => {
  const five = [BAO, THU_HA, HONG, MINH, vox("voxcpm:lan", "Lan")];
  const usage: VoiceUsage = { ...NO_USE, favorites: five.map((v) => v.id) };
  setLanguage("vi");
  assert.equal(copyOf("voxcpm", full(), five, usage).inUse,
    "Đang dùng: Bảo Lâm (yêu thích), Thu Hà (yêu thích), Hồng (yêu thích) và 2 giọng khác.");
  setLanguage("en");
  assert.equal(copyOf("voxcpm", full(), five, usage).inUse,
    "In use: Bảo Lâm (favourite), Thu Hà (favourite), Hồng (favourite) and 2 more.");
  setLanguage("vi");
});

test("dialog: removing the VieNeu build in use with the other on disk loses nothing and names the spare", () => {
  const both = status({ installed: { fp32: 626 * MB, int8: 331 * MB } });
  const usage: VoiceUsage = { ...NO_USE, selected: DUC_TRI.id };
  setLanguage("vi");
  const copy = copyOf("vieneu-fp32", both, [DUC_TRI, NGOC_LINH], usage);
  assert.equal(copy.title, "Xóa VieNeu Cao nhất?");
  assert.equal(copy.frees, "Trả lại 626 MB.");
  assert.equal(copy.lost, null);
  assert.equal(copy.inUse, null);
  assert.equal(copy.spare, "Giọng VieNeu sẽ đọc bằng bản Tiêu chuẩn.");
  assert.equal(copy.last, null);
  setLanguage("en");
  assert.equal(copyOf("vieneu-fp32", both, [DUC_TRI], usage).spare, "VieNeu voices will read with the Standard build.");
  setLanguage("vi");
});

test("dialog: the last library says nothing can read until you download again", () => {
  setLanguage("vi");
  const copy = copyOf("voxcpm", full(), [BAO, THU_HA]);
  assert.equal(copy.lost, "2 giọng sẽ không dùng được.");
  assert.equal(copy.last, "Sau khi xóa, máy chưa đọc được gì cho tới khi tải lại.");
  setLanguage("en");
  assert.equal(copyOf("voxcpm", full(), [BAO]).last, "After this, nothing on this Mac can read until you download again.");
  setLanguage("vi");
});

test("dialog: the last library line holds for VieNeu too, and a paid key or another library cancels it", () => {
  const only = status({ english: { ready: false, installed: 0, download_bytes: 335 * MB }, voxcpm: { ...VOX_OK } });
  assert.equal(copyOf("vieneu-fp32", only, [DUC_TRI]).last !== null, true);
  // A paid voice that is listed reads on its own.
  const alloy: Voice = { id: "openai:gpt-4o-mini-tts:alloy", label: "Alloy", languages: [] };
  assert.equal(copyOf("vieneu-fp32", only, [DUC_TRI, alloy], NO_USE, { openai: true }).last, null);
  // Kokoro is ready too: VieNeu is not the last.
  assert.equal(copyOf("vieneu-fp32", status(), [DUC_TRI, HEART]).last, null);
  // VoxCPM2 is ready beside it: VieNeu is not the last either.
  const withVox = status({ english: { ready: false, installed: 0, download_bytes: 1 }, voxcpm: { ...VOX_OK, ready: true, installed: VOX_BYTES } });
  assert.equal(copyOf("vieneu-fp32", withVox, [DUC_TRI, BAO]).last, null);
});

test("dialog: a partial download frees what is on disk, loses nothing, and never claims the last library", () => {
  const partial = status({ ready: false, installed: {}, english: { ready: false, installed: 328 * MB, download_bytes: 335 * MB }, voxcpm: { ...VOX_OK } });
  const copy = copyOf("kokoro", partial, []);
  assert.equal(copy.title, "Xóa Kokoro?");
  assert.equal(copy.frees, "Trả lại 328 MB.");
  assert.equal(copy.lost, null);
  assert.equal(copy.inUse, null);
  assert.equal(copy.last, null);
});

test("when a remove may switch the build first: only with the other build on disk and the one in use named", () => {
  const both = status({ installed: { fp32: 626 * MB, int8: 331 * MB } });
  assert.equal(canSwitchBeforeRemove(both, "fp32"), "int8");
  assert.equal(canSwitchBeforeRemove(both, "int8"), null, "the build not in use is just removed");
  assert.equal(canSwitchBeforeRemove(status(), "fp32"), null, "no other build on disk: remove directly");
  assert.equal(canSwitchBeforeRemove(status({ installed: { fp32: 626 * MB, int8: 900 } }), "fp32"), null, "a stray file is not a build");
  assert.equal(canSwitchBeforeRemove(status({ installed: { fp32: 626 * MB, int8: 120 * MB } }), "fp32"), null, "a cut-off download is not a build");
  // A whole Highest build as installed_builds counts it on a real Mac (the ONNX folder only, measured 2026-11-14).
  const real = status({ precision: "int8", installed: { int8: 331 * MB, fp32: 475_400_990 } });
  assert.equal(canSwitchBeforeRemove(real, "int8"), "fp32", "a whole build under its download size is still whole");
});

test("dialog: a spare build that is not whole is not promised; its voices are counted as lost", () => {
  const cut = status({ installed: { fp32: 626 * MB, int8: 120 * MB } });
  const copy = copyOf("vieneu-fp32", cut, [DUC_TRI, NGOC_LINH], { ...NO_USE, selected: DUC_TRI.id });
  assert.equal(copy.spare, null);
  assert.equal(copy.lost, "2 giọng sẽ không dùng được.");
});

// RE-VOICE-022: the voice after a removal.
const SHORT = [DUC_TRI.id, NGOC_LINH.id, HEART.id, MICHAEL.id];
test("voiceAfterRemoval keeps the voice when it is still listed", () => {
  assert.equal(voiceAfterRemoval([DUC_TRI, HEART], SHORT, DUC_TRI.id, "vi", {}), DUC_TRI.id);
});

test("voiceAfterRemoval: the language's remembered voice, else a local one that fits it", () => {
  const voices = [DUC_TRI, NGOC_LINH, HEART];
  assert.equal(voiceAfterRemoval(voices, SHORT, BAO.id, "vi", { vi: NGOC_LINH.id }), NGOC_LINH.id);
  assert.equal(voiceAfterRemoval(voices, [], BAO.id, "vi", {}), DUC_TRI.id);
  // The shortlist narrows what is offered: a remembered voice outside it is not taken.
  assert.equal(voiceAfterRemoval(voices, [DUC_TRI.id], BAO.id, "vi", { vi: NGOC_LINH.id }), DUC_TRI.id);
  assert.equal(voiceAfterRemoval(voices, [NGOC_LINH.id], BAO.id, "vi", {}), NGOC_LINH.id);
});

test("voiceAfterRemoval: the other language when this one has nothing left", () => {
  assert.equal(voiceAfterRemoval([HEART, MICHAEL], SHORT, BAO.id, "vi", { en: MICHAEL.id }), MICHAEL.id);
  assert.equal(voiceAfterRemoval([HEART, MICHAEL], SHORT, BAO.id, "vi", {}), HEART.id);
});

test("voiceAfterRemoval never picks a paid voice, and is null when nothing can read", () => {
  const paid: Voice = { id: "openai:gpt-4o-mini-tts:alloy", label: "Alloy", languages: [] };
  assert.equal(voiceAfterRemoval([paid], [paid.id], BAO.id, "vi", {}), null);
  assert.equal(voiceAfterRemoval([], [], BAO.id, "vi", {}), null);
  assert.equal(voiceAfterRemoval([], [], "", "en", {}), null);
});

test("voiceAfterRemoval with no voice in use takes the first fitting one (a first download)", () => {
  assert.equal(voiceAfterRemoval([DUC_TRI, HEART], [], "", "en", {}), HEART.id);
});

// RE-VOICE-021: featured voices are added when a library arrives, never dropped when one goes.
const NOT_READY = status({ ready: false, installed: {}, english: { ready: false, installed: 0, download_bytes: 335 * MB } });
test("featured voices: removing Kokoro then downloading VoxCPM2 adds the VoxCPM2 pair and keeps the Kokoro ids", () => {
  const list = [DUC_TRI.id, HEART.id, MICHAEL.id];
  const kokoroGone = status({ english: { ready: false, installed: 0, download_bytes: 335 * MB } });
  const voxcpmIn = { ...kokoroGone, voxcpm: { ...VOX_OK, ready: true, weights_ready: true, installed: VOX_BYTES } };
  // The removal itself stores nothing new and drops nothing.
  assert.equal(featuredAfterArrival({ shortlist: list, before: status(), after: kokoroGone, chosen: true }), null);
  assert.deepEqual(
    featuredAfterArrival({ shortlist: list, before: kokoroGone, after: voxcpmIn, chosen: true }),
    [DUC_TRI.id, HEART.id, MICHAEL.id, BAO.id, THU_HA.id],
  );
});

test("featured voices: nothing new, a pair already there, or no earlier status saves nothing", () => {
  const withPair = [BAO.id, DUC_TRI.id, THU_HA.id];
  const voxcpmIn = status({ voxcpm: { ...VOX_OK, ready: true, weights_ready: true, installed: VOX_BYTES } });
  assert.equal(featuredAfterArrival({ shortlist: withPair, before: status(), after: voxcpmIn, chosen: true }), null);
  assert.equal(featuredAfterArrival({ shortlist: [DUC_TRI.id], before: status(), after: status(), chosen: true }), null);
  assert.equal(featuredAfterArrival({ shortlist: [DUC_TRI.id], before: null, after: voxcpmIn, chosen: true }), null);
  // Ids of a library that is not here stay stored, in their order.
  assert.deepEqual(
    featuredAfterArrival({ shortlist: [HEART.id, "voxcpm:hong"], before: status(), after: voxcpmIn, chosen: true }),
    [HEART.id, "voxcpm:hong", BAO.id, THU_HA.id],
  );
});

test("featured voices: a list never chosen is left to the starting seed", () => {
  const voxcpmIn = status({ voxcpm: { ...VOX_OK, ready: true, weights_ready: true, installed: VOX_BYTES } });
  assert.equal(featuredAfterArrival({ shortlist: [], before: status(), after: voxcpmIn, chosen: false }), null);
});

test("featured voices: VieNeu arriving adds its pair, a switch between its builds does not", () => {
  const fp32: ModelStatus = { ...NOT_READY, ready: true, installed: { fp32: 626 * MB, int8: 331 * MB } };
  const int8: ModelStatus = { ...fp32, precision: "int8" };
  assert.deepEqual(
    featuredAfterArrival({ shortlist: [HEART.id], before: NOT_READY, after: fp32, chosen: true }),
    [HEART.id, DUC_TRI.id, NGOC_LINH.id],
  );
  // The person took the pair off; a precision switch is not an arrival.
  assert.equal(featuredAfterArrival({ shortlist: [HEART.id], before: fp32, after: int8, chosen: true }), null);
});

// Nothing is fetched or removed under a running task: the rows, the translator row and the confirm share one rule.
test("libraryLocked: a reading, an export, a download or a removal locks, including one that started after the dialog opened", () => {
  assert.equal(libraryLocked({ busy: false, job: null, removing: null }), false);
  assert.equal(libraryLocked({ busy: true, job: null, removing: null }), true);
  assert.equal(libraryLocked({ busy: false, job: { target: "en" }, removing: null }), true);
  assert.equal(libraryLocked({ busy: false, job: null, removing: "kokoro" }), true);
  assert.equal(libraryLocked({ busy: false, job: null, removing: "translator" }), true);
});

test("rows: while the translator is being removed every library button is locked and no row says removing", () => {
  const rows = rowsOf(status({ voxcpm: { ...VOX_OK, ready: true, weights_ready: true, installed: VOX_BYTES } }), [], { removing: "translator" });
  assert.ok(rows.length > 0);
  assert.ok(rows.every((r) => r.disabled && r.state !== "removing" && r.subtitle !== "removing"));
});

// A pair the person took off the picker stays off when a download that did not finish unsettles VieNeu.
const QUICK = [HEART.id, BAO.id];
const HIGHEST_READY = status({ voxcpm: { ...VOX_OK } });
// "Tải" on Standard sets the precision to int8 and restarts: int8 is not here, so nothing is ready.
const STANDARD_STARTED: ModelStatus = { ...HIGHEST_READY, ready: false, precision: "int8" };

test("featured voices: a cancelled Standard download then a switch back is not VieNeu arriving", () => {
  assert.deepEqual(
    featuredAfterArrival({ shortlist: QUICK, before: STANDARD_STARTED, after: HIGHEST_READY, chosen: true, lastVieneu: HIGHEST_READY }),
    null,
  );
  // The same after a finished Standard download.
  const bothHere: ModelStatus = { ...HIGHEST_READY, precision: "int8", installed: { fp32: 626 * MB, int8: 331 * MB } };
  assert.equal(
    featuredAfterArrival({ shortlist: QUICK, before: STANDARD_STARTED, after: bothHere, chosen: true, lastVieneu: HIGHEST_READY }),
    null,
  );
  // Without the memory the pair would come back: what the memory is for.
  assert.deepEqual(
    featuredAfterArrival({ shortlist: QUICK, before: STANDARD_STARTED, after: HIGHEST_READY, chosen: true }),
    [...QUICK, DUC_TRI.id, NGOC_LINH.id],
  );
});

test("featured voices: a build cut off partway is not VieNeu being here, so the next download brings the pair", () => {
  // The only build was removed, then a download was cancelled partway (under half of it on disk).
  const cut: ModelStatus = { ...HIGHEST_READY, ready: false, installed: { fp32: 200 * MB } };
  assert.deepEqual(
    featuredAfterArrival({ shortlist: QUICK, before: cut, after: HIGHEST_READY, chosen: true, lastVieneu: HIGHEST_READY }),
    [...QUICK, DUC_TRI.id, NGOC_LINH.id],
  );
});

test("featured voices: VieNeu removed from the disk and downloaded again does bring its pair", () => {
  const gone: ModelStatus = { ...HIGHEST_READY, ready: false, installed: {} };
  assert.deepEqual(
    featuredAfterArrival({ shortlist: QUICK, before: gone, after: HIGHEST_READY, chosen: true, lastVieneu: HIGHEST_READY }),
    [...QUICK, DUC_TRI.id, NGOC_LINH.id],
  );
});

test("vieneuReady: a VieNeu build is ready only while the engine is configured for it", () => {
  assert.equal(vieneuReady(HIGHEST_READY), true);
  assert.equal(vieneuReady(STANDARD_STARTED), false);
  assert.equal(vieneuReady({ ...HIGHEST_READY, precision: null }), false);
});

// Re-running the effect on a new shortlist with the same status finds no arrival.
test("featured voices: the same status twice is no arrival, whatever the list", () => {
  const voxcpmIn = status({ voxcpm: { ...VOX_OK, ready: true, weights_ready: true, installed: VOX_BYTES } });
  assert.equal(featuredAfterArrival({ shortlist: [HEART.id], before: voxcpmIn, after: voxcpmIn, chosen: true, lastVieneu: HIGHEST_READY }), null);
});

// RE-VOICE-020: the translation voice counts as in use only while translation is on.
test("translationInUse: the translation voice only when translation is on", () => {
  const settings = { enabled: true, provider: "auto", source: "auto", target: "vi", model: "", voice: NGOC_LINH.id,
    sources: { scan: true, paste: false, library: false } } as const;
  assert.equal(translationInUse(settings, [DUC_TRI, NGOC_LINH]), NGOC_LINH.id);
  assert.equal(translationInUse({ ...settings, enabled: false }, [DUC_TRI, NGOC_LINH]), null);
});

// RE-PLAY-031: removing the translator asks first, in the same dialog.
test("dialog: the translator's confirm names it and the size it frees, and nothing else", () => {
  const st = status({ translator: { ready: true, installed: 1_133_080_448, download_bytes: 1_133_080_448, path: "/x" } });
  setLanguage("vi");
  assert.deepEqual(translatorRemoveCopy(st), {
    title: "Xóa Bộ dịch ReadEase?", frees: "Trả lại 1,1 GB.", lost: null, spare: null, inUse: null, last: null,
  });
  setLanguage("en");
  assert.equal(translatorRemoveCopy(st).title, "Remove ReadEase translator?");
  assert.equal(translatorRemoveCopy(st).frees, "Frees 1.1 GB.");
  setLanguage("vi");
});

// The mock lists every VoxCPM2 voice the engine has, so the pages show a real-size library.
test("the mock lists the 14 VoxCPM2 voices with their names, the featured pair included", () => {
  const source = readFileSync(new URL("../src/dev/mockTauri.ts", import.meta.url), "utf8");
  const block = source.slice(source.indexOf("const VOXCPM_VOICES"), source.indexOf("];", source.indexOf("const VOXCPM_VOICES")));
  const ids = [...block.matchAll(/id: "(voxcpm:[a-z-]+)"/g)].map((m) => m[1]);
  assert.equal(ids.length, 14);
  assert.equal(new Set(ids).size, 14);
  assert.ok(ids.includes(BAO.id) && ids.includes(THU_HA.id));
});

// The VoxCPM2 download: weights whole, runtime to fetch; sizes come from the status.
const PINNED = { runtime_download: true, runtime_current: false, runtime: false };

test("row: weights whole and the runtime still to fetch is a Resume row that is not ready", () => {
  const st = status({ voxcpm: { ...VOX_OK, ...PINNED, weights_ready: true, installed: VOX_BYTES, download_bytes: 85_700_000 } });
  const r = row(rowsOf(st), "voxcpm");
  assert.equal(r.state, "partial");
  assert.equal(r.download, "resume");
  assert.equal(r.remove, true);
  // The weights are whole: the line is what is still to fetch, never "unfinished, 3,2 GB here".
  setLanguage("vi");
  assert.equal(rowSubtitle(r), "Còn 85,7 MB");
  setLanguage("en");
  assert.equal(rowSubtitle(r), "85.7 MB left");
  setLanguage("vi");
});

test("row: partial weights keep the unfinished-download line, whatever the runtime", () => {
  const r = row(rowsOf(status({ voxcpm: { ...VOX_OK, ...PINNED, installed: 1_400_000_000, download_bytes: 1_900_000_000 } })), "voxcpm");
  assert.equal(r.state, "partial");
  setLanguage("vi");
  assert.equal(rowSubtitle(r), "Tải chưa xong · 1,4 GB đã về máy");
  setLanguage("en");
  assert.equal(rowSubtitle(r), "Download unfinished · 1.4 GB on this Mac");
  setLanguage("vi");
});

test("row: a pin and nothing on disk offers Download with the size the status gives", () => {
  const sized = (bytes: number) => row(rowsOf(status({ voxcpm: { ...VOX_OK, ...PINNED, download_bytes: bytes } })), "voxcpm");
  setLanguage("vi");
  assert.equal(sized(3_343_461_623).download, "download");
  assert.equal(rowSubtitle(sized(3_343_461_623)), "14 giọng · tải 3,3 GB");
  assert.equal(rowSubtitle(sized(3_225_461_623)), "14 giọng · tải 3,2 GB");
  setLanguage("en");
  assert.equal(rowSubtitle(sized(3_800_000_000)), "14 voices · 3.8 GB to download");
  setLanguage("vi");
});

test("row: no pin and no runtime keeps the not-available copy", () => {
  const r = row(rowsOf(status({ voxcpm: { ...VOX_OK, runtime: false, runtime_current: false, runtime_download: false } })), "voxcpm");
  assert.equal(r.state, "no_runtime");
  assert.equal(r.download, null);
  setLanguage("vi");
  assert.match(rowSubtitle(r), /Chưa có cho máy này/);
});

test("no string states the VoxCPM2 download size: the row and its progress read it from the status", () => {
  const sizeIn = /\d[.,]?\d*\s?(GB|MB)/;
  for (const key of Object.keys(TEXT) as TextKey[]) {
    for (const language of ["vi", "en"] as const) {
      setLanguage(language);
      const line = text(key);
      if (/VoxCPM2/.test(line)) assert.doesNotMatch(line, sizeIn, `${key} (${language}) hardcodes a size`);
    }
  }
  // The engine's weights phase says no size either; its English twin states none.
  const engineSaid = "Đang tải giọng VoxCPM2…";
  setLanguage("en");
  assert.equal(runtime(engineSaid), "Downloading the VoxCPM2 voices…");
  setLanguage("vi");
});

test("the mock says the engine's size-free sentence, counts the runtime in what a pinned download installs, and no source line states a VoxCPM2 size", () => {
  const read = (file: string) => readFileSync(new URL(file, import.meta.url), "utf8");
  const mock = read("../src/dev/mockTauri.ts");
  assert.match(mock, /"Đang tải giọng VoxCPM2…"/);
  setLanguage("en");
  assert.equal(runtime("Đang tải giọng VoxCPM2…"), "Downloading the VoxCPM2 voices…");
  setLanguage("vi");
  // After a pinned download the installed total holds the runtime too.
  assert.match(mock, /installed: VOXCPM_ON_DISK_BYTES \+ withRuntime/);
  assert.match(mock, /MODEL\.voxcpm\.runtime_download \? VOXCPM_RUNTIME_BYTES : 0/);
  for (const file of ["../src/dev/mockTauri.ts", "../src/i18n.ts", "../src/ui/voiceLibrary.ts"]) {
    for (const line of read(file).split("\n")) {
      if (/^\s*(\/\/|\*|\/\*)/.test(line)) continue;
      assert.doesNotMatch(line, /VoxCPM2[^\n]*\d\s?(GB|MB)/, `${file}: ${line.trim()}`);
    }
  }
});

test("progress events: thousands of unpack events change the job once per percent, not once per event", () => {
  type Job = { target: "voxcpm" | null; build?: string; progress: number | null; message: string | null };
  let job: Job | null = { target: "voxcpm", progress: null, message: "Đang chuẩn bị giọng đọc…" };
  const seen = new Set<Job>();
  const message = "Đang chuẩn bị giọng đọc…";
  for (let index = 0; index <= 5_000; index++) {
    job = jobAfterProgress(job, { progress: index / 5_000, message });
    seen.add(job!);
  }
  // 100 whole percents, "done", and the job the download started with.
  assert.ok(seen.size <= 102, `${seen.size} distinct jobs for 5001 events`);
  assert.equal(job!.progress, 1);
  // A new sentence is shown at once; a job none started is created from the event.
  const next = jobAfterProgress(job, { progress: 1, message: "Giọng VoxCPM2 đã sẵn sàng." });
  assert.equal(next!.message, "Giọng VoxCPM2 đã sẵn sàng.");
  assert.deepEqual(jobAfterProgress(null, { progress: 0.2, message }), { target: null, build: undefined, progress: 0.2, message });
  // An unchanged event hands back the very same object (no state change, no render).
  assert.equal(jobAfterProgress(next, { progress: 1, message: "Giọng VoxCPM2 đã sẵn sàng." }), next);
});

test("the mock reports the runtime fields and has a state for 'weights whole, runtime to download'", () => {
  const source = readFileSync(new URL("../src/dev/mockTauri.ts", import.meta.url), "utf8");
  const start = source.indexOf("voxcpm: {\n    ready: false, supported: true");
  const defaults = source.slice(start, source.indexOf("},", start));
  // The real app pins nothing today: the default is a runtime that is here, with no download.
  assert.match(defaults, /runtime_download: false, runtime_current: true/);
  assert.match(defaults, /download_bytes: VOXCPM_WEIGHTS_BYTES/);
  const state = source.slice(source.indexOf('if (voxcpm === "runtime")'), source.indexOf("}", source.indexOf('if (voxcpm === "runtime")') + 40));
  assert.match(state, /runtime: false, runtime_download: true, runtime_current: false/);
  assert.match(state, /weights_ready: true/);
  assert.match(state, /download_bytes: VOXCPM_RUNTIME_BYTES/);
  // A finished download leaves nothing to fetch.
  assert.match(source, /runtime: true, runtime_current: true, download_bytes: 0/);
});

// review N1: `rmtree` can fail partway, so "removed false" never says nothing was removed.
test("a removal the engine did not finish says so, not that nothing was removed", () => {
  setLanguage("en");
  assert.equal(text("voicelib.not_removed"), "Could not finish removing. Try again later.");
  setLanguage("vi");
  assert.equal(text("voicelib.not_removed"), "Chưa xóa xong. Thử lại sau.");
  // The failed switch still did remove nothing, and says so.
  setLanguage("en");
  assert.match(text("voicelib.switch_failed"), /nothing was removed/);
  setLanguage("vi");
});

// RE-VOICE-019: a person sees at a glance which libraries are on this Mac.
test("row: only a whole, ready library carries the installed mark and says it is on this Mac", () => {
  const rows = rowsOf(status({ installed: { fp32: 626 * MB } }), [DUC_TRI]);
  assert.equal(rowInstalled(row(rows, "vieneu-fp32")), true);
  assert.equal(rowInstalled(row(rows, "kokoro")), true);
  assert.equal(rowSubtitle(row(rows, "kokoro")), "6 giọng · 335 MB trên máy");
  // Not on the Mac: no mark, the line offers the download.
  assert.equal(rowInstalled(row(rows, "vieneu-int8")), false);
  assert.equal(rowSubtitle(row(rows, "vieneu-int8")), "1 giọng · tải 330 MB");
  assert.equal(rowInstalled(row(rows, "voxcpm")), false);
  assert.equal(rowSubtitle(row(rows, "voxcpm")), "14 giọng · tải 3,2 GB");
  // The count is left out while unknown: the size still says where it is.
  const none = rowsOf(status({ ready: false, installed: { fp32: 626 * MB }, whole: { fp32: true, int8: false } }), []);
  assert.equal(rowSubtitle(row(none, "vieneu-fp32")), "626 MB trên máy");
  assert.equal(rowSubtitle(row(none, "vieneu-int8")), "tải 330 MB");
});

test("row: the installed mark never sits on a special state, and 'trên máy' never on a partial row", () => {
  const partial = row(rowsOf(status({ english: { ready: false, installed: 328 * MB, download_bytes: 335 * MB } })), "kokoro");
  assert.equal(partial.state, "partial");
  assert.equal(rowInstalled(partial), false);
  assert.equal(rowSubtitle(partial), "Tải chưa xong · 328 MB đã về máy");
  const left = row(rowsOf(status({ voxcpm: { ...VOX_OK, weights_ready: true, installed: 3_000 * MB, download_bytes: 85_700_000, ...PINNED } })), "voxcpm");
  assert.equal(rowInstalled(left), false);
  assert.equal(rowSubtitle(left), "Còn 85,7 MB");
  const unsupported = row(rowsOf(status({ voxcpm: { ...VOX_OK, supported: false, installed: 3_000 * MB } })), "voxcpm");
  assert.equal(rowInstalled(unsupported), false);
  assert.equal(rowSubtitle(unsupported), "Cần Mac chip Apple và 16 GB bộ nhớ");
  const noRuntime = row(rowsOf(status({ voxcpm: { ...VOX_OK, runtime: false, installed: 3_000 * MB } })), "voxcpm");
  assert.equal(rowInstalled(noRuntime), false);
  assert.equal(rowSubtitle(noRuntime), "14 giọng · 3 GB · Chưa có cho máy này");
  const busy = rowsOf(status(), [DUC_TRI], { job: { target: "vi", build: "fp32" } });
  assert.equal(rowInstalled(row(busy, "vieneu-fp32")), false);
  assert.equal(rowSubtitle(row(busy, "vieneu-fp32")), "");
  const removing = rowsOf(status(), [DUC_TRI], { removing: "vieneu-fp32" });
  assert.equal(rowInstalled(row(removing, "vieneu-fp32")), false);
  assert.equal(rowSubtitle(row(removing, "vieneu-fp32")), "Đang xóa…");
  // The low-memory hint on a missing Standard row keeps its own words.
  const small = status({ memory_bytes: 8 * 1024 ** 3 });
  assert.equal(rowSubtitle(row(rowsOf(small, [DUC_TRI]), "vieneu-int8")), "330 MB · Hợp máy 8 GB");
});

test("row: the installed and to-download lines read in English", () => {
  setLanguage("en");
  const rows = rowsOf(status(), [DUC_TRI]);
  assert.equal(rowSubtitle(row(rows, "vieneu-fp32")), "1 voice · 626 MB on this Mac");
  assert.equal(rowSubtitle(row(rows, "vieneu-int8")), "1 voice · 330 MB to download");
  assert.equal(rowSubtitle(row(rows, "kokoro")), "6 voices · 335 MB on this Mac");
  const none = rowsOf(status({ installed: {} }), []);
  assert.equal(rowSubtitle(row(none, "vieneu-int8")), "330 MB to download");
  setLanguage("vi");
});

// Whether a build is whole is the engine's word (status.whole), never a byte share.
const MIB = 1024 * 1024;
test("whole: a build the engine calls not whole is partial at 166 MB and at 423 MB, with Tải tiếp", () => {
  const int8Cut = status({ ready: false, precision: "int8", installed: { int8: 166 * MB }, whole: { int8: false, fp32: false } });
  const a = row(rowsOf(int8Cut, [DUC_TRI]), "vieneu-int8");
  assert.deepEqual([a.state, a.download, a.remove, rowInstalled(a)], ["partial", "resume", true, false]);
  assert.equal(rowSubtitle(a), "Tải chưa xong · 166 MB đã về máy");
  const fp32Cut = status({ ready: false, precision: "fp32", installed: { fp32: 423 * MB }, whole: { int8: false, fp32: false } });
  const b = row(rowsOf(fp32Cut, [DUC_TRI]), "vieneu-fp32");
  assert.deepEqual([b.state, b.download, rowInstalled(b)], ["partial", "resume", false]);
});

test("whole: a whole Standard build of 157.3 MiB is ready, on this Mac, with no Tải tiếp", () => {
  const ready = status({ precision: "int8", installed: { int8: Math.round(157.3 * MIB) }, whole: { int8: true, fp32: false } });
  const r = row(rowsOf(ready, [DUC_TRI]), "vieneu-int8");
  assert.deepEqual([r.state, r.download, r.remove, rowInstalled(r)], ["ready", null, true, true]);
  assert.equal(rowSubtitle(r), "1 giọng · 164,9 MB trên máy");
});

test("whole: the spare is judged by the engine too, in the rows, the dialog, featured voices and removal", () => {
  // Spare Highest at 475 MB that the engine says is cut off; the Standard build in use is whole.
  const cutSpare = status({ precision: "int8", installed: { fp32: 475 * MB, int8: 331 * MB }, whole: { int8: true, fp32: false } });
  const spare = row(rowsOf(cutSpare, [DUC_TRI]), "vieneu-fp32");
  assert.deepEqual([spare.state, spare.use, spare.download], ["partial", false, "resume"]);
  assert.equal(canSwitchBeforeRemove(cutSpare, "int8"), null);
  assert.equal(removeDialogCopy({ id: "vieneu-int8", status: cutSpare, voices: [DUC_TRI], keysSet: {}, usage: NO_USE }).spare, null);
  // The same bytes with a whole spare: a switch is offered.
  const wholeSpare = { ...cutSpare, whole: { int8: true, fp32: true } };
  assert.equal(canSwitchBeforeRemove(wholeSpare, "int8"), "fp32");
  // Featured voices: a cut-off build (over half of its bytes) does not count as VieNeu still being here.
  const before = status({ ready: false, precision: "fp32", installed: { fp32: 400 * MB }, whole: { fp32: false, int8: false } });
  const after = status({ whole: { fp32: true, int8: false } });
  assert.deepEqual(
    featuredAfterArrival({ shortlist: [HEART.id], before, after, chosen: true, lastVieneu: after }),
    [HEART.id, DUC_TRI.id, NGOC_LINH.id],
  );
});

test("whole: an older engine without the field falls back to the byte share, and the build in use must be ready", () => {
  const old = status({ precision: "int8", installed: { fp32: 626 * MB, int8: 331 * MB } });
  assert.equal("whole" in old, false);
  assert.equal(buildWhole(old, "fp32"), true);
  assert.equal(buildWhole(old, "int8"), true);
  assert.equal(buildWhole({ ...old, ready: false }, "int8"), false, "configured and not ready");
  assert.equal(buildWhole({ ...old, installed: { fp32: 100 * MB, int8: 331 * MB } }, "fp32"), false);
  // With the field, a missing key is not whole.
  assert.equal(buildWhole({ ...old, whole: { fp32: true } }, "int8"), false);
});

test("statusWithout: a removed VieNeu build is not whole either, when the status lists which are", () => {
  const before = status({ installed: { fp32: 626 * MB, int8: 331 * MB }, whole: { fp32: true, int8: true } });
  const after = statusWithout(before, "vieneu-fp32", false);
  assert.equal(after.installed.fp32, undefined);
  assert.equal(after.whole?.fp32, false, "the removed build");
  assert.equal(after.whole?.int8, true, "the other build is left alone");
  assert.equal(buildWhole(after, "fp32"), false);
  assert.equal(statusWithout(status(), "vieneu-fp32", false).whole, undefined, "no list in, none out");
});
