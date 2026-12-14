/** What a paid voice would cost this press of the button.
 *
 * The owner's rule for this feature (04/09): the figure goes IN the read
 * button, and the button stays disabled until there is one. So a person can
 * never spend money by pressing a button that had not yet told them the
 * price - which is the whole reason the estimate is exact rather than
 * indicative.
 *
 * The second rule is what is NOT here: "đừng hiện quá nhiều thông tin ra
 * ngoài". One number on the outside. Characters, credits, the session's
 * running total and the date the price was quoted all live behind the
 * settings button beside it.
 */
import { currentLanguage, decimal } from "../i18n.ts";

/** The engine's answer. `paid: false` is the local model - free, and the
 * button says nothing extra. */
export type Estimate = (
  | { paid: false; chars: number; utterances: number; chapters: number; language?: string }
  | {
      paid: true;
      provider: string;
      model: string;
      chars: number;
      utterances: number;
      chapters: number;
      /** What the text was found to be in - the paste screen's only way of
       * knowing, and what the language hint stands on. */
      language?: string;
      usd: number;
      units: number;
      /** What the provider bills. `tokens` cannot be counted off the text,
       * and arrives with `units: 0` - see `pricing.py`. */
      unit: "characters" | "credits" | "tokens";
      /** Whether the figure is arithmetic over the text (`counted`) or rests
       * on an assumed reading pace (`estimated`). See `pricing.py`. */
      billing: "counted" | "estimated";
      price_dated: string;
    }
) & {
  /** How long the reading would take to hear from where it would resume,
   * at the reader's rate (HIG 3.24). A forecast, not a ceiling. */
  remaining_s?: number;
};

/** How far one press reads. `null` chapters is the whole book, which is what
 * every reading did before paid voices existed. */
export const SCOPES: readonly (number | null)[] = [1, 2, 5, null];

const SCOPE_KEY = "readease.reading-scope";

export function storedScope(): number | null {
  try {
    const saved = localStorage.getItem(SCOPE_KEY);
    if (saved === "all") return null;
    const count = Number(saved);
    return SCOPES.includes(count) ? count : 1;
  } catch {
    // A reader who cannot remember the scope gets the cautious one, not the
    // expensive one: the default must never be "the whole book" by accident.
    return 1;
  }
}

export function rememberScope(chapters: number | null): void {
  try {
    localStorage.setItem(SCOPE_KEY, chapters === null ? "all" : String(chapters));
  } catch {
    // Forgetting it costs one click.
  }
}

/** How far a press of Read reaches with this voice. The scope caps a bill,
 * and is only offered under a voice that bills; a local voice reads on to
 * the end of the book, whatever the stored scope says. */
export function readingScope(voiceId: string, chapters: number | null): number | null {
  return isPaidVoice(voiceId) ? chapters : null;
}

/** True when this voice bills somebody. Paid voices are `provider:model:voice`
 * and the local catalogue never has two colons. */
export function isPaidVoice(voiceId: string): boolean {
  return voiceId.split(":").length >= 3;
}

/** The money, short enough to sit inside a button.
 *
 * Under a cent is real and must not round to "$0.00" - a reader who is told
 * zero and then charged has been misled, however small the sum. Above a
 * dollar the cents stop mattering next to the decision.
 */
export function formatUsd(usd: number): string {
  if (usd <= 0) return "$0";
  if (usd < 0.01) return `<$${decimal(0.01)}`;
  return `$${decimal(usd)}`;
}

/** Thousands the way the interface's language writes them: 12.400 in
 * Vietnamese, 12,400 in English. */
export function formatCount(value: number): string {
  return value.toLocaleString(currentLanguage() === "vi" ? "vi-VN" : "en-US");
}

/** What the button carries, or "" for a voice that costs nothing. */
export function buttonCost(estimate: Estimate | null): string {
  if (estimate === null || !estimate.paid) return "";
  return formatUsd(estimate.usd);
}

/** Which promise the button is allowed to make about that figure.
 *
 * `at_most` - the ceiling for a whole scope, and true for every way of
 *   starting a reading inside it (owner, 04/09).
 * `about` - the provider bills something the text cannot be counted into,
 *   so no ceiling can be promised at all. This outranks the scope: an
 *   estimate over one pasted paragraph is still an estimate.
 * `exact` - pasted text on a counted voice. The whole of it gets read, so
 *   the figure is the figure and hedging it would overstate the doubt.
 */
export function costPhrase(
  estimate: Estimate | null,
): "at_most" | "about" | "exact" | null {
  if (estimate === null || !estimate.paid) return null;
  if (estimate.billing === "estimated") return "about";
  return estimate.chapters > 0 ? "at_most" : "exact";
}

/** The providers a key can be given to, in the order they are offered. */
export const PROVIDERS: readonly { id: string; label: string; settingsKey: string }[] = [
  { id: "elevenlabs", label: "ElevenLabs", settingsKey: "elevenlabs_api_key" },
];

/** Providers this app no longer reads with - the engine's
 * `RETIRED_PROVIDERS`. Still RECOGNISED, because a book, the settings and a
 * shortlist outlive them and the reader must be told what went away; never
 * offered a key field, a catalogue row or a place in the first-run count.
 * OpenAI removes every speech model on 2027-01-06 (owner's decision 14/12). */
export const RETIRED_PROVIDERS: readonly { id: string; label: string }[] = [
  { id: "openai", label: "OpenAI" },
];

/** A provider's display name, offered or retired. */
export function providerLabel(id: string | null): string | undefined {
  return [...PROVIDERS, ...RETIRED_PROVIDERS].find((provider) => provider.id === id)?.label;
}

/** Which provider a voice belongs to, or null for the model on this Mac. */
export function providerOf(voiceId: string): string | null {
  if (!isPaidVoice(voiceId)) return null;
  const name = voiceId.split(":")[0];
  return [...PROVIDERS, ...RETIRED_PROVIDERS].some((provider) => provider.id === name)
    ? name
    : null;
}
