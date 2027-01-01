import assert from "node:assert/strict";
import { test } from "node:test";

import { setLanguage } from "../src/i18n.ts";
import { filterVoiceGroups, groupTitle, searchShows } from "../src/ui/voiceSearch.ts";
import { voiceGroups, type Voice } from "../src/ui/voiceShortlist.ts";

const NGOC: Voice = { id: "ngoc-huyen", label: "Ngọc Huyền - Nữ · Bắc · Phong cách kể chuyện" };
const DUC: Voice = { id: "duc-tri", label: "Đức Trí - Nam · Nam · Phong cách tin tức" };
const MINH: Voice = { id: "minh-duc", label: "Minh Đức - Nam · Bắc · Phong cách tin tức" };
const ALLOY: Voice = { id: "openai:gpt-4o-mini-tts:alloy", label: "Alloy" };
const NOVA: Voice = { id: "openai:gpt-4o-mini-tts:nova", label: "Nova" };
const HEART: Voice = { id: "af_heart", label: "Heart - Female · American", engine: "kokoro" };

const groups = () => voiceGroups([NGOC, DUC, HEART, ALLOY, NOVA], []);
const ids = (result: ReturnType<typeof groups>) => result.map((group) => [group.kind, group.voices.map((voice) => voice.id)]);

setLanguage("vi");

test("an empty or blank query returns the groups as they are", () => {
  const all = groups();
  assert.equal(filterVoiceGroups(all, ""), all);
  assert.equal(filterVoiceGroups(all, "   "), all);
});

test("a voice is found by name without marks, and đ matches d", () => {
  assert.deepEqual(ids(filterVoiceGroups(groups(), "ngoc")), [["vieneu", ["ngoc-huyen"]]]);
  assert.deepEqual(ids(filterVoiceGroups(groups(), "NGỌC HUYỀN")), [["vieneu", ["ngoc-huyen"]]]);
  assert.deepEqual(ids(filterVoiceGroups(groups(), "duc tri")), [["vieneu", ["duc-tri"]]]);
  assert.deepEqual(ids(filterVoiceGroups(groups(), "đức")), [["vieneu", ["duc-tri"]]]);
});

test("a voice is found by its description line, as the person reads it", () => {
  assert.deepEqual(ids(filterVoiceGroups(groups(), "mien nam")), [["vieneu", ["duc-tri"]]]);
  assert.deepEqual(ids(filterVoiceGroups(groups(), "ke chuyen")), [["vieneu", ["ngoc-huyen"]]]);
  setLanguage("en");
  assert.deepEqual(ids(filterVoiceGroups(groups(), "south")), [["vieneu", ["duc-tri"]]]);
  setLanguage("vi");
});

test("a voice is found by its group's title: the engine's name keeps all its voices", () => {
  assert.deepEqual(ids(filterVoiceGroups(groups(), "openai")), [["openai", ["openai:gpt-4o-mini-tts:alloy", "openai:gpt-4o-mini-tts:nova"]]]);
  assert.deepEqual(ids(filterVoiceGroups(groups(), "kokoro")), [["kokoro", ["af_heart"]]]);
});

test("a phrase matches as typed when any voice has it; only then do its words match apart", () => {
  const north = voiceGroups([MINH, DUC, ALLOY], []);
  // "Nam" (male) and "miền Bắc" are both on Minh Đức's line, yet he is not a Southern voice.
  assert.deepEqual(ids(filterVoiceGroups(north, "mien nam")), [["vieneu", ["duc-tri"]]]);
  // No voice has the phrase: the words are looked for apart.
  assert.deepEqual(ids(filterVoiceGroups(north, "alloy openai")), [["openai", ["openai:gpt-4o-mini-tts:alloy"]]]);
});

test("a group with no match is dropped with its title; several words must all match", () => {
  assert.deepEqual(ids(filterVoiceGroups(groups(), "alloy")), [["openai", ["openai:gpt-4o-mini-tts:alloy"]]]);
  assert.deepEqual(ids(filterVoiceGroups(groups(), "openai ngoc")), []);
  assert.deepEqual(ids(filterVoiceGroups(groups(), "zzz")), []);
});

test("the favourites group is matched by its own title too", () => {
  const starred = voiceGroups([NGOC, DUC, ALLOY], [DUC.id]);
  assert.equal(groupTitle("starred"), "Yêu thích");
  assert.deepEqual(ids(filterVoiceGroups(starred, "yeu thich")), [["starred", ["duc-tri"]]]);
});

test("a single list with no headings is still found by its engine's name", () => {
  const one = voiceGroups([ALLOY, NOVA], []);
  assert.equal(one[0].kind, "all");
  assert.equal(filterVoiceGroups(one, "openai")[0].voices.length, 2);
});

test("a starred voice is found by its engine's title too, not only by Favourites", () => {
  const starred = voiceGroups([NGOC, DUC, ALLOY, NOVA, HEART], [ALLOY.id, DUC.id]);
  assert.equal(starred[0].kind, "starred");
  assert.deepEqual(ids(filterVoiceGroups(starred, "openai")), [
    ["starred", [ALLOY.id]],
    ["openai", [NOVA.id]],
  ]);
  assert.deepEqual(ids(filterVoiceGroups(starred, "tren may")).map(([kind]) => kind), ["starred", "vieneu", "kokoro"]);
  assert.deepEqual(ids(filterVoiceGroups(starred, "kokoro")), [["kokoro", [HEART.id]]]);
});

test("the search field shows only when there are more than eight voices", () => {
  assert.equal(searchShows(0), false);
  assert.equal(searchShows(8), false);
  assert.equal(searchShows(9), true);
  assert.equal(searchShows(40), true);
});
