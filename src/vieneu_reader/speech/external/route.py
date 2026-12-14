"""Which engine speaks this voice - decided once, in one pure function.

The workspace has paid for the alternative already: when the same
local-or-paid branch is retyped at the call site, at the button that starts
it, at the label, and at the estimate, they drift, and the drift shows up as
a button that offers something the engine then refuses (lesson
`hosted-vs-byok-route-picker-pure-function`). So the decision is data in,
verdict out, and every caller asks the same question.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Mapping

from .pricing import price_for

#: Which settings key holds which provider's credential.
KEY_FOR_PROVIDER: Mapping[str, str] = {
    "openai": "openai_api_key",
    "elevenlabs": "elevenlabs_api_key",
}

#: Providers this app no longer reads with. Their ids are still RECOGNISED -
#: a book, the settings file and a shortlist all outlive the provider, and an
#: id that stopped parsing as paid would be handed to the local model as a
#: voice name - but nothing is ever sent to them again, and the catalogue,
#: the key field and the model list leave them out.
#:
#: OpenAI, 14/12/2026 (owner's decision): every model its speech endpoint
#: serves - tts-1, tts-1-hd, gpt-4o-mini-tts and its snapshots - is removed
#: from the API on 2027-01-06, and the replacement it names,
#: gpt-realtime-2.1-mini, is a Realtime-API conversation model that the
#: speech endpoint does not serve [fetched 2026-12-14,
#: developers.openai.com/api/docs/deprecations]. ElevenLabs reads Vietnamese
#: better anyway, so readers are sent there or to the voices on this Mac.
RETIRED_PROVIDERS: frozenset[str] = frozenset({"openai"})

#: `provider_retired` - the voice belongs to a provider in
#: `RETIRED_PROVIDERS`. Like `unknown_model`, only choosing another voice
#: helps, but the reader is told WHICH thing went away, not just "a model".
#:
#: `unknown_model` is the one nobody can act on except by choosing another
#: voice: the id names a model this build has no price for, so it cannot be
#: quoted, capped or metered - and the provider might still serve it.
#:
#: `model_missing` is a local model's: its voices can be remembered by a
#: book or by settings from before the download was removed (or, since
#: 15/09, before it was ever made - either model is the reader's choice to
#: fetch), and a voice whose model is not on this Mac is refused by name,
#: with the sentence saying where to get it. There is no `wrong_language`
#: any more: the owner's decision (15/09) is that a voice is never refused
#: for the language it is handed - the shell suggests, the reader chooses.
BlockedReason = Literal[
    "no_key", "budget", "unknown_model", "model_missing", "provider_retired",
]


@dataclass(frozen=True, slots=True)
class Route:
    kind: Literal["local", "external", "blocked"]
    provider: str | None = None
    reason: BlockedReason | None = None


def provider_of(voice_id: str) -> str | None:
    """The provider a voice id names, or None for a local voice.

    Paid voices are `provider:model:voice` so they can never collide with the
    local catalogue, and so the price can be read off the id itself. A bare
    name is the local model's.
    """

    if ":" not in voice_id:
        return None
    provider = voice_id.split(":", 1)[0]
    return provider if provider in KEY_FOR_PROVIDER else None


def model_of(voice_id: str) -> str | None:
    """The provider's model, which is what the price is per."""

    parts = voice_id.split(":")
    if len(parts) < 3 or parts[0] not in KEY_FOR_PROVIDER:
        return None
    return parts[1]


def pick_voice_route(
    voice_id: str,
    *,
    keys: Mapping[str, object],
    would_exceed_budget: bool = False,
) -> Route:
    """Where this voice's audio should come from.

    `keys` is the settings document, so the caller does not have to know
    which key belongs to which provider.
    """

    provider = provider_of(voice_id)
    if provider is None:
        return Route("local")
    if provider in RETIRED_PROVIDERS:
        # First of all: nothing a key, a price or a budget could change.
        return Route("blocked", provider=provider, reason="provider_retired")
    if price_for(model_of(voice_id) or "") is None:
        # A voice id NAMES its model, and ids outlive the models they name: a
        # book remembers the voice it was last read with, a settings file
        # keeps one, and a shortlist keeps several. When this build has no
        # price for that model the text must not go out - the provider may
        # well still serve it and still bill for it, while the button carries
        # no figure, the ceiling is never asked and the meter never moves.
        # Refused by name, not remapped: swapping in another model would
        # change both the voice they picked and what it costs, silently.
        #
        # Ahead of the key check on purpose. A missing key is something the
        # reader can go and fix; this one they cannot, so it is the more
        # useful of the two things to be told.
        return Route("blocked", provider=provider, reason="unknown_model")
    if not keys.get(KEY_FOR_PROVIDER[provider]):
        return Route("blocked", provider=provider, reason="no_key")
    if would_exceed_budget:
        # Checked before anything is sent, so the ceiling holds rather than
        # being noticed on the way back.
        return Route("blocked", provider=provider, reason="budget")
    return Route("external", provider=provider)
