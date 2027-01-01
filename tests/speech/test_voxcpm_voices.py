"""The VoxCPM2 catalogue: every voice says which languages it speaks."""

from __future__ import annotations

import unittest

from vieneu_reader.speech.voxcpm.engine import VoxcpmSpeechEngine
from vieneu_reader.speech.voxcpm.voices import VOICES, VoxcpmVoice


class VoiceLanguageTests(unittest.TestCase):
    # RE-VOICE-016
    def test_all_fourteen_voices_speak_vietnamese_only(self) -> None:
        self.assertEqual(len(VOICES), 14)
        for voice in VOICES:
            with self.subTest(voice=voice.id):
                self.assertEqual(voice.languages, ("vi",))
                self.assertEqual(VoxcpmSpeechEngine.languages_of(voice.id), ("vi",))

    def test_a_voice_can_declare_english(self) -> None:
        voice = VoxcpmVoice("test", "Test", "Trait", "male", 0.0, languages=("en",))
        self.assertEqual(voice.languages, ("en",))

    def test_an_unknown_voice_has_no_languages(self) -> None:
        self.assertEqual(VoxcpmSpeechEngine.languages_of("voxcpm:nobody"), ())


if __name__ == "__main__":
    unittest.main()
