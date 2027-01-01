"""Speaks the VoxCPM2 voices through the separately built runtime.

The engine sidecar does not import MLX: it starts `voxcpm-server` (built by
scripts/build-voxcpm-runtime.sh) on the first VoxCPM2 sentence, keeps it warm
while reading, and stops it when idle - even for the saved voice - which frees
about 7 GB. One sentence at a time goes down the pipe; the audio comes back
through a private file.

Each voice is its reference clip cloned (voices.py), brought to about -16 LUFS
by its fixed gain and held under -1.5 dBFS by a short limiter.
"""

from __future__ import annotations

import json
import os
import select
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from threading import Lock, RLock
from typing import Any, Callable, Iterator

import numpy as np

from vieneu_reader.domain.language import language_of_text
from vieneu_reader.domain.models import AudioChunk, Voice
from vieneu_reader.domain.prosody import DEFAULT_SPEECH_LANGUAGE
from vieneu_reader.domain.segmenter import normalize_paragraph
from vieneu_reader.speech.contracts import SynthesisSettings
from vieneu_reader.speech.kokoro import trim_edges
from vieneu_reader.speech.voxcpm import numbers
from vieneu_reader.speech.voxcpm import runtime
from vieneu_reader.speech.voxcpm.model import (
    DISK_MESSAGE, MODEL_REVISION, NO_RUNTIME_MESSAGE, START_MESSAGE, VoxcpmModel, VoxcpmModelError,
)
from vieneu_reader.speech.voxcpm.voices import (
    REFERENCE_TEXT, VOICES, VoxcpmVoice, voice_of, voices_digest,
)

#: 2: numbers reach the runtime spelled out (RE-VOICE-018), so audio made
#: from digits is not replayed.
ENGINE_VERSION = "voxcpm2-mlx-2"
SAMPLE_RATE = 48_000
RUNTIME_DIRECTORY = runtime.DIRECTORY
RUNTIME_EXECUTABLE = runtime.EXECUTABLE
#: Kept free beyond what a download needs, for the partial files and the OS.
DISK_MARGIN_BYTES = 256 << 20
#: Same slice length as the English voice, for the same look-ahead and stop.
SLICE_SECONDS = 0.3
#: A new runtime's very first launch measured 30.9 s (macOS checks the
#: freshly downloaded libraries once); later launches about 2 s.
START_TIMEOUT_SECONDS = 180.0
#: A 240-character sentence takes a few seconds; two minutes means it hung.
SENTENCE_TIMEOUT_SECONDS = 120.0
#: A reply line is a small JSON document; this much with no newline is not one.
REPLY_LIMIT_BYTES = 1 << 20
LIMIT_CEILING = 10 ** (-1.5 / 20)
_LIMIT_BLOCK = SAMPLE_RATE // 200  # 5 ms
_LIMIT_HOLD_BLOCKS = 3  # each dip held 15 ms on either side


#: What `model_revision` says when no runtime is pinned (see `_runtime_identity`).
_UNPINNED_IDENTITY = "none"
#: The runtime phase of a job: the weights' size is not its size. This string
#: is already in the shell's translation table (app/src/i18n.ts).
_DOWNLOADING = "Đang chuẩn bị giọng đọc…"


class VoxcpmSpeechError(RuntimeError):
    """The runtime could not speak; the message says what to do."""


