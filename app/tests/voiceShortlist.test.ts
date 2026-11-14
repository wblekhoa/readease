import { strict as assert } from "node:assert";
import { test } from "node:test";
import {
  FEATURED,
  STARTING_VOICES,
  addFeatured,
  canSpeak,
  chipName,
  favoritesFirst,
  initialFavorites,
  initialShortlist,
  matchesVoice,
  matchesVoiceFilters,
  offeredVoices,
  parseShortlist,
  sampleLanguage,
  serializeShortlist,
  speaksVietnamese,
  tidyName,
  toggleShortlist,
  voiceDescription,
  voiceDescriptionShown,
  voiceGender,
  voiceGroups,
  engineOf,
  isLocalEngine,
  voiceName,
  vouchedFor,
} from "../src/ui/voiceShortlist.ts";
import { setLanguage } from "../src/i18n.ts";
import { offeredFor, voicesFor } from "../src/ui/readingSources.ts";

// These cases are written in Vietnamese, and the interface now starts in
// English until the Mac says otherwise.
setLanguage("vi");

const CATALOGUE = [
  { id: "a", label: "Trúc Ly - Nữ · Bắc · Phong cách tự nhiên" },
  { id: "b", label: "Thái Sơn - Nam · Nam · Phong cách kể chuyện" },
  { id: "c", label: "Mai Anh - Nữ · Bắc · Phong cách tin tức" },
];

test("a label splits into the name and what the voice is like", () => {
  assert.equal(voiceName(CATALOGUE[0].label), "Trúc Ly");
  assert.equal(voiceDescription(CATALOGUE[0].label), "Nữ · Bắc · Phong cách tự nhiên");
  assert.equal(voiceDescription("Adam"), undefined);
  assert.equal(voiceName(undefined), "");
});

test("an unreadable stored list is an empty list, not a crash", () => {
  assert.deepEqual(parseShortlist(null), []);
  assert.deepEqual(parseShortlist("not json"), []);
  assert.deepEqual(parseShortlist('{"a":1}'), []);
  assert.deepEqual(parseShortlist('["a",2,"b"]'), ["a", "b"]);
  assert.deepEqual(parseShortlist(serializeShortlist(["a", "b"])), ["a", "b"]);
});

test("toggling adds and removes", () => {
  assert.deepEqual(toggleShortlist([], "a"), ["a"]);
  assert.deepEqual(toggleShortlist(["a", "b"], "a"), ["b"]);
});

test("what is offered keeps the catalogue's order", () => {
  assert.deepEqual(offeredVoices(CATALOGUE, ["c", "a"], "a").map((v) => v.id), ["a", "c"]);
});

test("the voice being used is offered even when it is not marked", () => {
  assert.deepEqual(offeredVoices(CATALOGUE, ["c"], "b").map((v) => v.id), ["b", "c"]);
});

test("nothing marked offers only the voice in use", () => {
  assert.deepEqual(offeredVoices(CATALOGUE, [], "b").map((v) => v.id), ["b"]);
});

const SHIPPED = STARTING_VOICES.map((id) => ({ id, label: `${id} - Nữ · Bắc` }))
  .concat([{ id: "Kim Thanh", label: "Kim Thanh - Nữ · Nam" }]);

test("chưa từng chọn thì bật sẵn năm giọng mở đầu", () => {
  assert.deepEqual(initialShortlist(null, SHIPPED), [...STARTING_VOICES]);
  assert.deepEqual(initialShortlist(undefined, SHIPPED), [...STARTING_VOICES]);
  assert.deepEqual(initialShortlist("", SHIPPED), [...STARTING_VOICES]);
});

test("giọng mở đầu mà bản dựng này không có thì bỏ, không mời", () => {
  assert.deepEqual(initialShortlist(null, [{ id: "Adam", label: "Adam" }]), ["Adam"]);
});

