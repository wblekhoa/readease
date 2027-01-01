/** The voice libraries on this Mac as one list, and what removing one costs.
 *
 * Four libraries - VieNeu Highest, VieNeu Standard, Kokoro, VoxCPM2 - each a
 * row with a name, a count, a size and one button (RE-VOICE-019). Removing
 * one always asks first, naming what is lost and what is in use
 * (RE-VOICE-020), and the voice in use falls back to one that can still read
 * (RE-VOICE-022). Pure: the rows, the sums and the sentences are decided
 * here so they have tests without a shell; `VoiceLibrary.tsx` only draws them.
 */
import { text } from "../i18n.ts";
import { formatSize } from "./format.ts";
import { isPaidVoice } from "./readingCost.ts";
import { translationVoice, type TranslationSettings } from "./translation.ts";
import {
  anythingReadable,
  LIBRARY_IDS,
  libraryReady,
  librariesJustReady,
  offeredFor,
  ON_DISK_BYTES,
  voiceForTab,
  voxcpmRow,
  type Language,
  type LibraryId,
  type ModelStatus,
} from "./readingSources.ts";
import { addFeatured, engineOf, tidyName, type Voice } from "./voiceShortlist.ts";

/** At or under this much RAM, the Standard build is suggested to somebody
 * on Highest: measured 08/10 at M1-like threads, Standard holds ~0.44 GB
 * less (963 vs 1,402 MB) and reads as fast (RTF 0.116 vs 0.127). */
export const LOW_MEMORY_BYTES = 8.5 * 1024 ** 3; // RE-VOICE-006

/** What the two VieNeu builds weigh before they are downloaded. */
const VIENEU_BYTES: Record<string, number> = { int8: 330_000_000, fp32: 625_000_000 };
/** Kokoro's voices, for a row whose model has not listed them yet. */
const KOKORO_VOICES = 6;

export type RowState = "missing" | "downloading" | "partial" | "ready" | "unsupported" | "no_runtime" | "removing";
/** Which sentence goes under the name. `progress` is drawn by the row itself. */
export type RowSubtitle =
  | "meta" | "meta_no_runtime" | "partial" | "to_fetch" | "unsupported" | "low_memory" | "removing" | "progress";

export type LibraryRow = {
  id: LibraryId;
  state: RowState;
  /** Bytes on disk, as the engine counts them. */
  installed: number;
  /** The size the row shows: what is on disk, else what the download weighs. */
  bytes: number | null;
  /** The voices it brings; null when nobody knows yet (VieNeu before its download). */
  voices: number | null;
  subtitle: RowSubtitle;
  /** What is still to download, when the row says that instead of what is here ("to_fetch"). */
  remaining: number | null;
  /** The configured VieNeu build while the other is on disk too. */
  inUse: boolean;
  download: "download" | "resume" | null;
  cancel: boolean;
  remove: boolean;
  /** "Use this build" on a VieNeu build that is here and not configured. */
  use: boolean;
  /** Every button but Cancel is locked: a job, a reading, an export or a removal runs. */
  disabled: boolean;
};

/** The download a row belongs to. `build` is carried by the job itself because
 * the status still names the old precision while a switch is under way. */
export type JobRef = { target: string | null; build?: string | null };

export function libraryOfJob(job: JobRef | null, status: ModelStatus | null): LibraryId | null {
  if (!job) return null;
  if (job.target === "voxcpm") return "voxcpm";
  if (job.target === "en") return "kokoro";
  if (job.target === "vi") {
    const build = job.build ?? status?.precision;
    return build === "fp32" || build === "int8" ? (`vieneu-${build}` as LibraryId) : null;
  }
  return null;
}

/** One progress event of a model job, as the engine sends it. */
export type JobProgress = { progress: number; message: string };

/** The job after a progress event. A download that unpacks thousands of
 * files sends thousands of events, and every new job object re-renders the
 * whole app, so an event that moves the bar within the same whole percent (done counts apart) and
 * says the same words hands back the job it was given. A job nobody started
 * (a download already running when the app looked) is created from the event. */
