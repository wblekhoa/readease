/** The voices a person switches between, and how a voice's label reads.
 *
 * The engine ships twenty voices. Twenty is too many to pick from mid-
 * sentence, and one is too few to be worth a menu, so the person marks the
 * handful they actually use and the reading UI offers only those (owner,
 * 03/09: "nơi để người dùng chọn để đưa voice vào danh sách muốn đổi khi
 * đọc"). Pure functions, so the rules are testable without a shell.
 */
import { text, type TextKey } from "../i18n.ts";
import { providerOf } from "./readingCost.ts";

export type VoiceGender = "male" | "female";

export type Voice = {
  id: string;
  label: string;
  /** Languages the provider verified this voice in (BCP-47: "vi", "en-us").
   * Absent or empty is "nobody said" - the local model and OpenAI both come
   * that way - and is never drawn as "cannot". */
  languages?: string[];
  /** Explicit provider metadata when available. Missing means unknown. */
  gender?: VoiceGender;
  /** The engine that speaks it ("vieneu", "kokoro", "voxcpm", "openai",
   * "elevenlabs"), as the engine lists it. Absent from older lists. */
  engine?: string;
};

/** The engines that run on this Mac, in the order they are listed. */
export const LOCAL_ENGINES: readonly string[] = ["vieneu", "kokoro", "voxcpm"];
/** What each engine is called on screen: its own name, never translated. */
export const ENGINE_NAMES: Record<string, string> = {
  vieneu: "VieNeu",
  kokoro: "Kokoro",
  voxcpm: "VoxCPM2",
  openai: "OpenAI",
  elevenlabs: "ElevenLabs",
};

/** Which engine speaks a voice: what the engine said, else the provider in a
 * paid id, else VieNeu - the one local engine whose ids carry no mark. */
export function engineOf(voice: Pick<Voice, "id" | "engine">): string {
  return voice.engine ?? providerOf(voice.id) ?? "vieneu";
}

export function isLocalEngine(engine: string): boolean {
  return LOCAL_ENGINES.includes(engine);
}

/** A group's heading: the engine, and whether it runs here or bills a key. */
export function engineTitle(engine: string): string {
  return text(isLocalEngine(engine) ? "voices.engine_local" : "voices.engine_api",
    { engine: ENGINE_NAMES[engine] ?? engine });
}

/** Has the provider itself vouched for this voice in `language`?
 *
 * The primary subtag is what matters: "vi" and "vi-VN" are both yes. Only
 * ElevenLabs answers this at all today; for everything else the answer is
 * unknown, which reads as false here so that a badge is only ever a claim
 * somebody made. That is the opposite default from `canSpeak` below, and
 * deliberately so: a badge states what IS known, a filter must not act on
 * what is not.
 */
export function vouchedFor(
  voice: Pick<Voice, "languages">,
  language: string,
): boolean {
  const wanted = language.toLowerCase().split("-")[0];
  return (voice.languages ?? []).some(
    (tag) => tag.toLowerCase().split("-")[0] === wanted,
  );
}

export function speaksVietnamese(voice: Pick<Voice, "languages">): boolean {
  return vouchedFor(voice, "vi");
}

/** Was this voice made for `language`, as far as anybody said?
 *
 * Yes unless the voice NAMES its languages and this one is not among them.
 * The difference matters: each local model publishes the one language it
 * was trained for, so it belongs under that language's tab and is what the
 * hint points at for text in it; OpenAI publishes nothing about any of its
 * voices and they all read Vietnamese after a fashion, so they belong under
 * both. Hiding those would be a lie by filter - a list quietly missing rows
 * with nothing on screen to say why. Not a permission: since 15/09 any voice
 * reads any text, and this only decides where a voice is listed and when a
 * hint is worth showing.
 */
export function canSpeak(
  voice: Pick<Voice, "languages">,
  language: string,
): boolean {
  const named = voice.languages ?? [];
  if (named.length === 0) return true;
  const wanted = language.toLowerCase().split("-")[0];
  return named.some((tag) => tag.toLowerCase().split("-")[0] === wanted);
}