test("đã tự tắt hết thì tôn trọng, không mồi lại", () => {
  assert.deepEqual(initialShortlist("[]", SHIPPED), []);
  assert.deepEqual(initialShortlist('["Kim Thanh"]', SHIPPED), ["Kim Thanh"]);
});


/* A search that cannot find "Hùng" when you type "hung" is a search nobody
 * uses, and a name carrying the timestamp it was cloned at is filing, not a
 * name. Both showed up the moment an ElevenLabs account with forty-five
 * voices reached the panel (owner, 05/09). */

test("search ignores tone marks, in both directions", () => {
  const hung = { id: "elevenlabs:m:1", label: "Hùng - Giọng Nam, Miền Bắc · ElevenLabs" };
  assert.ok(matchesVoice(hung, "hung"));
  assert.ok(matchesVoice(hung, "Hùng"));
  assert.ok(matchesVoice(hung, "mien bac"));
  assert.ok(!matchesVoice(hung, "nữ"));
});

test("đ is folded too - it carries no combining mark", () => {
  const voice = { id: "v", label: "Đức Anh - kể chuyện" };
  assert.ok(matchesVoice(voice, "duc anh"));
  assert.ok(matchesVoice(voice, "ĐỨC"));
});

test("every word must match, so two words narrow the list", () => {
  const voice = { id: "v", label: "Minh Trung - Authentic Southern Vietnamese Male Voice" };
  assert.ok(matchesVoice(voice, "minh vietnamese"));
  assert.ok(!matchesVoice(voice, "minh northern"));
});

test("an empty query is not a filter", () => {
  assert.ok(matchesVoice({ id: "v", label: "Alloy · OpenAI" }, ""));
  assert.ok(matchesVoice({ id: "v", label: "Alloy · OpenAI" }, "   "));
});

test("a cloned voice loses the date it was saved with, and nothing else", () => {
  assert.equal(tidyName("JM – Husky & Engaging (2025-01-25_1100)"), "JM – Husky & Engaging");
  // Not a date: this is what the voice is.
  assert.equal(tidyName("Rob - Natural Authority (Real Time AI Voice)"), "Rob");
  assert.equal(tidyName("Hùng - Giọng Nam, Miền Bắc"), "Hùng");
});

/* A badge is a claim somebody made. Absence is "nobody checked", never "no". */

test("a voice the provider verified in Vietnamese says so, whatever the region tag", () => {
  assert.ok(speaksVietnamese({ languages: ["vi"] }));
  assert.ok(speaksVietnamese({ languages: ["en", "VI-VN"] }));
});

test("no verification, no claim - including the local model and OpenAI", () => {
  assert.ok(!speaksVietnamese({ languages: [] }));
  assert.ok(!speaksVietnamese({}));
  // The primary subtag decides, so an odd region tag is still Vietnamese.
  assert.ok(speaksVietnamese({ languages: ["en", "vi-fake"] }));
  assert.ok(!speaksVietnamese({ languages: ["en-us", "fr"] }));
});

test("gender uses explicit provider metadata and the structured local label only", () => {
  assert.equal(voiceGender({ id: "local-m", label: "Minh Đức - Nam · Bắc" }), "male");
  assert.equal(voiceGender({ id: "local-f", label: "Trúc Ly - Nữ · Bắc" }), "female");
  assert.equal(voiceGender({ id: "elevenlabs:model:id", label: "A", gender: "female" }, false), "female");
  assert.equal(voiceGender({ id: "openai:tts-1:nova", label: "Nova · OpenAI" }, false), null);
  assert.equal(voiceGender({ id: "elevenlabs:model:id", label: "Nam - Nam · provider description" }, false), null);
});