export function jobAfterProgress<J extends { target: string | null; build?: string; progress: number | null; message: string | null }>(
  current: J | null,
  event: JobProgress,
): J {
  const percent = (progress: number) => (progress >= 1 ? 101 : Math.floor(progress * 100));
  if (current && current.message === event.message && current.progress !== null
    && percent(current.progress) === percent(event.progress)) {
    return current;
  }
  return { target: current?.target ?? null, build: current?.build, progress: event.progress, message: event.message } as J;
}

const buildOf = (id: LibraryId): "fp32" | "int8" => (id === "vieneu-fp32" ? "fp32" : "int8");
const otherBuild = (build: string): "fp32" | "int8" => (build === "fp32" ? "int8" : "fp32");
const onDisk = (bytes: number | undefined) => (bytes ?? 0) >= ON_DISK_BYTES;
const countOf = (voices: readonly Voice[], engine: string) =>
  voices.filter((voice) => engineOf(voice) === engine).length;

export function libraryEngine(id: LibraryId): "vieneu" | "kokoro" | "voxcpm" {
  return id === "kokoro" ? "kokoro" : id === "voxcpm" ? "voxcpm" : "vieneu";
}

export function libraryName(id: LibraryId): string {
  if (id === "kokoro") return "Kokoro";
  if (id === "voxcpm") return "VoxCPM2";
  return text(id === "vieneu-fp32" ? "voicelib.name_fp32" : "voicelib.name_int8");
}

/** The name of a VieNeu build alone, for "will read with the Standard build". */
function buildName(build: string): string {
  return text(build === "fp32" ? "voicelib.build_fp32" : "voicelib.build_int8");
}

/** What is being removed: a library, or ReadEase's translator (which has no row here). */
export type RemovalId = LibraryId | "translator";

/** Whether anything runs that a download or a removal must not run under: a
 * reading or an export, a download, or a removal (the translator's included).
 * One rule for the row buttons, the translator row and the confirm's Xóa. */
export function libraryLocked(input: { busy: boolean; job: JobRef | null; removing: RemovalId | null }): boolean {
  return input.busy || input.job !== null || input.removing !== null;
}

