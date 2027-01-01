"""The VoxCPM2 voices ReadEase offers: fourteen designed speakers.

Each was designed once from a written description (VoxCPM2's voice design,
no real person's voice) and is spoken by cloning its reference clip, so every
sentence comes out in the same voice. The owner listened to and approved each
one on 2026-11-13; Minh Khôi and Bảo Lâm were redesigned and approved again on
2026-12-05 (fewer clicks).

`gain_db` brings the voice to about -16 LUFS: VoxCPM2 speaks each clone at its
own level, measured on two paragraphs of a reading. A fixed gain per voice
keeps the level steady across sentences, where measuring each short sentence
on its own would pump.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

#: What every reference clip says, word for word: cloning needs the text.
REFERENCE_TEXT = "Xin chào, tôi sẽ đọc sách cho bạn nghe hôm nay, chậm rãi và rõ ràng từng chữ."
VOICE_PREFIX = "voxcpm:"
_CLIPS = Path(__file__).with_name("voices")


@dataclass(frozen=True, slots=True)
class VoxcpmVoice:
    slug: str
    name: str
    trait: str
    gender: str
    gain_db: float
    #: The languages this voice reads. Each was designed and cloned from a
    #: Vietnamese clip, so all fourteen say "vi" only; a voice that is
    #: verified in English declares ("en",) or both.
    languages: tuple[str, ...] = ("vi",)

    @property
    def id(self) -> str:
        return VOICE_PREFIX + self.slug

    @property
    def label(self) -> str:
        sex = "Nam" if self.gender == "male" else "Nữ"
        return f"{self.name} — {sex} · {self.trait}"

    @property
    def clip(self) -> Path:
        return _CLIPS / f"{self.slug}.wav"


VOICES: tuple[VoxcpmVoice, ...] = (
    VoxcpmVoice("bao-lam", "Bảo Lâm", "Trầm ấm, chậm rãi", "male", 3.7),
    VoxcpmVoice("ong-khang", "Ông Khang", "Ông cụ kể chuyện", "male", 3.2),
    VoxcpmVoice("hoang-nam", "Hoàng Nam", "Phát thanh viên", "male", 2.8),
    VoxcpmVoice("gia-phong", "Gia Phong", "Trầm, bí ẩn", "male", 1.7),
    VoxcpmVoice("khai-minh", "Khải Minh", "Trẻ, trầm tĩnh", "male", 3.7),
    VoxcpmVoice("tan-loc", "Tấn Lộc", "Giọng miền Nam", "male", 2.9),
    VoxcpmVoice("minh-khoi", "Minh Khôi", "Trẻ, hài hước", "male", 3.4),
    VoxcpmVoice("thu-ha", "Thu Hà", "Ấm áp, dịu dàng", "female", 5.5),
    VoxcpmVoice("ba-lan", "Bà Lan", "Bà kể chuyện", "female", 7.1),
    VoxcpmVoice("thanh-van", "Thanh Vân", "Phát thanh viên", "female", 0.7),
    VoxcpmVoice("ngoc-tram", "Ngọc Trâm", "Trầm, bí ẩn", "female", 2.8),
    VoxcpmVoice("hoai-thuong", "Hoài Thương", "Trẻ, dịu dàng", "female", 0.8),
    VoxcpmVoice("diem-my", "Diễm My", "Giọng miền Nam", "female", 0.7),
    VoxcpmVoice("ha-vy", "Hạ Vy", "Trẻ, vui tươi", "female", 4.2),
)
VOICE_IDS = frozenset(voice.id for voice in VOICES)
_BY_ID = {voice.id: voice for voice in VOICES}


def voice_of(voice_id: str) -> VoxcpmVoice | None:
    return _BY_ID.get(voice_id)


@lru_cache(maxsize=1)
def voices_digest() -> str:
    """One short hash over what the sound depends on: every clip, its text and
    its gain. The audio cache keys on it, so re-recording a voice can never
    serve the old voice's sentences."""

    digest = hashlib.sha256(REFERENCE_TEXT.encode())
    for voice in VOICES:
        digest.update(f"{voice.slug}:{voice.gain_db}".encode())
        digest.update(voice.clip.read_bytes())
    return digest.hexdigest()[:12]