test("provider, gender and search filters combine instead of replacing each other", () => {
  const voices = [
    { id: "local-m", label: "Minh Đức - Nam · Bắc" },
    { id: "local-f", label: "Trúc Ly - Nữ · Bắc" },
    { id: "openai:tts-1:nova", label: "Nova · OpenAI" },
    { id: "elevenlabs:model:nhu", label: "Nhu · ElevenLabs", gender: "female" as const },
  ];
  // The source is the engine that speaks the voice (owner 13/11).
  const source = (id: string) => id.includes(":") ? id.split(":")[0] : "vieneu";

  assert.deepEqual(
    voices.filter((voice) => matchesVoiceFilters(voice, "", source(voice.id), "vieneu", "female")).map((voice) => voice.id),
    ["local-f"],
  );
  assert.deepEqual(
    voices.filter((voice) => matchesVoiceFilters(voice, "nhu", source(voice.id), "elevenlabs", "female")).map((voice) => voice.id),
    ["elevenlabs:model:nhu"],
  );
  assert.deepEqual(
    voices.filter((voice) => matchesVoiceFilters(voice, "", source(voice.id), "all", "male")).map((voice) => voice.id),
    ["local-m"],
  );
});

test("the SDK's em dash and the fixtures' hyphen both split a label; an en dash is part of a name", () => {
  assert.equal(voiceName("Phạm Tuyên — Nam · Bắc · Phong cách tự nhiên"), "Phạm Tuyên");
  assert.equal(voiceDescription("Phạm Tuyên — Nam · Bắc · Phong cách tự nhiên"), "Nam · Bắc · Phong cách tự nhiên");
  assert.equal(voiceName("Trúc Ly - Nữ · Bắc"), "Trúc Ly");
  assert.equal(voiceName("JM – Husky & Engaging"), "JM – Husky & Engaging");
  assert.equal(voiceDescription("Adam"), undefined);
});

test("the footer chip says the shortest name that still tells the voice apart", () => {
  const tuyen = { id: "Phạm Tuyên", label: "Phạm Tuyên — Nam · Bắc · Phong cách tự nhiên" };
  const son = { id: "Thái Sơn", label: "Thái Sơn — Nam · Nam · Phong cách kể chuyện" };
  const alloyOpenAI = { id: "openai:tts-1:alloy", label: "Alloy · OpenAI" };
  const alloyEleven = { id: "elevenlabs:m:alloy", label: "Alloy · ElevenLabs" };
  assert.equal(chipName(tuyen, [tuyen, son]), "Phạm Tuyên");
  assert.equal(chipName(alloyOpenAI, [alloyOpenAI, son]), "Alloy");
  // Two voices answering to the same name: the first descriptor comes along.
  const twin = { id: "Phạm Tuyên 2", label: "Phạm Tuyên — Nữ · Nam · Phong cách tin tức" };
  assert.equal(chipName(tuyen, [tuyen, twin]), "Phạm Tuyên · Nam");
  assert.equal(chipName(alloyOpenAI, [alloyOpenAI, alloyEleven]), "Alloy · OpenAI");
  // No label at all: the id is what there is.
  assert.equal(chipName({ id: "x", label: "" }, []), "x");
});

test("giọng chỉ bị loại khi CHÍNH nó khai ngôn ngữ khác", () => {
  const local = { languages: ["vi"] };
  const silent = { languages: [] as string[] };
  const unknown = {};
  const english = { languages: ["en"] };
  const both = { languages: ["vi", "en-US"] };

  // Model trên máy khai tiếng Việt, nên sách tiếng Anh không mời nó.
  assert.equal(canSpeak(local, "vi"), true);
  assert.equal(canSpeak(local, "en"), false);
  assert.equal(canSpeak(english, "vi"), false);
  assert.equal(canSpeak(both, "vi"), true);
  assert.equal(canSpeak(both, "en"), true);

  // "Không ai hỏi" KHÔNG phải "không đọc được": OpenAI chẳng công bố gì.
  for (const voice of [silent, unknown]) {
    assert.equal(canSpeak(voice, "vi"), true);
    assert.equal(canSpeak(voice, "en"), true);
  }

  // Thẻ vùng không làm lệch kết quả.
  assert.equal(canSpeak({ languages: ["en-GB"] }, "en"), true);
  assert.equal(canSpeak({ languages: ["vi-VN"] }, "vi"), true);
});

