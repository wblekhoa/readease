"""The sole adapter from VieNeu-TTS SDK objects to reader audio contracts."""

from __future__ import annotations

import errno
import json
import os
from pathlib import Path
import shutil
import stat
import tempfile
from contextlib import contextmanager
import time
from threading import RLock
from typing import Any, Callable, Iterator

from vieneu_reader.domain.models import AudioChunk, Voice
from vieneu_reader.domain.segmenter import normalize_paragraph

from .contracts import SynthesisSettings


ENGINE_VERSION = "3.6.3"
MODEL_REVISION = "2da0efab622a1722125991736524f080b751ef5b"
MODEL_REPO = "pnnbao-ump/VieNeu-TTS-v3-Turbo"
MODEL_DIRECTORY = "vieneu-v3-turbo"
# Both precisions live in the same repo revision, so the revision alone cannot
# tell them apart - see `model_revision` below, which is what keeps the audio
# cache and the ready marker from confusing one for the other.
PRECISIONS = {"int8": "onnx_int8", "fp32": "onnx_update"}
DEFAULT_PRECISION = "int8"
MODEL_SUBFOLDER = PRECISIONS[DEFAULT_PRECISION]
MODEL_FILES = (
    "vieneu_prefill.onnx",
    "vieneu_decode_step.onnx",
    "vieneu_acoustic_cached.onnx",
    "vieneu_backbone_shared.data",
    "vieneu_v3_heads.npz",
    "config.json",
    "tokenizer.json",
)
CODEC_REPO = "OpenMOSS-Team/MOSS-Audio-Tokenizer-Nano-ONNX"
CODEC_REVISION = "ceff0d0749bfb3fa2d61149794ec6feef0d1e1ae"
CODEC_DIRECTORY = "moss-audio-tokenizer-nano-onnx"
CODEC_FILES = (
    "moss_audio_tokenizer_decode_full.onnx",
    "moss_audio_tokenizer_decode_shared.data",
    "moss_audio_tokenizer_decode_step.onnx",
    "codec_browser_onnx_meta.json",
    "moss_audio_tokenizer_encode.onnx",
    "moss_audio_tokenizer_encode.data",
)
_READY_MARKER = ".vieneu-ready-{precision}.json"
# What the SDK said its voices were, the last time the model was loaded -
# kept beside the ready marker and stamped the same way, so the list can be
# answered without waking the model. Listing voices is the FIRST thing the
# shell asks, and it used to be the thing that loaded the weights: 1.5-2 s
# (measured 14/09) spent before the window could decide which screen to
# show. Read as far as 64 KiB; the list is a few KiB.
_VOICES_FILE = ".vieneu-voices-{precision}.json"
_VOICES_FILE_LIMIT = 65536
# What installs made before the model build became a choice wrote.
_LEGACY_READY_MARKER = ".vieneu-ready.json"
# What a ready marker has to agree on. The engine version is still written -
# the audio cache keys on it - but not gated on: the pinned files are the same
# across SDK releases and the SDK checks them itself at load. Gating on it sent
# every SDK upgrade back to the network for files already on disk, and an
# upgrade done offline read as "model not ready".
_MARKER_GATE = ("codec_revision", "model_revision")
# Mirrors BABBLE_MAX_SYLLABLES in the SDK: an utterance this short is checked
# for "saying more" after a slipped stop token, and generated again if it did.
# That guard lives in `infer`; `infer_stream` cannot carry it - the audio is
# already out before the check could run. Measured on 100 renders of ten 1-3
# word utterances (2026-09-07): 33% said more when streamed, 4% whole. The
# price is the wait for the first sound, which grows from the first chunk to
# the whole utterance - 0.1-0.4 s on this Mac - and the queue running ahead of
# the ear hides that everywhere but the first sentence of a reading.
SHORT_UTTERANCE_WORDS = 3
# The same short utterances are sampled more carefully than a sentence: one to
# three words carry no context to settle their tones, and at the 0.8 used for
# sentences a third came out with a wrong tone, a repeat or a slipped initial.
# Measured 13/10 on ten book-like utterances, ten renders each, two voices,
# Whisper large-v3-turbo listening back: 61 % heard exactly at 0.8, 71 % at 0.3,
# 74 % at 0.1, with Whisper's "made-up sentence" (its tell for broken audio)
# 10 -> 3 -> 0 (docs/local-voice-model-survey-2026-10.md, section 6).
SHORT_UTTERANCE_TEMPERATURE = 0.3
# How a sentence becomes sound in this adapter, beyond the SDK version: part of
# `engine_version`, so the audio cache never serves a short sentence made the
# old way. Bump it whenever this file changes what the SDK is asked.
SYNTHESIS_REVISION = "short-t0.3"
_SDK_LOAD_LOCK = RLock()