export function libraryRows(input: {
  status: ModelStatus | null;
  voices: readonly Voice[];
  job: JobRef | null;
  /** What is being removed right now, if anything. */
  removing: RemovalId | null;
  /** A reading or an export runs: nothing is fetched or removed under it. */
  busy: boolean;
}): LibraryRow[] {
  const { status, voices, job, removing, busy } = input;
  if (!status) return [];
  const downloading = libraryOfJob(job, status);
  const disabled = libraryLocked({ busy, job, removing });
  const rows: LibraryRow[] = [];
  for (const id of LIBRARY_IDS) {
    const base = { id, remaining: null, cancel: false, use: false, inUse: false, disabled };
    let row: LibraryRow;
    if (id === "kokoro") {
      const english = status.english;
      if (!english) continue;
      const here = onDisk(english.installed);
      const state: RowState = english.ready ? "ready" : here ? "partial" : "missing";
      row = {
        ...base, state, installed: english.installed,
        bytes: here ? english.installed : english.download_bytes,
        voices: countOf(voices, "kokoro") || KOKORO_VOICES,
        subtitle: state === "partial" ? "partial" : "meta",
        download: state === "ready" ? null : state === "partial" ? "resume" : "download",
        remove: state !== "missing",
      };
    } else if (id === "voxcpm") {
      const voxcpm = status.voxcpm;
      if (!voxcpm) continue;
      const found = voxcpmRow(voxcpm);
      const here = onDisk(voxcpm.installed);
      row = {
        ...base, state: found.state, installed: voxcpm.installed,
        bytes: here ? voxcpm.installed : voxcpm.download_bytes,
        voices: countOf(voices, "voxcpm") || voxcpm.voices || null,
        // Whole weights with the runtime still to fetch: the line is what is left to download.
        subtitle: found.state === "partial" ? (voxcpm.weights_ready && voxcpm.download_bytes > 0 ? "to_fetch" : "partial")
          : found.state === "unsupported" ? "unsupported"
          : found.state === "no_runtime" ? "meta_no_runtime" : "meta",
        download: !found.download ? null : found.state === "partial" ? "resume" : "download",
        remove: found.remove,
        remaining: found.state === "partial" && voxcpm.weights_ready && voxcpm.download_bytes > 0 ? voxcpm.download_bytes : null,
      };
    } else {
      const build = buildOf(id);
      const installed = status.installed[build] ?? 0;
      const here = onDisk(installed);
      // Whole, not merely started: a build cut off partway cannot read, whichever the engine is set to.
      const whole = buildWhole(status, build);
      const configured = status.precision === build;
      const suggested = !here && build === "int8" && status.precision === "fp32"
        && typeof status.memory_bytes === "number" && status.memory_bytes <= LOW_MEMORY_BYTES;
      row = {
        ...base, state: whole ? "ready" : here ? "partial" : "missing", installed,
        bytes: here ? installed : VIENEU_BYTES[build],
        voices: countOf(voices, "vieneu") || null,
        subtitle: whole ? "meta" : here ? "partial" : suggested ? "low_memory" : "meta",
        inUse: whole && configured && buildWhole(status, otherBuild(build)),
        download: whole ? null : here ? "resume" : "download",
        remove: here,
        use: whole && !configured,
      };
    }
    if (removing === id) {
      row = { ...row, state: "removing", subtitle: "removing", download: null, remove: false, use: false, cancel: false };
    } else if (downloading === id) {
      row = { ...row, state: "downloading", subtitle: "progress", download: null, remove: false, use: false, cancel: true };
    }
    rows.push(row);
  }
  return rows;
}

/** The library is whole and ready on this Mac: the row carries the green dot
 * and says "on this Mac". Partial (a VieNeu build counts as whole only from
 * `buildWhole`, the engine's own word), downloading, unsupported, no runtime and removing rows keep
 * their own words and carry no mark (RE-VOICE-019). */
export function rowInstalled(row: LibraryRow): boolean {
  return row.state === "ready";
}

/** The name reads dimmer only for a library that is not on this Mac (nor can
 * be: unsupported). One that is downloading, cut off partway or being removed
 * has something here, so it keeps the normal name colour. */
export function rowDimmed(row: LibraryRow): boolean {
  return row.state === "missing" || row.state === "unsupported";
}

/** The sentence under a row's name. `message` is what a removal in flight says
 * ("restarting the voice") instead of the plain "removing". */
export function rowSubtitle(row: LibraryRow, message?: string | null): string {
  switch (row.subtitle) {
    case "progress": return "";
    case "removing": return message || text("voicelib.removing");
    case "unsupported": return text("model.voxcpm_unsupported");
    case "low_memory": return `${formatSize(row.bytes) ?? ""} · ${text("model.low_memory_hint")}`;
    case "to_fetch": return text("model.left", { size: formatSize(row.remaining) ?? "" });
    case "partial": return text("model.partial", { size: formatSize(row.installed) ?? "" });
    default: {
      const size = formatSize(row.bytes) ?? "";
      if (row.subtitle === "meta_no_runtime") {
        const meta = row.voices === null ? size : text("voicelib.meta", { count: row.voices, size });
        return `${meta} · ${text("model.voxcpm_no_runtime")}`;
      }
      // Whole and ready: it is on this Mac. Not here: what the download weighs.
      const here = rowInstalled(row);
      const meta = row.voices === null
        ? (here ? text("voicelib.used", { size }) : text("voicelib.fetch_size", { size }))
        : text(here ? "voicelib.meta_here" : "voicelib.meta_fetch", { count: row.voices, size });
      return row.inUse ? `${meta} · ${text("model.in_use")}` : meta;
    }
  }
}

/** The heading: the section's name and, when anything is on disk, the total.
 * The translator is not counted - it is not a voice. */