test("nhãn ngôn ngữ chỉ nói điều nhà cung cấp ĐÃ xác nhận", () => {
  // Ngược hẳn với canSpeak: nhãn nói cái ĐÃ BIẾT, bộ lọc không được hành
  // động trên cái chưa biết. Một giọng không ai hỏi thì không đeo cờ nào,
  // nhưng vẫn được mời đọc.
  const silent = { languages: [] as string[] };
  assert.equal(vouchedFor(silent, "vi"), false);
  assert.equal(vouchedFor(silent, "en"), false);
  assert.equal(canSpeak(silent, "vi"), true);
  assert.equal(canSpeak(silent, "en"), true);

  const both = { languages: ["vi-VN", "en-GB"] };
  assert.equal(vouchedFor(both, "vi"), true);
  assert.equal(vouchedFor(both, "en"), true);
  assert.equal(vouchedFor({ languages: ["en"] }, "vi"), false);

  // speaksVietnamese giờ là một lối gọi của vouchedFor, phải trả lời như nhau.
  for (const voice of [silent, both, { languages: ["vi"] }, {}]) {
    assert.equal(speaksVietnamese(voice), vouchedFor(voice, "vi"));
  }
});

/** Which language a voice auditions in.
 *
 * Before this, one Vietnamese sentence was handed to every voice: an
 * ElevenLabs voice vouched for English only stumbled through Vietnamese, and
 * a listener learned nothing about the voice they were considering paying
 * for.
 */
test("giọng chỉ được xác nhận tiếng Anh thì nghe thử bằng tiếng Anh", () => {
  assert.equal(sampleLanguage({ languages: ["en"] }, "vi"), "en");
  assert.equal(sampleLanguage({ languages: ["en"] }, "en"), "en");
});

test("giọng nói được cả hai thì nghe thử bằng tiếng của người đọc", () => {
  assert.equal(sampleLanguage({ languages: ["vi", "en"] }, "vi"), "vi");
  assert.equal(sampleLanguage({ languages: ["vi", "en"] }, "en"), "en");
});

test("giọng không khai gì thì theo giao diện — vắng mặt không phải là 'không thể'", () => {
  // Every OpenAI voice arrives this way; `canSpeak` reads absence the same.
  assert.equal(sampleLanguage({}, "vi"), "vi");
  assert.equal(sampleLanguage({ languages: [] }, "en"), "en");
});

/** Pinned rather than left to follow from the order of the branches: the
 * Vietnamese model publishes `["vi"]`, and a preview shows a voice in the
 * language it was made for - so an English interface must NOT talk it into
 * an English sample, whatever a reader may later choose to hand it. */
test("mô hình trên máy luôn nhận câu tiếng Việt, kể cả khi giao diện là tiếng Anh", () => {
  assert.equal(sampleLanguage({ languages: ["vi"] }, "en"), "vi");
  assert.equal(sampleLanguage({ languages: ["vi"] }, "vi"), "vi");
});

test("một giọng trả phí đổi model vẫn ở lại danh sách đổi nhanh", () => {
  // Id của giọng trả phí mang theo MODEL, mà nhà cung cấp bỏ model không hỏi
  // ai. Khi tts-1 biến mất (10/09), sáu giọng người đọc tự tay chọn vẫn còn
  // bán dưới model mới, cùng tên - nhưng id cũ không khớp gì trong catalogue
  // nữa nên sẽ rụng khỏi bảng đổi nhanh mà không ai nói gì.
  const catalogue = [
    { id: "Phạm Tuyên", label: "Phạm Tuyên" },
    { id: "openai:gpt-4o-mini-tts:alloy", label: "Alloy · OpenAI" },
    { id: "openai:gpt-4o-mini-tts:coral", label: "Coral · OpenAI" },
  ];
  const stored = JSON.stringify([
    "Phạm Tuyên", "openai:tts-1:alloy", "openai:tts-1:coral",
  ]);

  assert.deepEqual(initialShortlist(stored, catalogue), [
    "Phạm Tuyên",
    "openai:gpt-4o-mini-tts:alloy",
    "openai:gpt-4o-mini-tts:coral",
  ]);
});

