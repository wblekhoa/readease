/** The short token an engine refusal carries ("not_permitted", "book_gone").
 *
 * The shell wraps a refusal as `engine refused {method}: {token}`
 * (engine.rs); an older form was `{method} failed: {token}`. Both read the
 * same here. A refusal with a sentence instead of a token, a timeout or
 * anything else has no token: null. */
export function refusalToken(rejection: unknown): string | null {
  const found = /(?:engine refused|failed)\b[^:]*:\s*([a-z][a-z0-9_]*)\s*$/.exec(String(rejection));
  return found ? found[1] : null;
}