export function libraryHeading(rows: readonly LibraryRow[]): { title: string; used: string | null } {
  const total = rows.reduce((sum, row) => sum + (onDisk(row.installed) ? row.installed : 0), 0);
  return {
    title: text("voicelib.title"),
    used: total > 0 ? text("voicelib.used", { size: formatSize(total) ?? "" }) : null,
  };
}

/** The libraries with a voice for a language: VieNeu is Vietnamese, Kokoro
 * English, VoxCPM2 whatever its listed voices declare (Vietnamese until it is
 * listed). Used by the settings panel's empty tab. */
export function librariesForLanguage(language: Language, voices: readonly Voice[]): LibraryId[] {
  const declared = voices.filter((voice) => engineOf(voice) === "voxcpm")
    .flatMap((voice) => voice.languages ?? [])
    .map((tag) => tag.toLowerCase().split("-")[0]);
  const voxcpm = declared.length ? declared.includes(language) : language === "vi";
  return LIBRARY_IDS.filter((id) =>
    id === "kokoro" ? language === "en" : id === "voxcpm" ? voxcpm : language === "vi");
}

/** Whether a VieNeu build is whole: the engine says so in `status.whole`,
 * by the checks it runs for readiness (the build's model files, the shared
 * codec in its own folder, the ready marker written last). Bytes cannot
 * tell: the status counts the build's folder only.
 *
 * Fallback for an older engine that sends no `whole`: the byte share below,
 * and `status.ready` for the configured build. A whole Highest build
 * measured 475,400,990 bytes (2026-11-14), 76% of its 625 MB download, so
 * the share stays low; a build whole under it, or cut off over it, can still
 * be misjudged, which is why the engine's word wins whenever it is there. */
const WHOLE_SHARE = 0.5;
export function buildWhole(status: ModelStatus, build: "fp32" | "int8"): boolean {
  if (status.whole) return status.whole[build] === true;
  if (status.precision === build && !status.ready) return false;
  return (status.installed[build] ?? 0) >= VIENEU_BYTES[build] * WHOLE_SHARE;
}

/** The other VieNeu build when it could read in place of `build`, else null. */
function spareFor(status: ModelStatus, build: "fp32" | "int8"): "fp32" | "int8" | null {
  const other = otherBuild(build);
  return buildWhole(status, other) ? other : null;
}

/** Removing the VieNeu build the engine is configured for: the other build
 * has to take over first (set precision, restart), and only if it is whole on
 * disk. Returns that other build, or null when the removal is a plain one.
 * The removal re-reads the status after the restart and removes only if the
 * other build came up ready (`modelRemoval.ts`). */
export function canSwitchBeforeRemove(status: ModelStatus, build: string): "fp32" | "int8" | null {
  if (status.precision !== build || (build !== "fp32" && build !== "int8")) return null;
  return spareFor(status, build);
}

/** A VieNeu build is ready: the engine is configured for one and says so. */
export function vieneuReady(status: ModelStatus): boolean {
  return libraryReady(status, "vieneu-fp32") || libraryReady(status, "vieneu-int8");
}

/** The quick picker after the status moved: each engine that just arrived -
 * none of its libraries ready before, one ready now - brings its featured
 * pair (RE-VOICE-021). A switch between VieNeu's builds is not an arrival,
 * and neither is a build that comes back after a download that did not
 * finish: starting a Standard download sets the precision to it and restarts,
 * so VieNeu reads "not ready" until the person switches back or the download
 * ends. `lastVieneu` is the last status in which a VieNeu build was ready;
 * while some VieNeu build is still whole on disk, VieNeu counts as having been
 * there. Ids of a library that is not here stay stored and hidden; nothing is
 * ever dropped. Null when the list would not change, or when it was never
 * chosen: the starting seed already holds every listed engine's pair then. */
