/** The short token an engine refusal carries ("not_permitted", "book_gone").
 *
 * The shell wraps a refusal as `engine refused {method}: {token}`
 * (engine.rs); an older form was `{method} failed: {token}`. Both read the
 * same here, and only when the whole message has that shape: a sentence
 * that merely ends in "failed: x" is not a refusal. A refusal with a
 * sentence instead of a token, a timeout or anything else has no token:
 * null. */
export function refusalToken(rejection: unknown): string | null {
  const found = /^(?:Error:\s*)?(?:engine refused [a-z][a-z0-9_]*\.[a-z][a-z0-9_.]*|[a-z][a-z0-9_]*\.[a-z][a-z0-9_.]* failed):\s*([a-z][a-z0-9_]*)\s*$/.exec(
    String(rejection),
  );
  return found ? found[1] : null;
}

/** The Apple Books panel's one sentence per engine token. */
export const APPLE_ERROR_KEYS = {
  not_permitted: "apple.error.not_permitted",
  encrypted: "apple.error.encrypted",
  too_large: "apple.error.too_large",
  book_missing: "apple.error.book_missing",
  book_gone: "apple.error.book_gone",
  not_in_library: "apple.error.not_in_library",
} as const;

/** The string key for a refusal the panel has words for, else null. Own
 * names only: "constructor" is a token nobody sent. */
export function appleErrorKey(rejection: unknown): (typeof APPLE_ERROR_KEYS)[keyof typeof APPLE_ERROR_KEYS] | null {
  const token = refusalToken(rejection);
  return token !== null && Object.prototype.hasOwnProperty.call(APPLE_ERROR_KEYS, token)
    ? APPLE_ERROR_KEYS[token as keyof typeof APPLE_ERROR_KEYS]
    : null;
}