def limit(audio: np.ndarray, ceiling: float = LIMIT_CEILING) -> np.ndarray:
    """Pull down only the few milliseconds that would pass `ceiling`, with a
    smooth gain, so a voice can sit at -16 LUFS without clipping."""

    source = np.asarray(audio, dtype=np.float32).reshape(-1)
    if source.size == 0:
        return source
    blocks = -(-source.size // _LIMIT_BLOCK)
    padded = np.zeros(blocks * _LIMIT_BLOCK, dtype=np.float32)
    padded[: source.size] = np.abs(source)
    peaks = padded.reshape(blocks, _LIMIT_BLOCK).max(axis=1)
    gains = np.minimum(1.0, ceiling / np.maximum(peaks, 1e-9))
    edge = np.ones(_LIMIT_HOLD_BLOCKS, dtype=gains.dtype)
    held = np.lib.stride_tricks.sliding_window_view(
        np.concatenate([edge, gains, edge]), 2 * _LIMIT_HOLD_BLOCKS + 1
    ).min(axis=1)
    centres = (np.arange(blocks) + 0.5) * _LIMIT_BLOCK
    smooth = np.interp(np.arange(source.size), centres, held).astype(np.float32)
    return np.clip(source * smooth, -ceiling, ceiling)


def level(audio: np.ndarray, gain_db: float) -> np.ndarray:
    return limit(np.asarray(audio, dtype=np.float32) * np.float32(10 ** (gain_db / 20)))


def spoken_text(text: str, language: str | None = None) -> str:
    """The text the runtime is sent for `text`: numbers spelled out in the
    sentence's own language, with `language` (the reading's) deciding when
    the sentence is too short to tell (RE-VOICE-018). Without a digit it is
    the normalized text, unchanged; if the speller fails, the failure is
    logged and every digit is read digit by digit, so none reaches the
    runtime."""

    normalized = normalize_paragraph(text)
    if not numbers.has_digit(normalized):
        return normalized
    sentence_language = language_of_text(normalized, language or DEFAULT_SPEECH_LANGUAGE)
    try:
        return numbers.spell_numbers(normalized, sentence_language)
    except Exception as error:  # noqa: BLE001 - never fail a reading over the speller
        # Stderr is the engine's log; the type only, never the book's text.
        print(f"VoxCPM2 number speller failed ({type(error).__name__}); digits read one by one", file=sys.stderr)
        return numbers.spell_digits(normalized, sentence_language)


def _spawn(argv: list[str]) -> Any:
    # A bare environment: the runtime needs nothing of the reader's, and
    # HF_HUB_OFFLINE keeps it from ever reaching for the network.
    environment = {"PATH": "/usr/bin:/bin", "HF_HUB_OFFLINE": "1", "HOME": os.environ.get("HOME", "/")}
    return subprocess.Popen(
        argv,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        encoding="utf-8",
        bufsize=1,
        env=environment,
    )


class VoxcpmSpeechEngine:
    def __init__(
        self,
        models_path: Path,
        *,
        model: VoxcpmModel | None = None,
        runtime_fetcher: Callable[..., None] | None = None,
        disk_usage: Callable[[Path], Any] | None = None,
        process_factory: Callable[[list[str]], Any] | None = None,
        start_timeout: float = START_TIMEOUT_SECONDS,
        sentence_timeout: float = SENTENCE_TIMEOUT_SECONDS,
    ):
        self._models_path = Path(models_path)
        self._model = model or VoxcpmModel(self._models_path)
        self._runtime_fetcher = runtime_fetcher
        self._disk_usage = disk_usage or shutil.disk_usage
        self._spawn = process_factory or _spawn
        self._start_timeout = start_timeout
        self._sentence_timeout = sentence_timeout
        # One sentence at a time through the one pipe.
        self._pipe_lock = RLock()
        self._state_lock = Lock()
        self._generation = 0
        self._process: Any | None = None
        # The runtime that is still starting, before it has said ready:
        # `remove` stops it rather than wait out the start.
        self._starting: Any | None = None
        # Bytes read past the last whole reply line, kept for the next one.
        self._pending = b""
        self._scratch: Path | None = None
        self._last_used = 0.0

    # ---- identity -------------------------------------------------------

    @property
    def engine_version(self) -> str:
        return ENGINE_VERSION

    @property
    def model_revision(self) -> str:
        # The voices are part of the sound: the audio cache keys on this.
        # The runtime is part of the sound too: another build may speak another way.
        return f"{MODEL_REVISION}+voxcpm-{voices_digest()}+rt-{self._runtime_identity()}"

    @staticmethod
    def _runtime_identity() -> str:
        """The version the runtime that speaks reports in its ready line.

        With a pin, `_running` refuses any runtime that reports another
        version, or none, so the only one that ever speaks reports exactly
        `RUNTIME_VERSION`: that is the identity, before the runtime has
        started as much as after (read before the first start, the key must
        not change when the runtime says ready, or one runtime would split
        the cache in two). With no pin the runtime is a hand-installed one of
        unknown build whatever it reports, so it gets a marker no version can
        equal: its audio is never replayed as the pinned runtime's."""

        return runtime.RUNTIME_VERSION if runtime.has_pin() else _UNPINNED_IDENTITY

    # ---- what is on this Mac ---------------------------------------------

    @property
    def runtime_path(self) -> Path:
        return self._models_path / RUNTIME_DIRECTORY / RUNTIME_EXECUTABLE

    @property
    def has_runtime_pin(self) -> bool:
        """This build knows a runtime it can download (none is published yet)."""
        return runtime.has_pin()

    @property
    def is_runtime_ready(self) -> bool:
        """With a pin: the installed runtime is that one (its `ready.json`);
        without: an executable file, as before, so a hand-installed runtime
        keeps working."""
        return runtime.is_current(self._models_path)

    @property
    def runtime_current(self) -> bool:
        return self.is_runtime_ready

    def download_bytes(self) -> int:
        """What a download would fetch now: the weights not yet whole, and the
        runtime archive when this Mac lacks the pinned one."""
        total = int(self._model.remaining_bytes())
        if self.has_runtime_pin and not self.runtime_current:
            total += runtime.BYTES
        return total

    @property
    def is_weights_ready(self) -> bool:
        """The weights are whole on disk, with or without the runtime."""
        return bool(self._model.is_model_ready)

    @property
    def is_model_ready(self) -> bool:
        return self.is_runtime_ready and self.is_weights_ready

    def installed_size(self) -> int:
        """What Remove takes back: the weights, and the runtime when a pin
        says it can be downloaded again. Without a pin the runtime stays on
        this Mac (see `remove`), so counting it would leave a removed voice
        looking half downloaded."""

        total = runtime.installed_size(self._models_path) if self.has_runtime_pin else 0
        root = self._model.path
        try:
            if not root.is_dir() or root.is_symlink():
                return total  # no weights yet (or a cancel right after the runtime): the runtime still counts
            for path in root.rglob("*"):
                # A link is not ours to count, and a `.download-*` file is a
                # cut-off download the next one sweeps away.
                if path.is_file() and not path.is_symlink() and not path.name.startswith(".download-"):
                    total += path.stat().st_size
        except OSError:
            pass
        return total

    def prepare_model(self, progress_callback: Callable[[float, str], None]) -> None:
        """One job: the pinned runtime first when this Mac lacks it, then the
        weights; one bar, weighted by bytes."""

        pinned = self.has_runtime_pin
        if not pinned and not self.is_runtime_ready:
            # Checked first: weights without the runtime are 3.2 GB that
            # cannot speak, and this build has no runtime to download.
            raise VoxcpmModelError(NO_RUNTIME_MESSAGE)
        need_runtime = pinned and not self.runtime_current
        weights = int(self._model.remaining_bytes())
        runtime_bytes = runtime.BYTES if need_runtime else 0
        # Before the first byte: a download that cannot fit is told so now,
        # not after 3 GB. The unpacked runtime sits beside its archive.
        needed = weights + runtime_bytes + (runtime.UNPACKED_BYTES if need_runtime else 0)
        if needed:
            self._check_space(needed + DISK_MARGIN_BYTES)
        runtime.sweep(self._models_path)
        share = runtime_bytes / (runtime_bytes + weights) if runtime_bytes + weights else 0.0
        if need_runtime:
            def runtime_progress(fraction: float) -> None:
                progress_callback(share * fraction, _DOWNLOADING)

            kwargs = {"fetch": self._runtime_fetcher} if self._runtime_fetcher else {}
            runtime.install(self._models_path, runtime_progress, **kwargs)

        def weights_progress(fraction: float, message: str) -> None:
            progress_callback(share + (1.0 - share) * fraction, message)

        self._model.prepare_model(weights_progress)

    def _check_space(self, needed: int) -> None:
        probe = self._models_path
        while not probe.exists() and probe != probe.parent:
            probe = probe.parent
        try:
            free = self._disk_usage(probe).free
        except OSError:
            return  # cannot tell: let the download try, as before
        if free < needed:
            raise VoxcpmModelError(DISK_MESSAGE)

    def remove(self) -> bool:
        """Remove the weights (the 3.2 GB), and the runtime when a pin says
        it can be downloaded again. With no pin the runtime stays: there is no
        download for it, so removing it could not be undone.

        Under the pipe lock, as `kokoro.py` removes under its own: a runtime
        that is speaking finishes its sentence first, then is stopped, so the
        weights never go from under a process that is reading them. One that
        is still starting (up to 3 minutes if it hangs, past the shell's
        30 s) is killed first: its start fails at once, with the lock freed."""

        with self._state_lock:
            starting = self._starting
        if starting is not None:
            try:
                starting.kill()
            except OSError:
                pass  # already gone
        with self._pipe_lock:
            self._stop()
            removed = self._model.remove()
            if self.has_runtime_pin:
                removed = runtime.remove(self._models_path) or removed
            return removed

    # ---- speaking -------------------------------------------------------

    def voices(self) -> tuple[Voice, ...]:
        return tuple(Voice(id=voice.id, label=voice.label) for voice in VOICES)

    @staticmethod
    def languages_of(voice_id: str) -> tuple[str, ...]:
        voice = voice_of(voice_id)
        return voice.languages if voice else ()

    @staticmethod
    def gender_of(voice_id: str) -> str | None:
        voice = voice_of(voice_id)
        return voice.gender if voice else None

    def warm(self) -> bool:
        """Start the runtime now, so the first sentence does not wait for it."""

        if not self.is_model_ready:
            return False
        try:
            with self._pipe_lock:
                self._running()
        except (VoxcpmSpeechError, OSError, ValueError):
            return False
        return True

    def stream(
        self,
        text: str,
        voice_id: str,
        settings: SynthesisSettings = SynthesisSettings(),
        *,
        language: str | None = None,
    ) -> Iterator[AudioChunk]:
        """`settings` belongs to the Vietnamese model's sampler; VoxCPM2 has
        its own and ignores it. `language` is the reading's language, the
        fallback for a sentence too short to tell its own (`spoken_text`)."""

        voice = voice_of(voice_id)
        if voice is None:
            raise ValueError(f"unknown VoxCPM2 voice: {voice_id!r}")
        normalized = self.spoken_text(text, language)
        if not normalized:
            raise ValueError("speech text cannot be empty")
        with self._state_lock:
            token = self._generation
        with self._pipe_lock:
            if self._cancelled(token):
                return
            raw = self._speak(normalized, voice)
        if self._cancelled(token):
            return
        audio = level(trim_edges(raw, sample_rate=SAMPLE_RATE), voice.gain_db)
        slice_length = int(SAMPLE_RATE * SLICE_SECONDS)
        for start in range(0, audio.size, slice_length):
            if self._cancelled(token):
                return
            pcm = audio[start:start + slice_length].astype("<f4", copy=False).tobytes()
            if pcm:
                yield AudioChunk(pcm=pcm, sample_rate=SAMPLE_RATE)

    @staticmethod
    def spoken_text(text: str, language: str | None = None) -> str:
        """What `stream` sends the runtime; the audio cache keys on it."""

        return spoken_text(text, language)

    def cancel(self) -> None:
        with self._state_lock:
            self._generation += 1

    def release_if_idle(self, idle_seconds: float, now: float | None = None) -> bool:
        """Stop the runtime when no VoxCPM2 sentence was spoken for
        `idle_seconds`; the next one starts it again (about 2 s)."""

        if not self._pipe_lock.acquire(blocking=False):
            return False  # mid-sentence
        try:
            if self._process is None:
                return False
            moment = time.monotonic() if now is None else now
            if moment - self._last_used < idle_seconds:
                return False
            self._stop()
            return True
        finally:
            self._pipe_lock.release()

    # ---- the runtime process ---------------------------------------------

    def _cancelled(self, token: int) -> bool:
        with self._state_lock:
            return token != self._generation

    def _speak(self, text: str, voice: VoxcpmVoice) -> np.ndarray:
        process = self._running()
        if self._pending:
            # A line nobody asked for would be read as this sentence's reply.
            self._stop()
            process = self._running()
        out = self._scratch_dir() / "sentence.f32"
        request = {"text": text, "ref_audio": str(voice.clip), "ref_text": REFERENCE_TEXT, "out": str(out)}
        try:
            process.stdin.write(json.dumps(request, ensure_ascii=False) + "\n")
            process.stdin.flush()
            reply = self._reply(process, self._sentence_timeout)
        except (OSError, ValueError, VoxcpmSpeechError) as error:
            self._stop()
            raise VoxcpmSpeechError("Giọng VoxCPM2 vừa dừng giữa chừng. Hãy đọc lại câu này.") from error
        if not reply.get("ok"):
            raise VoxcpmSpeechError("Giọng VoxCPM2 không đọc được câu này.")
        try:
            audio = np.fromfile(out, dtype="<f4")
        finally:
            out.unlink(missing_ok=True)
        self._last_used = time.monotonic()
        return audio

    def _running(self) -> Any:
        process = self._process
        if process is not None and process.poll() is None:
            return process
        self._stop()
        if not self.is_model_ready:
            raise VoxcpmSpeechError("Giọng VoxCPM2 chưa có trên máy này.")
        try:
            process = self._spawn([str(self.runtime_path), str(self._model.path)])
        except (OSError, ValueError) as error:
            raise VoxcpmSpeechError("Không khởi động được giọng VoxCPM2.") from error
        self._process = process
        with self._state_lock:
            self._starting = process
        # Kept only once it says it is ready: any other answer stops it, so
        # the next sentence never finds a runtime nobody confirmed.
        try:
            ready = self._reply(process, self._start_timeout)
            if not ready.get("ready"):
                raise VoxcpmSpeechError(START_MESSAGE)
            # A runtime of another build is refused. One that reports no
            # version is an older hand-installed build: refused only once a
            # pin says which build this app wants.
            version = ready.get("version")
            if (version is None and self.has_runtime_pin) or (version is not None and version != runtime.RUNTIME_VERSION):
                raise VoxcpmSpeechError(START_MESSAGE)
        except VoxcpmSpeechError:
            self._stop()
            raise
        except (OSError, ValueError) as error:
            self._stop()
            raise VoxcpmSpeechError("Không khởi động được giọng VoxCPM2.") from error
        finally:
            with self._state_lock:
                self._starting = None
        self._last_used = time.monotonic()
        return process

    def _reply(self, process: Any, timeout: float) -> dict[str, Any]:
        """The next line from the runtime, within `timeout` in all.

        Read from the raw descriptor, never through the text stream: its
        `readline` blocks past any deadline on a line that has no newline
        yet. Whole lines are decoded, so a character split across two reads
        arrives whole; what came after the line waits in `_pending`."""

        deadline = time.monotonic() + timeout
        descriptor = process.stdout.fileno()
        while b"\n" not in self._pending:
            if len(self._pending) > REPLY_LIMIT_BYTES:
                raise VoxcpmSpeechError("Giọng VoxCPM2 trả lời sai.")
            left = deadline - time.monotonic()
            if left <= 0:
                raise VoxcpmSpeechError("Giọng VoxCPM2 không trả lời.")
            readable, _, _ = select.select([descriptor], [], [], left)
            if not readable:
                continue
            block = os.read(descriptor, 1 << 16)
            if not block:
                raise VoxcpmSpeechError("Giọng VoxCPM2 đã dừng.")
            self._pending += block
        line, _, self._pending = self._pending.partition(b"\n")
        try:
            document = json.loads(line.decode("utf-8"))
        except ValueError as error:  # not UTF-8, or not JSON
            raise VoxcpmSpeechError("Giọng VoxCPM2 trả lời sai.") from error
        if not isinstance(document, dict):
            raise VoxcpmSpeechError("Giọng VoxCPM2 trả lời sai.")
        return document

    def _scratch_dir(self) -> Path:
        if self._scratch is None or not self._scratch.is_dir():
            self._scratch = Path(tempfile.mkdtemp(prefix="readease-voxcpm-"))
        return self._scratch

    def _stop(self) -> None:
        process, self._process = self._process, None
        self._pending = b""
        if process is not None:
            try:
                process.stdin.close()
            except OSError:
                pass
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            if process.stdout is not None:
                process.stdout.close()
        if self._scratch is not None:
            shutil.rmtree(self._scratch, ignore_errors=True)
            self._scratch = None
