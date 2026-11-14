"""The VoxCPM2 weights ReadEase downloads and keeps.

MLX's 8-bit conversion of OpenBMB's VoxCPM2 (Apache-2.0), pinned to one
revision; each file's SHA-256 was computed on the files of that revision
[fetched 2026-11-13] and the weights' hash equals the repository's LFS id.
The engine only fetches, checks and removes them; speaking is the job of the
separately built `voxcpm-server`.

A retry after a failure fetches only the files not yet whole: each file is
checked before it lands, so a file present at its pinned size and hash is kept.
"""

from __future__ import annotations

import hashlib
import os
import shutil
from pathlib import Path
from typing import Callable

from vieneu_reader.speech.kokoro import EnglishModelError, _fetch, _sha256

MODEL_REPO = "mlx-community/VoxCPM2-8bit"
MODEL_REVISION = "d52725898a0675703f7f9ddc5a4d1a3cdbb99032"
#: (name, SHA-256, bytes). README.md is left out: nothing reads it.
MODEL_FILES: tuple[tuple[str, str, int], ...] = (
    ("config.json", "005406ee534a26bc1821055f8c38ffa46fa6c3d3362bd04af5673a44689d92b8", 5_332),
    ("model.safetensors", "c07c59aca742fe8f53384a3da4d8a3b3fd98ddc77066dd4bd35b51e08c34a72f", 3_221_772_935),
    ("special_tokens_map.json", "068594063e37662c02b21acf42ebb334ef6a74fb810e68a2368f88f08351de76", 1_632),
    ("tokenizer.json", "f8984687e4a92a3503d521396d454b7d68e9fdaab2a0288eb3536c7c1aa4bc20", 3_676_772),
    ("tokenizer_config.json", "466575c55f0cf49530666c2e46ed14f26237dbd227ba7f4bb3bbec93df90edfc", 4_952),
)
MODEL_DIRECTORY = "voxcpm2-8bit-mlx"
# What a failed download or install says. Each is already in the shell's
# translation table (app/src/i18n.ts); the runtime install reuses them.
MISMATCH_MESSAGE = "Tệp giọng VoxCPM2 tải về không khớp bản đã kiểm định. Hãy thử tải lại."
FAILED_MESSAGE = "Chưa tải được giọng VoxCPM2. Kiểm tra kết nối mạng và dung lượng trống, rồi thử lại."
DISK_MESSAGE = (
    "Máy đã hết dung lượng trống nên chưa tải xong giọng đọc. "
    "Hãy giải phóng bớt dung lượng rồi thử lại."
)
START_MESSAGE = "Không khởi động được giọng VoxCPM2."
NO_RUNTIME_MESSAGE = "Máy này chưa có bộ chạy giọng VoxCPM2, nên chưa tải giọng được."
_READY_MARKER = "ready.sha256"
_READY = "Giọng VoxCPM2 đã sẵn sàng."
#: A "16 GB" Mac reports exactly 16 GiB.
MIN_MEMORY_BYTES = 16 << 30


def is_supported(machine: str, memory_bytes: int | None) -> bool:
    """Whether this Mac may download the voice: MLX needs Apple Silicon, and a
    reading peaks near 7 GB of memory (measured 2026-11-13 on an M4 Max)."""
    # Unknown memory is refused: a wrong yes costs a 3.2 GB download that cannot run.
    return machine == "arm64" and memory_bytes is not None and memory_bytes >= MIN_MEMORY_BYTES


def _url(name: str) -> str:
    return f"https://huggingface.co/{MODEL_REPO}/resolve/{MODEL_REVISION}/{name}"


def _manifest_digest() -> str:
    """One hash over the pinned list: the marker goes stale if the pin moves."""
    return hashlib.sha256(repr(MODEL_FILES).encode()).hexdigest()


class VoxcpmModelError(RuntimeError):
    """The download failed or did not match; the message says what to do."""


class VoxcpmModel:
    def __init__(self, models_path: Path, *, file_fetcher: Callable[..., None] | None = None):
        self._models_path = Path(models_path)
        self._file_fetcher = file_fetcher or _fetch

    @property
    def path(self) -> Path:
        return self._models_path / MODEL_DIRECTORY

    @property
    def is_model_ready(self) -> bool:
        try:
            marker = (self.path / _READY_MARKER).read_text(encoding="ascii").strip()
            return marker == _manifest_digest() and all(
                (self.path / name).is_file() and (self.path / name).stat().st_size == size
                for name, _, size in MODEL_FILES
            )
        except OSError:
            return False

    def remove(self) -> bool:
        root = self.path
        if root.is_symlink():
            raise ValueError("refusing to remove an unexpected path")
        try:
            shutil.rmtree(root)
        except FileNotFoundError:
            return False
        return True

    def _sweep_cut_off_downloads(self) -> None:
        """A download killed mid-file leaves its `.download-*` temp file (up
        to 3.2 GB); the fetcher only cleans up after itself when it returns."""
        try:
            for stale in self.path.glob(".download-*"):
                if stale.is_file() and not stale.is_symlink():
                    stale.unlink(missing_ok=True)
        except OSError:
            pass  # what is left is swept next time

    def _whole(self, name: str, sha256: str, size: int) -> bool:
        target = self.path / name
        return target.is_file() and target.stat().st_size == size and _sha256(target) == sha256

    def remaining_bytes(self) -> int:
        """Bytes still to fetch: the pinned files not on disk at their size.
        Sizes only, never a hash - the status asks this on every poll, and
        hashing 3.2 GB each time would be the cost of looking."""

        if self.is_model_ready:
            return 0
        total = 0
        for name, _, size in MODEL_FILES:
            try:
                whole = (self.path / name).stat().st_size == size
            except OSError:
                whole = False
            if not whole:
                total += size
        return total

    def prepare_model(self, progress_callback: Callable[[float, str], None]) -> None:
        if self.is_model_ready:
            # A cut-off file left beside whole weights is still 3.2 GB.
            self._sweep_cut_off_downloads()
            progress_callback(1.0, _READY)
            return
        total = sum(size for _, _, size in MODEL_FILES)
        downloading = "Đang tải giọng VoxCPM2 (khoảng 3,2 GB)…"
        progress_callback(0.0, downloading)
        self.path.mkdir(parents=True, exist_ok=True, mode=0o700)
        self._sweep_cut_off_downloads()
        done = 0
        for name, sha256, size in MODEL_FILES:
            if not self._whole(name, sha256, size):
                def report(landed: int, before: int = done) -> None:
                    progress_callback(0.98 * (before + min(landed, size)) / total, downloading)
                try:
                    self._file_fetcher(_url(name), self.path / name, sha256, report)
                except EnglishModelError as error:
                    # The shared fetcher's only own error: the hash did not match.
                    raise VoxcpmModelError(MISMATCH_MESSAGE) from error
                except Exception as error:  # a cancel is a BaseException and passes through
                    raise VoxcpmModelError(FAILED_MESSAGE) from error
            done += size
            progress_callback(0.98 * done / total, downloading)
        marker = self.path / _READY_MARKER
        descriptor = os.open(marker, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(descriptor, "w", encoding="ascii") as handle:
            handle.write(_manifest_digest())
        progress_callback(1.0, _READY)