test("chỉ có model được đổi - không bao giờ trả về một giọng khác", () => {
  const catalogue = [
    // Cùng tên nhưng KHÁC nhà cung cấp: không phải giọng người ta chọn.
    { id: "elevenlabs:eleven_v3:alloy", label: "Alloy · ElevenLabs" },
    // Nhà cung cấp đúng nhưng giọng đó không còn bán nữa.
    { id: "openai:gpt-4o-mini-tts:marin", label: "Marin · OpenAI" },
  ];
  const stored = JSON.stringify(["openai:tts-1:alloy"]);

  // Để nguyên id cũ, rồi bị lọc khỏi bảng đổi nhanh như trước - thà mất một
  // dòng còn hơn đưa nhầm giọng của người khác.
  assert.deepEqual(initialShortlist(stored, catalogue), ["openai:tts-1:alloy"]);
});

test("giọng vẫn còn thì id giữ nguyên từng chữ", () => {
  const catalogue = [{ id: "openai:gpt-4o-mini-tts:alloy", label: "Alloy" }];
  const stored = JSON.stringify(["openai:gpt-4o-mini-tts:alloy"]);
  assert.deepEqual(initialShortlist(stored, catalogue), ["openai:gpt-4o-mini-tts:alloy"]);
});

test("giọng chưa ai cho biết giới tính không khớp bộ lọc nào - tiền đề của dòng nhắc trong bảng", () => {
  // OpenAI không công bố giới tính cho bất kỳ giọng nào [fetched 2026-09-10],
  // nên `voiceGender` trả null và bộ lọc coi là KHÔNG khớp. Lọc "Nam" vì thế
  // giấu sạch cả mười ba giọng cùng lúc, và bảng đọc thành "OpenAI không có
  // giọng nam" - một điều khác hẳn. VoicesPanel đếm đúng số này để nói ra;
  // nếu luật khớp đổi, dòng nhắc kia thành sai và test này đỏ trước.
  const openai = { id: "openai:gpt-4o-mini-tts:onyx", label: "Onyx · OpenAI" };

  assert.equal(voiceGender(openai, false), null);
  assert.equal(matchesVoiceFilters(openai, "", "openai", "all", "male"), false);
  assert.equal(matchesVoiceFilters(openai, "", "openai", "all", "female"), false);
  // Nhưng vẫn ở đó khi không lọc - nó không biến mất, chỉ là không xếp được.
  assert.equal(matchesVoiceFilters(openai, "", "openai", "all", "all"), true);
});

test("the description a person reads says the region as a place, in their language", () => {
  const southMale = "Adam — Nam · Nam · Giọng đọc tự nhiên";
  const northFemale = "Trúc Ly — Nữ · Bắc · Phong cách tự nhiên";
  const central = "Quang Sơn — Nam · Trung · Phong cách tự nhiên";
  // What the filters read stays the SDK's own words.
  assert.equal(voiceDescription(southMale), "Nam · Nam · Giọng đọc tự nhiên");
  assert.equal(voiceGender({ id: "a", label: southMale }), "male");
  // What the person reads is not a stutter.
  setLanguage("vi");
  assert.equal(voiceDescriptionShown(southMale), "Nam · miền Nam · Giọng đọc tự nhiên");
  assert.equal(voiceDescriptionShown(northFemale), "Nữ · miền Bắc · Phong cách tự nhiên");
  assert.equal(voiceDescriptionShown(central), "Nam · miền Trung · Phong cách tự nhiên");
  setLanguage("en");
  assert.equal(voiceDescriptionShown(southMale), "Male · Southern · Natural voice");
  assert.equal(voiceDescriptionShown(northFemale), "Female · Northern · Natural");
  // A cloned voice's free-text description is passed through untouched.
  assert.equal(voiceDescriptionShown("JM – Husky & Engaging"), undefined);
  assert.equal(voiceDescriptionShown("Rachel — Warm, mid-range"), "Warm, mid-range");
  setLanguage("vi");
});