/** Which language to say the preview sentence in for THIS voice.
 *
 * The sample was one Vietnamese sentence for every voice, whatever the
 * interface said and whatever the voice could speak. So an ElevenLabs voice
 * the provider vouched for in English only - Antoni, say - auditioned by
 * stumbling through Vietnamese, which tells a listener nothing about the
 * voice and everything about the mismatch. A preview exists to be judged by.
 *
 * The reader's own language wins where the voice can speak it: somebody
 * choosing a voice for their books wants to hear it in the language they
 * read. Otherwise the voice's own vouched language decides. A voice that
 * names nothing - every OpenAI voice, and `canSpeak` says absence is never
 * "cannot" - falls back to the interface, which is the only preference this
 * app has been told.
 *
 * The Vietnamese model publishes `["vi"]`, so it takes the first branch on a
 * Vietnamese interface and the second on an English one: either way its
 * sample is Vietnamese, the language it was made for and the one a listener
 * can judge it by. A reader may still hand it English (15/09: the choice is
 * theirs) - a preview is not the place to show the worst of a voice.
 */
export function sampleLanguage(
  voice: Pick<Voice, "languages">,
  interfaceLanguage: string,
): "vi" | "en" {
  const wanted = interfaceLanguage.toLowerCase().split("-")[0];
  if ((wanted === "vi" || wanted === "en") && vouchedFor(voice, wanted)) {
    return wanted;
  }
  if (vouchedFor(voice, "vi")) return "vi";
  if (vouchedFor(voice, "en")) return "en";
  return wanted === "en" ? "en" : "vi";
}


/** The engine labels a voice "Tên — Nữ · Bắc · Phong cách kể chuyện": the
 * part before the dash is the name, the rest describes it. Lived in
 * SettingsPanel; two panels now read labels, so it lives here instead.
 *
 * The dash is the SDK's em dash (" — "); the mock and older fixtures wrote
 * " - ". Splitting on the hyphen alone let the whole label through to the
 * footer chip - "Phạm Tuyên — Nam · Bắc · Phong cách tự nhiên · 1×" across
 * the transport buttons (owner, 06/09). An en dash is NOT a separator: a
 * cloned voice is called "JM – Husky & Engaging", and that is its name. */
const NAME_DASH = /\s+[-—]\s+/;

export function voiceName(label: string | undefined): string {
  return (label ?? "").split(NAME_DASH)[0].trim();
}

export function voiceDescription(label: string | undefined): string | undefined {
  const value = label ?? "";
  const dash = value.match(NAME_DASH);
  if (!dash || dash.index === undefined) return undefined;
  const rest = value.slice(dash.index + dash[0].length).trim();
  return rest || undefined;
}

/** What the footer chip calls the voice in use: the shortest thing that
 * still tells it apart from the other voices on offer.
 *
 * The chip is a reminder, not a description - the description lives one
 * tap away in the settings panel. So: the name alone ("Phạm Tuyên",
 * "Alloy"); and only when another offered voice answers to the same name
 * does the first descriptor come along ("Nam · Bắc", or the provider). */
export function chipName(voice: Pick<Voice, "id" | "label">, offered: readonly Pick<Voice, "id" | "label">[]): string {
  const bare = (item: Pick<Voice, "id" | "label">) =>
    (tidyName(item.label) || item.id).split(" · ")[0].trim();
  const mine = bare(voice);
  const twin = offered.some((item) => item.id !== voice.id && bare(item) === mine);
  if (!twin) return mine;
  const detail =
    voiceDescriptionShown(voice.label)?.split(" · ")[0]?.trim()
    || tidyName(voice.label).split(" · ").slice(1).join(" · ").trim();
  return detail ? `${mine} · ${detail}` : mine;
}

/** A name without its diacritics, for matching what someone types.
 *
 * This is a Vietnamese app: a search that will not find "Hùng" when you
 * type "hung" is a search nobody uses. NFD splits the tone marks off as
 * combining characters and they are dropped; "đ" carries no combining mark
 * and has to be named.
 */
export function fold(value: string): string {
  return value
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/đ/g, "d")
    .replace(/Đ/g, "D")
    .toLowerCase();
}