class ModelPreparationError(RuntimeError):
    """The local model could not be prepared for offline synthesis."""


class ModelNotReadyError(RuntimeError):
    """Synthesis was requested before explicit model preparation."""


def _preparation_message(error: BaseException) -> str:
    """Name what actually stopped the download instead of always blaming the network."""

    seen: set[int] = set()
    cause: BaseException | None = error
    while cause is not None and id(cause) not in seen:
        seen.add(id(cause))
        if isinstance(cause, OSError) and cause.errno == errno.ENOSPC:
            return (
                "Máy đã hết dung lượng trống nên chưa tải xong giọng đọc. "
                "Hãy giải phóng bớt dung lượng rồi thử lại."
            )
        cause = cause.__cause__ or cause.__context__
    return "Không thể chuẩn bị mô hình đọc tiếng Việt. Hãy kiểm tra mạng và thử lại."


@contextmanager
def _local_codec_downloads(codec_directory: Path) -> Iterator[None]:
    """Route VieNeu's unpinned codec lookup to the verified local snapshot."""

    import huggingface_hub

    directory = Path(codec_directory)
    original_download = huggingface_hub.hf_hub_download

    def local_download(
        repo_id: str,
        filename: str,
        *args: Any,
        **kwargs: Any,
    ) -> str:
        if repo_id != CODEC_REPO:
            raise FileNotFoundError("network access is disabled for the prepared SDK")
        if kwargs.get("subfolder") not in (None, "") or filename not in CODEC_FILES:
            raise FileNotFoundError("VieNeu requested an unknown codec asset")
        candidate = directory / filename
        if not candidate.is_file() or candidate.stat().st_size < 1:
            raise FileNotFoundError(f"missing pinned codec asset: {filename}")
        return str(candidate)

    with _SDK_LOAD_LOCK:
        huggingface_hub.hf_hub_download = local_download
        try:
            yield
        finally:
            huggingface_hub.hf_hub_download = original_download


def _load_sdk(*, codec_dir: str | None = None, **kwargs: Any) -> Any:
    from vieneu import Vieneu

    if codec_dir is None:
        return Vieneu(**kwargs)
    with _local_codec_downloads(Path(codec_dir)):
        return Vieneu(**kwargs)


def _download_snapshot(**kwargs: Any) -> str:
    from huggingface_hub import snapshot_download

    return snapshot_download(**kwargs)