test("the English model's voices read through the same word table", () => {
  // The engine labels them in the Vietnamese catalogue's shape, so the
  // gender is read off the label like any local voice and the accent word
  // is said in the interface language.
  const heart = "Heart — Nữ · Mỹ";
  const michael = "Michael — Nam · Mỹ";
  assert.equal(voiceGender({ id: "af_heart", label: heart }), "female");
  assert.equal(voiceGender({ id: "am_michael", label: michael }), "male");
  assert.equal(voiceName(heart), "Heart");
  setLanguage("vi");
  assert.equal(voiceDescriptionShown(heart), "Nữ · giọng Mỹ");
  setLanguage("en");
  assert.equal(voiceDescriptionShown(michael), "Male · American");
  setLanguage("vi");
  // Vouched for English and not Vietnamese: made for the one, a hint away
  // from the other, previewed in English.
  const voice = { id: "af_heart", label: heart, languages: ["en"] };
  assert.equal(canSpeak(voice, "en"), true);
  assert.equal(canSpeak(voice, "vi"), false);
  assert.equal(sampleLanguage(voice, "vi"), "en");
});

test("a stored paid voice keeps its place while its provider is still being asked", () => {
  // At start-up the catalogue may hold the local voices only; the paid
  // provider answers later by event. The stored list must not lose the
  // entry in the meantime - it is filtered at display time, not here.
  const partial: Voice[] = [{ id: "Adam", label: "Adam — Nam Bộ", languages: [] }];
  const stored = JSON.stringify(["Adam", "elevenlabs:eleven_flash_v2_5:nhu"]);
  assert.deepEqual(initialShortlist(stored, partial), ["Adam", "elevenlabs:eleven_flash_v2_5:nhu"]);
  // And once the whole catalogue is in, the same call re-homes a moved model.
  const full: Voice[] = [...partial, { id: "elevenlabs:eleven_v3:nhu", label: "Nhu · ElevenLabs", languages: ["vi"] }];
  assert.deepEqual(initialShortlist(stored, full), ["Adam", "elevenlabs:eleven_v3:nhu"]);
});

test("yêu thích không mồi sẵn: chưa từng đánh dấu là rỗng", () => {
  // Unlike the switcher's list, nothing is starred on a fresh install: a
  // favourite is only ever one the person chose (owner, 25/09).
  assert.deepEqual(initialFavorites(null, CATALOGUE), []);
  assert.deepEqual(initialFavorites("", CATALOGUE), []);
  assert.deepEqual(initialFavorites('["b"]', CATALOGUE), ["b"]);
  assert.deepEqual(initialFavorites("not json", CATALOGUE), []);
});

test("giọng trả phí yêu thích theo model mới, như danh sách đổi nhanh", () => {
  const catalogue = [{ id: "openai:gpt-4o-mini-tts:alloy", label: "Alloy · OpenAI" }];
  assert.deepEqual(initialFavorites('["openai:tts-1:alloy"]', catalogue), ["openai:gpt-4o-mini-tts:alloy"]);
});

test("giọng yêu thích đứng đầu, mỗi phần giữ thứ tự vốn có", () => {
  assert.deepEqual(favoritesFirst(CATALOGUE, ["c", "b"]).map((voice) => voice.id), ["b", "c", "a"]);
  assert.deepEqual(favoritesFirst(CATALOGUE, []).map((voice) => voice.id), ["a", "b", "c"]);
  // Order only: a favourite the list does not hold is not added to it.
  assert.deepEqual(favoritesFirst(CATALOGUE.slice(0, 2), ["c"]).map((voice) => voice.id), ["a", "b"]);
});