/** The name to SHOW: the studio's own, minus the timestamp it was saved with.
 *
 * A cloned voice comes back as "JM – Husky & Engaging (2025-01-25_1100)".
 * The date is filing, not description. Only a date-shaped tail goes -
 * "(Real Time AI Voice)" is what the voice IS and stays.
 */
export function tidyName(label: string | undefined): string {
  return voiceName(label).replace(/\s*\(\d{4}-\d{2}-\d{2}[^)]*\)\s*$/, "").trim();
}

/** Does this voice answer to what was typed? Empty query matches everything. */
export function matchesVoice(voice: Voice, query: string): boolean {
  const wanted = fold(query).trim();
  if (!wanted) return true;
  const haystack = fold(`${voice.label ?? ""} ${voice.id}`);
  return wanted.split(/\s+/).every((word) => haystack.includes(word));
}

/** Known gender without guessing from a provider voice's name.
 *
 * VieNeu's local catalogue owns a structured description whose first token
 * is exactly `Nam` or `Nữ`, so that field is safe to translate. External
 * voices only qualify when their provider supplied an explicit value.
 */
/** The description line under a voice's name, in the interface language.
 *
 * `voiceDescription` hands back the SDK's own words - "Nam · Nam · Phong
 * cách kể chuyện" - and the filters read those. This is what a PERSON reads:
 * each field the SDK vocabulary has a word for is said in their language,
 * and the region gets its noun, because "Nam" alone is also the word for
 * "male". A field the table does not know (a cloned voice's free text) is
 * passed through as it is. */
const DESCRIPTION_WORDS: Record<string, TextKey> = {
  "nam": "voices.gender_male",
  "nữ": "voices.gender_female",
  "bắc": "voices.region_north",
  "trung": "voices.region_central",
  "mỹ": "voices.region_us",
  "phong cách tự nhiên": "voices.style_natural",
  "giọng đọc tự nhiên": "voices.style_natural_voice",
  "phong cách kể chuyện": "voices.style_storytelling",
  "phong cách tin tức": "voices.style_news",
  "phong cách đọc truyện": "voices.style_reading",
  // The VoxCPM2 voices' characters (speech/voxcpm/voices.py).
  "trầm ấm, chậm rãi": "voices.trait_deep_unhurried",
  "ông cụ kể chuyện": "voices.trait_old_storyteller_m",
  "phát thanh viên": "voices.trait_newsreader",
  "trầm, bí ẩn": "voices.trait_deep_mysterious",
  "trẻ, trầm tĩnh": "voices.trait_young_calm",
  "giọng miền nam": "voices.trait_southern_accent",
  "trẻ, hài hước": "voices.trait_young_witty",
  "ấm áp, dịu dàng": "voices.trait_warm_gentle",
  "bà kể chuyện": "voices.trait_old_storyteller_f",
  "trẻ, dịu dàng": "voices.trait_young_gentle",
  "trẻ, vui tươi": "voices.trait_young_cheerful",
};

export function voiceDescriptionShown(label: string | undefined): string | undefined {
  const raw = voiceDescription(label);
  if (raw === undefined) return undefined;
  return raw
    .split("·")
    .map((field, index) => {
      const word = field.trim();
      const key = word.toLowerCase();
      // Second field, "Nam": the South, not a man - the SDK puts region second.
      if (index === 1 && key === "nam") return text("voices.region_south");
      return key in DESCRIPTION_WORDS ? text(DESCRIPTION_WORDS[key]) : word;
    })
    .join(" · ");
}

export function voiceGender(voice: Voice, local = true): VoiceGender | null {
  if (voice.gender === "male" || voice.gender === "female") return voice.gender;
  if (!local) return null;
  const localField = fold((voiceDescription(voice.label) ?? "").split("·")[0]).trim();
  if (localField === "nam") return "male";
  if (localField === "nu") return "female";
  return null;
}

/** One voice must satisfy every active shortcut filter. */
export function matchesVoiceFilters(
  voice: Voice,
  query: string,
  source: string,
  provider: string,
  gender: "all" | VoiceGender,
): boolean {
  return matchesVoice(voice, query)
    && (provider === "all" || provider === source)
    && (gender === "all" || voiceGender(voice, isLocalEngine(source)) === gender);
}


