/** Finding a voice in the picker: the filter behind its search field.
 *
 * Typed the way a Vietnamese reader types: no marks, any case ("ngoc" finds
 * "Ngọc Huyền", "mien nam" finds the Southern voices, "openai" the whole
 * OpenAI group). A voice answers to its name, its description line as the
 * person reads it, the title of the group it stands in and its engine's;
 * every word typed must match one of those. Pure, so the rule is testable without a shell.
 */
import { text } from "../i18n.ts";
import { engineOf, engineTitle, fold, tidyName, voiceDescriptionShown, type Voice, type VoiceGroup } from "./voiceShortlist.ts";

/** The search shows when the list is longer than this. */
export const SEARCH_FROM = 8;

/** Whether the field shows for a list of `count` voices. */
export const searchShows = (count: number): boolean => count > SEARCH_FROM;

/** A group's heading in the picker; `all` has none. */
export const groupTitle = (kind: string): string =>
  kind === "all" ? "" : kind === "starred" ? text("voices.group_favorites") : engineTitle(kind);

/** The groups with only the voices that answer to `query`; a group left
 * empty goes with its title. An empty query gives back what it was given.
 *
 * The phrase as typed is looked for first, in one field at a time ("mien
 * nam" is the South, not a man from the North); when no voice has it, each
 * word is looked for across all three. */
export function filterVoiceGroups<T extends Voice>(
  groups: VoiceGroup<T>[],
  query: string,
): VoiceGroup<T>[] {
  const words = fold(query).split(/\s+/).filter(Boolean);
  if (!words.length) return groups;
  const phrase = words.join(" ");
  const pick = (answers: (fields: string[]) => boolean) =>
    groups
      .map((group) => ({
        ...group,
        voices: group.voices.filter((voice) =>
          answers([
            fold(tidyName(voice.label) || voice.id),
            fold(voiceDescriptionShown(voice.label) ?? ""),
            // The group's heading, if it has one; the voice's engine title
            // too, since a starred voice stands under Favourites, not its engine.
            fold(group.kind === "all" ? "" : groupTitle(group.kind)),
            fold(engineTitle(engineOf(voice))),
          ])),
      }))
      .filter((group) => group.voices.length > 0);
  const exact = pick((fields) => fields.some((field) => field.includes(phrase)));
  if (exact.length) return exact;
  return pick((fields) => {
    const haystack = fields.join(" ");
    return words.every((word) => haystack.includes(word));
  });
}