/* The Voice picker's groups (HIG 3.13, owner 26/09; by engine since owner
   13/11: "phân chia rõ/minh bạch voice của các engine khác nhau"):
   favourites, then one group per engine - this Mac's first, then the paid
   ones - and a group is only named when there is more than one. */
const ALLOY = { id: "openai:gpt-4o-mini-tts:alloy", label: "Alloy · OpenAI" };
const HEART = { id: "af_heart", label: "Heart — Nữ · Mỹ", engine: "kokoro" };
const grouped = (groups: ReturnType<typeof voiceGroups>) => groups.map((group) => [group.kind, group.voices.map((voice) => voice.id)]);

test("ô chọn giọng: yêu thích một nhóm trên cùng, rồi từng engine trên máy, rồi API", () => {
  assert.deepEqual(grouped(voiceGroups([...CATALOGUE, HEART, ALLOY], ["c"])), [
    ["starred", ["c"]],
    ["vieneu", ["a", "b"]],
    ["kokoro", [HEART.id]],
    ["openai", [ALLOY.id]],
  ]);
});

test("ô chọn giọng: nhóm rỗng thì không có, kể cả khi mọi giọng trả phí đều là yêu thích", () => {
  assert.deepEqual(grouped(voiceGroups([...CATALOGUE, ALLOY], ["c", ALLOY.id])), [
    ["starred", ["c", ALLOY.id]],
    ["vieneu", ["a", "b"]],
  ]);
  assert.deepEqual(grouped(voiceGroups(CATALOGUE, ["a", "b", "c"])), [["starred", ["a", "b", "c"]]]);
});

test("ô chọn giọng: không yêu thích, một engine thì một danh sách không tên nhóm", () => {
  assert.deepEqual(grouped(voiceGroups(CATALOGUE, [])), [["all", ["a", "b", "c"]]]);
  assert.deepEqual(grouped(voiceGroups([...CATALOGUE, HEART], [])), [
    ["vieneu", ["a", "b", "c"]],
    ["kokoro", [HEART.id]],
  ]);
});

test("ô chọn giọng: yêu thích giữ thứ tự danh sách, và yêu thích không có mặt thì không thêm vào", () => {
  assert.deepEqual(grouped(voiceGroups(CATALOGUE, ["c", "a"])), [
    ["starred", ["a", "c"]],
    ["vieneu", ["b"]],
  ]);
  assert.deepEqual(grouped(voiceGroups(CATALOGUE.slice(0, 2), ["c"])), [["all", ["a", "b"]]]);
});

test("mỗi giọng thuộc một engine: engine tự khai, rồi nhà cung cấp trong mã, rồi VieNeu", () => {
  assert.equal(engineOf(HEART), "kokoro");
  assert.equal(engineOf({ id: "voxcpm:thu-ha", engine: "voxcpm" }), "voxcpm");
  assert.equal(engineOf(ALLOY), "openai");
  assert.equal(engineOf({ id: "a" }), "vieneu");
  assert.equal(isLocalEngine("voxcpm"), true);
  assert.equal(isLocalEngine("elevenlabs"), false);
});

test("a twin's chip says its first descriptor in the reader's language, not the SDK's", () => {
  const tuyen = { id: "Phạm Tuyên", label: "Phạm Tuyên — Nam · Bắc · Phong cách tự nhiên" };
  const twin = { id: "Phạm Tuyên 2", label: "Phạm Tuyên — Nữ · Nam · Phong cách tin tức" };
  setLanguage("en");
  try {
    assert.equal(chipName(tuyen, [tuyen, twin]), "Phạm Tuyên · Male");
    assert.equal(chipName(twin, [tuyen, twin]), "Phạm Tuyên · Female");
  } finally {
    setLanguage("vi");
  }
});