/** The five the app starts with.
 *
 * Nobody arrives wanting to audition twenty voices before they can read a
 * book, so the switcher is not empty on a fresh install (owner, 03/09).
 * These are a SPREAD, not a ranking - there is no usage data to rank by:
 * the app's default voice, a natural voice of each gender, and a
 * storytelling voice of each, which is what a book most often wants.
 * Since 15/10 there IS measurement data (RE-VOICE-009): Đức Trí, the new
 * default, took the male storytelling slot from Thái Sơn, who was heard
 * exactly on only 31 % of short headings against Đức Trí's 96 %. Adam
 * stays as the familiar natural voice. Do not swap back without measuring.
 * Anything not in this build's catalogue is dropped rather than offered.
 */
export const STARTING_VOICES = [
  "Đức Trí",
  "Adam",
  "Trúc Ly",
  "Phạm Tuyên",
  "Ngọc Linh",
] as const;

/** The two voices each local engine brings into the quick picker when its
 * library finishes downloading (owner, 14/11, RE-VOICE-021). A pair per
 * engine, never a cap on the list. */
export const FEATURED: Readonly<Record<string, readonly [string, string]>> = {
  voxcpm: ["voxcpm:bao-lam", "voxcpm:thu-ha"],
  vieneu: ["Đức Trí", "Ngọc Linh"],
  kokoro: ["af_heart", "am_michael"],
};

/** The list with an engine's featured pair on the end: only the ids it does
 * not already hold, in the pair's order. Nothing is filtered against the
 * catalogue - `offeredVoices` does that at display, so a voice that is not
 * listed (yet) is stored and simply not shown. */
export function addFeatured(ids: readonly string[], engine: string): string[] {
  const pair = FEATURED[engine] ?? [];
  return [...ids, ...pair.filter((id) => !ids.includes(id))];
}

/** The list to start from: the stored one, or the starting five plus the
 * featured pair of every engine the catalogue lists.
 *
 * "Never chosen" and "chosen to be empty" are different, and only the first
 * gets seeded - otherwise a person who switched every voice off would find
 * them all back the next time they opened the app.
 */
export function initialShortlist(
  stored: string | null | undefined,
  catalogue: readonly Voice[],
): string[] {
  if (stored === null || stored === undefined || stored === "") {
    const wanted = new Set<string>(STARTING_VOICES);
    for (const engine of new Set(catalogue.map(engineOf))) {
      for (const id of FEATURED[engine] ?? []) wanted.add(id);
    }
    return catalogue.filter((voice) => wanted.has(voice.id)).map((voice) => voice.id);
  }
  return parseShortlist(stored).map((id) => rehomed(id, catalogue));
}

/** The same voice under the model this build actually offers.
 *
 * A paid voice id is `provider:model:voice`, so the reader's own list of
 * voices carries a MODEL inside every entry - and a provider retires a model
 * without asking. When OpenAI's tts-1 went (10/09), six voices this reader
 * had picked by hand were still on offer under the new model, with the same
 * names, and would have vanished from the switcher anyway because the ids no
 * longer matched anything in the catalogue.
 *
 * Only the model moves. The provider and the voice have to match exactly, so
 * this can never hand somebody a different voice than the one they chose -
 * and when there is no such voice, the id is left alone to be filtered out
 * the way it always was.
 */
function rehomed(id: string, catalogue: readonly Voice[]): string {
  if (catalogue.some((voice) => voice.id === id)) return id;
  const parts = id.split(":");
  if (parts.length !== 3) return id;
  const [provider, , name] = parts;
  const moved = catalogue.find((voice) => {
    const other = voice.id.split(":");
    return other.length === 3 && other[0] === provider && other[2] === name;
  });
  return moved ? moved.id : id;
}