export function featuredAfterArrival(input: {
  shortlist: readonly string[];
  before: ModelStatus | null;
  after: ModelStatus | null;
  /** The person has a list of their own (stored or edited). */
  chosen: boolean;
  /** The last status in which a VieNeu build was ready, if any. */
  lastVieneu?: ModelStatus | null;
}): string[] | null {
  const { shortlist, before, after, chosen, lastVieneu = null } = input;
  if (!chosen || !before || !after) return null;
  const readyBefore = new Set(LIBRARY_IDS.filter((id) => libraryReady(before, id)).map(libraryEngine));
  // VieNeu was here and a whole build still is: it unsettled, it did not arrive.
  // A build cut off partway is not "here" (a cancelled download after the only build was removed).
  if (lastVieneu && vieneuReady(lastVieneu) && (["fp32", "int8"] as const).some((build) => buildWhole(before, build))) readyBefore.add("vieneu");
  const arrived = [...new Set(librariesJustReady(before, after).map(libraryEngine))]
    .filter((engine) => !readyBefore.has(engine));
  const next = arrived.reduce((ids, engine) => addFeatured(ids, engine), [...shortlist]);
  const same = next.length === shortlist.length && next.every((id, index) => id === shortlist[index]);
  return same ? null : next;
}

/** Why a voice is in use. */
export type UseReason = "selected" | "translation" | "favorite" | "books";

export type VoiceUsage = {
  /** The voice chosen for reading. */
  selected: string;
  /** The voice translation reads with, when translation is on. */
  translation: string | null;
  favorites: readonly string[];
  /** The shelf: each book carries the voice that last read it. */
  books: readonly { voice_id?: string | null }[];
};

export type VoiceInUse = { id: string; name: string; reasons: UseReason[]; books: number };

/** The voice translation reads with, only while translation is on: with it
 * off, no voice is in use for it and the dialog must not say so. */
export function translationInUse(settings: TranslationSettings, voices: readonly Voice[]): string | null {
  return settings.enabled ? translationVoice(settings, voices) : null;
}

const REASON_RANK: Record<UseReason, number> = { selected: 0, translation: 1, books: 2, favorite: 3 };

/** The voices of one library that something depends on, most important first:
 * the selected voice, the translation voice, books (most first), favourites. */
export function voicesInUse(libraryVoices: readonly Voice[], usage: VoiceUsage): VoiceInUse[] {
  const found: VoiceInUse[] = [];
  for (const voice of libraryVoices) {
    const books = usage.books.filter((book) => book.voice_id === voice.id).length;
    const reasons: UseReason[] = [];
    if (usage.selected === voice.id) reasons.push("selected");
    if (usage.translation === voice.id) reasons.push("translation");
    if (books > 0) reasons.push("books");
    if (usage.favorites.includes(voice.id)) reasons.push("favorite");
    if (reasons.length) found.push({ id: voice.id, name: tidyName(voice.label) || voice.id, reasons, books });
  }
  // Array.prototype.sort is stable, so equal entries keep the catalogue's order.
  return found.sort((a, b) =>
    REASON_RANK[a.reasons[0]] - REASON_RANK[b.reasons[0]] || b.books - a.books);
}

const REASON_KEY = {
  selected: "voicelib.use_selected",
  translation: "voicelib.use_translation",
  favorite: "voicelib.use_favorite",
  books: "voicelib.use_books",
} as const;

/** "Bảo Lâm (giọng đang chọn, 2 cuốn sách), Thu Hà (yêu thích) và 2 giọng khác":
 * the first three by name with their reasons, the rest counted. */
function inUseLine(entries: readonly VoiceInUse[]): string {
  const shown = entries.slice(0, 3).map((entry) =>
    `${entry.name} (${entry.reasons.map((reason) => text(REASON_KEY[reason], { count: entry.books })).join(", ")})`);
  const more = entries.length - 3;
  const list = shown.join(", ");
  return more > 0 ? `${list} ${text("voicelib.use_more", { count: more })}` : list;
}

export type RemoveCopy = {
  title: string;
  frees: string;
  /** Each of these is null when the line does not apply. */
  lost: string | null;
  spare: string | null;
  inUse: string | null;
  last: string | null;
};