// RE-VOICE-021: each library brings two featured voices into the quick picker.
const BAO = { id: "voxcpm:bao-lam", label: "Bảo Lâm — Nam", languages: ["vi"], engine: "voxcpm" };
const THU_HA = { id: "voxcpm:thu-ha", label: "Thu Hà — Nữ", languages: ["vi"], engine: "voxcpm" };
const HONG = { id: "voxcpm:hong", label: "Hồng — Nữ", languages: ["vi"], engine: "voxcpm" };
const BELLA = { id: "af_bella", label: "Bella — Nữ · Mỹ", languages: ["en"], engine: "kokoro" };
const MICHAEL = { id: "am_michael", label: "Michael — Nam · Mỹ", languages: ["en"], engine: "kokoro" };

test("the featured pairs are the ones the owner chose", () => {
  assert.deepEqual(FEATURED.voxcpm, ["voxcpm:bao-lam", "voxcpm:thu-ha"]);
  assert.deepEqual(FEATURED.vieneu, ["Đức Trí", "Ngọc Linh"]);
  assert.deepEqual(FEATURED.kokoro, ["af_heart", "am_michael"]);
});

test("addFeatured appends the pair in order and never duplicates", () => {
  assert.deepEqual(addFeatured([], "voxcpm"), ["voxcpm:bao-lam", "voxcpm:thu-ha"]);
  assert.deepEqual(addFeatured(["Adam", "voxcpm:thu-ha"], "voxcpm"), ["Adam", "voxcpm:thu-ha", "voxcpm:bao-lam"]);
  // Already there: the same list comes back, in the reader's own order.
  const edited = ["voxcpm:thu-ha", "Adam", "voxcpm:bao-lam"];
  assert.deepEqual(addFeatured(edited, "voxcpm"), edited);
  // An engine with no pair changes nothing.
  assert.deepEqual(addFeatured(["Adam"], "openai"), ["Adam"]);
});

test("a Mac that never chose starts with the two featured voices of VoxCPM2 alone", () => {
  assert.deepEqual(initialShortlist(null, [BAO, THU_HA, HONG]), ["voxcpm:bao-lam", "voxcpm:thu-ha"]);
});

test("the never-chosen list adds every engine's featured pair to the starting five, in catalogue order", () => {
  const catalogue = [...SHIPPED, BAO, THU_HA, HONG, BELLA, MICHAEL, { id: "af_heart", label: "Heart", engine: "kokoro" }];
  assert.deepEqual(initialShortlist(null, catalogue), [
    ...STARTING_VOICES,
    "voxcpm:bao-lam",
    "voxcpm:thu-ha",
    "am_michael",
    "af_heart",
  ]);
  // A list the reader made is theirs: nothing is added to it.
  assert.deepEqual(initialShortlist('["Adam"]', catalogue), ["Adam"]);
});

// RE-VOICE-016: the 14 voices are Vietnamese only, so English shows no VoxCPM2 group.
test("the English tab has no VoxCPM2 group and no empty heading", () => {
  const all = [{ id: "Adam", label: "Adam", languages: ["vi"] }, BAO, THU_HA, BELLA, MICHAEL];
  const english = voicesFor(all, "en");
  assert.deepEqual(grouped(voiceGroups(english, [])), [["all", [BELLA.id, MICHAEL.id]]]);
  assert.deepEqual(grouped(voiceGroups(offeredFor(all, [BAO.id, BELLA.id], "", "en"), [])), [["all", [BELLA.id]]]);
  // With a favourite, the groups that exist are named and none is empty.
  const named = voiceGroups(english, [BELLA.id]).map((group) => group.kind);
  assert.deepEqual(named, ["starred", "kokoro"]);
  // The Vietnamese tab does list VoxCPM2 as its own group.
  assert.ok(voiceGroups(voicesFor(all, "vi"), []).some((group) => group.kind === "voxcpm"));
});