/** The voices marked ★ (owner, 25/09: "đánh dấu voice favorite để lần sau
 * có thể thấy khi select voice").
 *
 * A second mark beside the switcher's, and independent of it (the owner
 * chose a star of its own over folding it into the switch): ★ decides
 * ORDER - a favourite stands first wherever voices are listed - while the
 * switch still decides what the switcher and the settings select offer.
 * Nothing is seeded: a favourite is only ever one the person chose. A paid
 * voice keeps its star when its provider moves it to a new model, the way
 * it keeps its place in the switcher.
 */
export function initialFavorites(
  stored: string | null | undefined,
  catalogue: readonly Voice[],
): string[] {
  return parseShortlist(stored).map((id) => rehomed(id, catalogue));
}

/** The favourites first, each part keeping the order it came in. Order
 * only: a favourite that is not in `voices` is not added to it. */
export function favoritesFirst<T extends Pick<Voice, "id">>(
  voices: readonly T[],
  favorites: readonly string[],
): T[] {
  const starred = new Set(favorites);
  return [
    ...voices.filter((voice) => starred.has(voice.id)),
    ...voices.filter((voice) => !starred.has(voice.id)),
  ];
}

export type VoiceGroup<T extends Pick<Voice, "id" | "engine">> = {
  /** `all` is the one group with no name: a single list needs no heading.
   * Otherwise "starred" or an engine id. Not `key`: the engine's tests read
   * `key: "…"` in the shell as a config key it has to know
   * (test_every_config_key_the_shell_asks_for…). */
  kind: string;
  voices: T[];
};

/** How the Voice picker in the settings panel groups what it offers (HIG
 * 3.13): the starred voices first, under their own name, then the rest by
 * the engine that speaks them - this Mac's engines, then the paid ones
 * (owner 13/11). A group is only named when there is more than one, and an
 * empty one is not there at all. Every group keeps the order the voices
 * came in. */
export function voiceGroups<T extends Pick<Voice, "id" | "engine">>(
  offered: readonly T[],
  favorites: readonly string[],
): VoiceGroup<T>[] {
  const starred = new Set(favorites);
  const favourite = offered.filter((voice) => starred.has(voice.id));
  const rest = offered.filter((voice) => !starred.has(voice.id));
  const engines = [...new Set(rest.map(engineOf))].sort((a, b) =>
    Number(!isLocalEngine(a)) - Number(!isLocalEngine(b)) || engineRank(a) - engineRank(b));
  if (!favourite.length && engines.length < 2) return [{ kind: "all", voices: [...offered] }];
  return [
    { kind: "starred", voices: favourite },
    ...engines.map((engine) => ({ kind: engine, voices: rest.filter((voice) => engineOf(voice) === engine) })),
  ].filter((group) => group.voices.length > 0);
}

const ENGINE_ORDER = Object.keys(ENGINE_NAMES);
const engineRank = (engine: string) => {
  const at = ENGINE_ORDER.indexOf(engine);
  return at < 0 ? ENGINE_ORDER.length : at;
};

/** Read the stored list. Anything unreadable is an empty list, never a
 * throw: a settings value is not worth a broken window. */
export function parseShortlist(stored: string | null | undefined): string[] {
  if (!stored) return [];
  try {
    const value: unknown = JSON.parse(stored);
    if (!Array.isArray(value)) return [];
    return value.filter((item): item is string => typeof item === "string");
  } catch {
    return [];
  }
}

export function serializeShortlist(ids: readonly string[]): string {
  return JSON.stringify(ids);
}

export function toggleShortlist(ids: readonly string[], id: string): string[] {
  return ids.includes(id) ? ids.filter((item) => item !== id) : [...ids, id];
}

/** What the reading UI offers: the marked voices, in the catalogue's own
 * order, plus the one being used.
 *
 * The current voice is always in the list even when it is not marked -
 * otherwise the menu would show a set that does not contain what you are
 * listening to, and there would be no way back to it. An empty shortlist is
 * left empty rather than seeded with everything: "I have not chosen yet" is
 * a real state, and it should offer the one voice in use, not twenty.
 */
export function offeredVoices(
  catalogue: readonly Voice[],
  shortlist: readonly string[],
  currentId: string,
): Voice[] {
  const wanted = new Set(shortlist);
  if (currentId) wanted.add(currentId);
  return catalogue.filter((voice) => wanted.has(voice.id));
}