/** What the confirm dialog says for one library. */
export function removeDialogCopy(input: {
  id: LibraryId;
  status: ModelStatus;
  voices: readonly Voice[];
  keysSet: Record<string, boolean>;
  usage: VoiceUsage;
}): RemoveCopy {
  const { id, status, voices, keysSet, usage } = input;
  const row = libraryRows({ status, voices, job: null, removing: null, busy: false }).find((r) => r.id === id);
  const engine = libraryEngine(id);
  const own = voices.filter((voice) => engineOf(voice) === engine);
  // Another whole VieNeu build keeps the voices reading, so nothing is lost.
  const spareBuild = engine === "vieneu" ? spareFor(status, buildOf(id)) : null;
  const lostVoices = spareBuild ? [] : own;
  const after = statusWithout(status, id, spareBuild !== null);
  const left = voices.filter((voice) => !lostVoices.includes(voice));
  const last = anythingReadable(status, voices, keysSet) && !anythingReadable(after, left, keysSet);
  const inUse = lostVoices.length ? voicesInUse(lostVoices, usage) : [];
  return {
    title: text("voicelib.remove_title", { name: libraryName(id) }),
    frees: text("voicelib.remove_frees", { size: formatSize(row?.installed ?? 0) ?? "" }),
    lost: lostVoices.length ? text("voicelib.remove_lost", { count: lostVoices.length }) : null,
    spare: spareBuild ? text("voicelib.remove_spare", { build: buildName(spareBuild) }) : null,
    inUse: inUse.length ? text("voicelib.remove_in_use", { voices: inUseLine(inUse) }) : null,
    last: last ? text("voicelib.remove_last") : null,
  };
}

/** What the confirm says before ReadEase's translator goes: its name and the
 * space it frees. It reads no voice, so nothing else applies. */
export function translatorRemoveCopy(status: ModelStatus): RemoveCopy {
  return {
    title: text("voicelib.remove_title", { name: text("hub.translator_name") }),
    frees: text("voicelib.remove_frees", { size: formatSize(status.translator?.installed ?? 0) ?? "" }),
    lost: null,
    spare: null,
    inUse: null,
    last: null,
  };
}

/** The status as it would stand with one library gone: its ready flag drops
 * along with its bytes, so "can anything still read" asks the right question. */
export function statusWithout(status: ModelStatus, id: LibraryId, spareStays: boolean): ModelStatus {
  if (id === "kokoro") {
    return status.english ? { ...status, english: { ...status.english, ready: false, installed: 0 } } : status;
  }
  if (id === "voxcpm") {
    return status.voxcpm ? { ...status, voxcpm: { ...status.voxcpm, ready: false, weights_ready: false, installed: 0 } } : status;
  }
  if (spareStays) return status;
  const installed = { ...status.installed };
  delete installed[buildOf(id)];
  return { ...status, ready: false, installed, ...(status.whole ? { whole: { ...status.whole, [buildOf(id)]: false } } : {}) };
}

/** The voice to read with after a removal changed the catalogue.
 *
 * The voice in use stays while it is still listed. Otherwise, in this order:
 * the language's remembered voice or first local voice offered for it, then
 * the same for the other language; never a paid voice, which would spend
 * money nobody chose to spend. Null when nothing local can read: Read is
 * then disabled and the page offers a download on every row. */
export function voiceAfterRemoval(
  voices: readonly Voice[],
  shortlist: readonly string[],
  current: string,
  language: Language,
  remembered: Readonly<Record<string, string | undefined>>,
): string | null {
  if (current && voices.some((voice) => voice.id === current)) return current;
  for (const tab of [language, language === "vi" ? "en" : "vi"] as const) {
    const local = offeredFor(voices, shortlist, current, tab).filter((voice) => !isPaidVoice(voice.id));
    const wanted = voiceForTab(remembered[tab], local);
    if (wanted) return wanted;
  }
  return null;
}
