"""One question, one answer, asked by every caller."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from vieneu_reader.speech.external.route import pick_voice_route, provider_of  # noqa: E402

KEYS = {"elevenlabs_api_key": "xi-something-long-enough"}
VOICE = "elevenlabs:eleven_v4_turbo:rachel"


class RouteTests(unittest.TestCase):
    def test_a_bare_name_is_the_local_model(self) -> None:
        self.assertIsNone(provider_of("Minh Đức"))
        self.assertEqual(pick_voice_route("Minh Đức", keys={}).kind, "local")

    def test_a_namespaced_voice_with_a_key_goes_outside(self) -> None:
        route = pick_voice_route(VOICE, keys=KEYS)
        self.assertEqual((route.kind, route.provider), ("external", "elevenlabs"))

    def test_a_model_this_build_has_no_price_for_never_leaves_the_machine(self) -> None:
        # Ids outlive the models they name - a book remembers the voice it
        # was last read with. The provider may still serve that model and
        # still bill for it, while nothing here could quote, cap or meter it.
        route = pick_voice_route("elevenlabs:eleven_turbo_v2_5:rachel", keys=KEYS)
        self.assertEqual(route.kind, "blocked")
        self.assertEqual(route.reason, "unknown_model")

    def test_it_says_that_before_it_says_the_key_is_missing(self) -> None:
        # A missing key is something the reader can go and fix; this is not,
        # so it is the more useful of the two to be told.
        route = pick_voice_route("elevenlabs:eleven_turbo_v2_5:rachel", keys={})
        self.assertEqual(route.reason, "unknown_model")

    # RE-VOICE-008
    def test_no_key_is_a_named_refusal_not_a_silent_fallback(self) -> None:
        # Falling back to the local voice without saying so would have the
        # reader hear a different voice than the one they picked and never
        # learn why.
        route = pick_voice_route(VOICE, keys={})
        self.assertEqual((route.kind, route.reason), ("blocked", "no_key"))

    def test_the_budget_blocks_before_anything_is_sent(self) -> None:
        route = pick_voice_route(VOICE, keys=KEYS, would_exceed_budget=True)
        self.assertEqual((route.kind, route.reason), ("blocked", "budget"))

    def test_an_unknown_prefix_is_a_local_voice_with_a_colon_in_its_name(self) -> None:
        # A local voice could be called anything; only known providers claim
        # a namespace.
        self.assertIsNone(provider_of("someone:else"))
        self.assertEqual(pick_voice_route("someone:else", keys={}).kind, "local")

    def test_the_model_rides_in_the_id_because_it_sets_the_price(self) -> None:
        from vieneu_reader.speech.external.route import model_of

        self.assertEqual(model_of("openai:gpt-4o-mini-tts:nova"), "gpt-4o-mini-tts")
        self.assertIsNone(model_of("Minh Đức"))
        self.assertIsNone(model_of("openai:alloy"))

    def test_each_provider_reads_its_own_key(self) -> None:
        self.assertEqual(
            pick_voice_route(VOICE, keys={"openai_api_key": "sk-long-enough"}).reason,
            "no_key",
        )
        self.assertEqual(pick_voice_route(VOICE, keys=KEYS).kind, "external")

    def test_a_retired_provider_is_refused_by_name_whatever_else_is_set(self) -> None:
        # OpenAI removes every speech model on 2027-01-06 (owner's decision
        # 14/12: stop offering it). An id a book or the settings still hold
        # must never go out, with its key or without, priced or not - and the
        # reason is one the reader can act on: choose another voice.
        for voice in ("openai:gpt-4o-mini-tts:alloy", "openai:tts-1:alloy"):
            for keys in ({"openai_api_key": "sk-long-enough"}, {}):
                with self.subTest(voice=voice, keys=keys):
                    route = pick_voice_route(voice, keys=keys)
                    self.assertEqual(
                        (route.kind, route.provider, route.reason),
                        ("blocked", "openai", "provider_retired"),
                    )

    def test_a_retired_id_still_reads_as_paid_never_as_a_local_name(self) -> None:
        # Handing `openai:...` to the local model as a voice NAME would read
        # the book in some default voice with no word about why.
        self.assertEqual(provider_of("openai:gpt-4o-mini-tts:alloy"), "openai")


if __name__ == "__main__":
    unittest.main()