class VieNeuSpeechEngine:
    def __init__(
        self,
        models_path: Path,
        sdk_factory: Callable[..., Any] | None = None,
        model_downloader: Callable[..., str] | None = None,
        precision: str = DEFAULT_PRECISION,
    ):
        if precision not in PRECISIONS:
            raise ValueError(f"unknown precision: {precision!r}")
        self._precision = precision
        self._models_path = Path(models_path)
        self._models_path.mkdir(parents=True, exist_ok=True, mode=0o700)
        self._models_path.chmod(0o700)
        self._requires_prepared_model = sdk_factory is None
        self._sdk_factory = sdk_factory or _load_sdk
        self._model_downloader = model_downloader or _download_snapshot
        self._sdk: Any | None = None
        self._lock = RLock()
        # When the model last did anything, for `release_if_idle`.
        self._last_used = 0.0
        self._generation = 0

    @property
    def engine_version(self) -> str:
        return f"{ENGINE_VERSION}+{SYNTHESIS_REVISION}"

    @property
    def precision(self) -> str:
        return self._precision

    @property
    def model_revision(self) -> str:
        # The precision belongs in here: the two builds share a repo revision
        # but do not produce the same audio, and this string is what the audio
        # cache and the ready marker are keyed on.
        return f"{MODEL_REVISION}+{self._precision}"

    @property
    def _model_root(self) -> Path:
        return self._models_path / MODEL_DIRECTORY

    @property
    def _onnx_subfolder(self) -> str:
        return PRECISIONS[self._precision]

    @property
    def _onnx_directory(self) -> Path:
        return self._model_root / self._onnx_subfolder

    @property
    def _codec_root(self) -> Path:
        return self._models_path / CODEC_DIRECTORY

    @property
    def _ready_marker(self) -> Path:
        # One marker per precision, so switching back to a build that is
        # already downloaded is instant rather than a fresh download.
        return self._models_path / _READY_MARKER.format(precision=self._precision)

    def _assets_present(self, precision: str | None = None) -> bool:
        directory = (
            self._onnx_directory
            if precision is None
            else self._model_root / PRECISIONS[precision]
        )
        model_present = all(
            (directory / filename).is_file()
            and (directory / filename).stat().st_size > 0
            for filename in MODEL_FILES
        )
        codec_present = all(
            (self._codec_root / filename).is_file()
            and (self._codec_root / filename).stat().st_size > 0
            for filename in CODEC_FILES
        )
        return model_present and codec_present

    def _read_marker(self, path: Path, limit: int = 4096) -> Any:
        flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
        flags |= getattr(os, "O_NOFOLLOW", 0)
        try:
            descriptor = os.open(path, flags)
        except OSError:
            return None
        try:
            metadata = os.fstat(descriptor)
            if (
                not stat.S_ISREG(metadata.st_mode)
                or metadata.st_uid != os.getuid()
                or metadata.st_size > limit
            ):
                return None
            payload = os.read(descriptor, limit + 1)
        finally:
            os.close(descriptor)
        try:
            return json.loads(payload.decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError):
            return None

    def _expected_marker(self, model_revision: str) -> dict[str, str]:
        return {
            "codec_revision": CODEC_REVISION,
            "engine_version": ENGINE_VERSION,
            "model_revision": model_revision,
        }

    def _marker_vouches(self, path: Path, model_revision: str) -> bool:
        marker = self._read_marker(path)
        if not isinstance(marker, dict):
            return False
        expected = self._expected_marker(model_revision)
        return all(marker.get(key) == expected[key] for key in _MARKER_GATE)

    def _marker_matches(self, precision: str | None = None) -> bool:
        precision = precision or self._precision
        marker = self._models_path / _READY_MARKER.format(precision=precision)
        if self._marker_vouches(marker, f"{MODEL_REVISION}+{precision}"):
            return True
        # An install from before this choice existed recorded readiness without
        # naming the build. It is on the default one; do not send it back to
        # download 158 MB it already has on disk.
        return precision == DEFAULT_PRECISION and self._marker_vouches(
            self._models_path / _LEGACY_READY_MARKER, MODEL_REVISION
        )

    def build_ready(self, precision: str) -> bool:
        """Whether one build could read now: its model files, the shared codec
        and its ready marker (written last, so a cut-off download lacks it).
        The same test `is_model_ready` runs for the build in use."""
        if precision not in PRECISIONS:
            return False
        try:
            return self._assets_present(precision) and self._marker_matches(precision)
        except OSError:
            return False

    def builds_ready(self) -> dict[str, bool]:
        """`build_ready` for every build, by precision."""
        return {precision: self.build_ready(precision) for precision in PRECISIONS}

    @property
    def is_model_ready(self) -> bool:
        return self.build_ready(self._precision)

    def _sdk_arguments(self, *, prepared: bool) -> dict[str, Any]:
        arguments: dict[str, Any] = {
            "mode": "v3turbo",
            "backend": "onnx",
            "precision": self._precision,
        }
        if prepared:
            arguments.update(
                backbone_repo=str(self._model_root),
                onnx_dir=str(self._onnx_directory),
                codec_dir=str(self._codec_root),
            )
        return arguments

    def _write_ready_marker(self) -> None:
        self._write_private_json(
            self._ready_marker, self._expected_marker(self.model_revision)
        )

    def _write_private_json(self, target: Path, document: Any) -> None:
        """Owner-only, written whole or not at all: a temp file beside the
        target, fsynced, then renamed over it."""
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=".vieneu-ready-",
            suffix=".tmp",
            dir=self._models_path,
        )
        temporary_path = Path(temporary_name)
        try:
            os.fchmod(descriptor, 0o600)
            payload = json.dumps(document, sort_keys=True).encode("utf-8")
            marker_file = os.fdopen(descriptor, "wb")
            descriptor = -1
            with marker_file:
                marker_file.write(payload)
                marker_file.flush()
                os.fsync(marker_file.fileno())
            temporary_path.replace(target)
        finally:
            if descriptor >= 0:
                os.close(descriptor)
            try:
                temporary_path.unlink()
            except FileNotFoundError:
                pass

    @property
    def _voices_file(self) -> Path:
        return self._models_path / _VOICES_FILE.format(precision=self._precision)

    def _remembered_voices(self) -> tuple[Voice, ...] | None:
        """The list the SDK gave last time, if it was for THIS model."""
        document = self._read_marker(self._voices_file, limit=_VOICES_FILE_LIMIT)
        if not isinstance(document, dict):
            return None
        expected = self._expected_marker(self.model_revision)
        if any(document.get(key) != expected[key] for key in expected):
            return None
        listed = document.get("voices")
        if not isinstance(listed, list) or not listed:
            return None
        voices: list[Voice] = []
        for entry in listed:
            if not isinstance(entry, dict):
                return None
            voice_id, label = entry.get("id"), entry.get("label")
            if not isinstance(voice_id, str) or not isinstance(label, str):
                return None
            voices.append(Voice(id=voice_id, label=label))
        return tuple(voices)

    def _remember_voices(self, voices: tuple[Voice, ...]) -> None:
        if not voices:
            return
        document = dict(self._expected_marker(self.model_revision))
        document["voices"] = [
            {"id": voice.id, "label": voice.label} for voice in voices
        ]
        try:
            self._write_private_json(self._voices_file, document)
        except OSError:
            # Not being able to remember costs the next launch a model load,
            # nothing more; it is not a reason to fail a listing that worked.
            pass

    def _voices_from_sdk(self) -> tuple[Voice, ...]:
        return tuple(
            Voice(id=voice_id, label=label)
            for label, voice_id in self._instance().list_preset_voices()
        )

    def warm(self) -> bool:
        """Load the model now, so the first reading does not have to.

        Meant for a background thread at start-up. Returns whether the
        model is loaded afterwards; a model that is not prepared yet is
        left alone - the setup screen owns that path.
        """
        if not self.is_model_ready:
            return False
        try:
            with self._lock:
                voices = self._voices_from_sdk()
        except ModelNotReadyError:
            return False
        self._remember_voices(voices)
        return True

    def installed_builds(self) -> dict[str, int]:
        """How much room each build of the model takes, or 0 if absent."""

        sizes: dict[str, int] = {}
        for precision, subfolder in PRECISIONS.items():
            directory = self._model_root / subfolder
            total = 0
            try:
                for path in directory.iterdir():
                    if path.is_file() and not path.is_symlink():
                        total += path.stat().st_size
            except OSError:
                total = 0
            sizes[precision] = total
        return sizes

    def remove_build(self, precision: str) -> bool:
        """Delete a downloaded build, the one in use included.

        Deleting model files has broken a working install here before, so this
        refuses everything except one known folder of one known build. The
        build in use goes only because the reader confirmed it: the loaded SDK
        is dropped first, so nothing keeps reading files that are gone, and a
        later reading finds no model and says so.
        """

        if precision not in PRECISIONS:
            raise ValueError(f"unknown precision: {precision!r}")
        directory = self._model_root / PRECISIONS[precision]
        # Belt and braces: the path must be exactly where that build lives.
        if directory.parent != self._model_root or directory.is_symlink():
            raise ValueError("refusing to remove an unexpected path")
        with self._lock:
            if precision == self._precision:
                self._sdk = None
            try:
                shutil.rmtree(directory)
            except FileNotFoundError:
                return False
            except OSError:
                return False
            marker = self._models_path / _READY_MARKER.format(precision=precision)
            try:
                marker.unlink()
            except OSError:
                pass
        return True

    def _configure_huggingface_environment(self, *, offline: bool = False) -> None:
        os.environ["HF_HOME"] = str(self._models_path)
        os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
        os.environ.setdefault("DO_NOT_TRACK", "1")
        if offline:
            os.environ["HF_HUB_OFFLINE"] = "1"

    def prepare_model(
        self,
        progress_callback: Callable[[float, str], None],
    ) -> None:
        """Download both pinned ONNX snapshots and validate offline readiness."""

        with self._lock:
            if self.is_model_ready:
                progress_callback(1.0, "Mô hình đọc tiếng Việt đã sẵn sàng.")
                return
            self._configure_huggingface_environment()
            progress_callback(0.0, "Đang tải mô hình đọc tiếng Việt lần đầu…")
            try:
                self._model_downloader(
                    repo_id=MODEL_REPO,
                    revision=MODEL_REVISION,
                    local_dir=str(self._model_root),
                    allow_patterns=[f"{self._onnx_subfolder}/*"],
                )
                progress_callback(0.55, "Đang tải bộ giải mã âm thanh…")
                self._model_downloader(
                    repo_id=CODEC_REPO,
                    revision=CODEC_REVISION,
                    local_dir=str(self._codec_root),
                    allow_patterns=list(CODEC_FILES),
                )
                if not self._assets_present():
                    raise OSError("pinned snapshot is incomplete")
                progress_callback(0.75, "Đang kiểm tra bộ đọc tiếng Việt…")
                self._configure_huggingface_environment(offline=True)
                sdk = self._sdk_factory(**self._sdk_arguments(prepared=True))
                if not sdk.list_preset_voices():
                    raise RuntimeError("VieNeu exposes no preset voices")
                self._sdk = sdk
                self._write_ready_marker()
                self._remember_voices(self._voices_from_sdk())
            except Exception as error:
                self._sdk = None
                raise ModelPreparationError(_preparation_message(error)) from error
            progress_callback(1.0, "Mô hình đọc tiếng Việt đã sẵn sàng.")

    def _instance(self) -> Any:
        with self._lock:
            self._last_used = time.monotonic()
            if self._sdk is None:
                prepared = self.is_model_ready
                self._configure_huggingface_environment(offline=prepared)
                if self._requires_prepared_model and not prepared:
                    raise ModelNotReadyError(
                        "Mô hình đọc tiếng Việt chưa được chuẩn bị."
                    )
                self._sdk = self._sdk_factory(
                    **self._sdk_arguments(prepared=prepared)
                )
            return self._sdk

    def voices(self) -> tuple[Voice, ...]:
        """The local voices - from the SDK when the model is loaded, from
        the remembered list when it is not, and by loading the model only
        when neither can answer."""
        # Without the lock: the reference is either the loaded SDK or None,
        # and while a background warm holds the lock for the whole load, a
        # listing that queued behind it would be waiting on the very thing
        # this exists to avoid (measured 14/09: 1.0 s).
        if self._sdk is not None:
            return self._voices_from_sdk()
        remembered = self._remembered_voices()
        if remembered is not None:
            return remembered
        with self._lock:
            voices = self._voices_from_sdk()
        self._remember_voices(voices)
        return voices

    def stream(
        self,
        text: str,
        voice_id: str,
        settings: SynthesisSettings = SynthesisSettings(),
    ) -> Iterator[AudioChunk]:
        normalized = normalize_paragraph(text)
        if not normalized:
            raise ValueError("speech text cannot be empty")
        with self._lock:
            token = self._generation
        sdk = self._instance()
        sampling = {
            "voice": voice_id,
            "temperature": settings.temperature,
            "top_k": settings.top_k,
            "top_p": settings.top_p,
            "max_chars": settings.max_chars,
            "repetition_penalty": settings.repetition_penalty,
        }
        if len(normalized.split()) <= SHORT_UTTERANCE_WORDS:
            sampling["temperature"] = min(
                settings.temperature, SHORT_UTTERANCE_TEMPERATURE
            )
            raw_stream = (sdk.infer(normalized, **sampling),)
        else:
            raw_stream = sdk.infer_stream(normalized, **sampling)
        for raw in raw_stream:
            with self._lock:
                if token != self._generation:
                    return
            if raw is None:
                continue
            if getattr(raw, "ndim", 1) != 1:
                raise ValueError("VieNeu returned non-mono audio")
            self._last_used = time.monotonic()
            converted = raw.astype("<f4", copy=False)
            pcm = converted.tobytes()
            if pcm:
                if len(pcm) % 4:
                    raise ValueError("VieNeu returned incomplete float32 audio")
                yield AudioChunk(pcm=pcm)

    def cancel(self) -> None:
        with self._lock:
            self._generation += 1

    def release_if_idle(self, idle_seconds: float, now: float | None = None) -> bool:
        """Drop the loaded model when it has done nothing for `idle_seconds`,
        so a Mac with 8 GB is not holding a voice nobody is using. The next
        reading loads it again (about a second); the voice list stays, read
        from the remembered copy. Returns whether anything was released."""

        with self._lock:
            if self._sdk is None:
                return False
            moment = time.monotonic() if now is None else now
            if moment - self._last_used < idle_seconds:
                return False
            # Write the voice list down first: without it, the next listing
            # would load the whole model back just to name its voices.
            try:
                self._remember_voices(self._voices_from_sdk())
            except Exception:
                pass
            self._sdk = None
            return True
