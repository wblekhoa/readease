#!/usr/bin/env python3
"""Fail-closed checks for a clean source export and, optionally, a built bundle."""

from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import plistlib
import re
import subprocess
import sys
import tomllib


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_NAME = "public-source-manifest.json"
FORBIDDEN_SUFFIXES = {
    ".db",
    ".epub",
    ".m4a",
    ".mp3",
    ".onnx",
    ".pdf",
    ".sqlite",
    ".sqlite3",
    ".wav",
}
# The exceptions to the ".onnx" and ".wav" rules, named file by file and
# pinned by hash. The ".onnx" rule exists to keep model WEIGHTS - the 300 MB
# kind, downloaded and licensed separately - out of the public tree; the two
# networks here are the English G2P's out-of-lexicon reader, 3 MB exported
# at development time from an Apache-2.0 model (`legal/MODEL_PROVENANCE.md`),
# package data the engine cannot read English without. The ".wav" rule keeps
# recordings and rendered speech out; the three files here are the chapter
# chimes (owner's pick, 16/09), each under a second or two of generated
# sound, provenance in `THIRD_PARTY_NOTICES.md`. The two ".m4a" files are the
# landing page's voice demos (owner, 07/10): a short paragraph each, rendered by the
# app's own models, plus the paid-voice samples from each provider's stock
# voice; provenance in `assets/voice-demos/README.md`. The fourteen VoxCPM2
# reference clips (owner, 14/11) are designed voices, no one's recording:
# each voice IS its clip, so the engine cannot speak it without the file;
# provenance in `THIRD_PARTY_NOTICES.md`. A re-export or re-render
# changes the hash and has to come back here, which is the review it
# deserves.
PUBLIC_MODEL_ASSETS = {
    "src/vieneu_reader/speech/english/fallback_assets/encoder.onnx": "b30b54249cb644f435be6dbe1cf23840ec298a22f33df74154cf31d8234741db",
    "src/vieneu_reader/speech/english/fallback_assets/decoder.onnx": "5fff21a2732d91e4b29ec26ebcb0ee4d719c5389cd241c61d0bdb434b77b3a21",
    "src/vieneu_reader/speech/chimes/marimba.wav": "68e78813a7487b44f9851738b836cc4c3551582aaf09da31b713d68b0bbff137",
    "src/vieneu_reader/speech/chimes/harp.wav": "c47dcf36966ac8a6a0a6cda37e1e24655c47bcb13456221711c9618a7e83db45",
    "src/vieneu_reader/speech/chimes/piano.wav": "a1dfb65859aef7f9fbaae912450b26c79d6c7ff6b1ef3ed00a6bfed953ccc702",
    "src/vieneu_reader/speech/chimes/part-marimba.wav": "d7c69099fe1e202568724305054e00d8dc4dfdb94d657ec749d2cb7391d1d7d0",
    "assets/voice-demos/vi.m4a": "4eaddda0d9bbc4b95c9ca92df32ca53b844816693b90cbf027733af94345db60",
    "assets/voice-demos/en.m4a": "33e8e13a7d5e074fd1037b8500ce91ef85c2b300bc0e7243efcd59b6056a8168",
    "assets/voice-demos/openai-vi.m4a": "796e26afb4bcebb09c1b32bbf898de602759ca4bc349818179a559c9ba52b6dd",
    "assets/voice-demos/openai-en.m4a": "40fc42f5b5c662d8fdca53b638aa17b5a17d20a955ede75de165e96ba7bf5d48",
    "assets/voice-demos/elevenlabs-vi.m4a": "c1a420338784a85d60b59edd154053fb6f78f0fe988ef749407f4f82db83dea9",
    "assets/voice-demos/elevenlabs-en.m4a": "2db6acbfcca18753e0e73100591d2711bbdb51dcb89cff68c919652c1fa6b50b",
    "src/vieneu_reader/speech/voxcpm/voices/ba-lan.wav": "c34bec4e1a662c1fa23ea601cae6c406504322ae4700b5b86ad330ab3855a30b",
    "src/vieneu_reader/speech/voxcpm/voices/bao-lam.wav": "f0a008e8f2d06e813cfc1e5c5a87ffb5131b0b6e20255bd0aeaa3e5283768d39",
    "src/vieneu_reader/speech/voxcpm/voices/diem-my.wav": "07a575ea2c71711b8cd6c5010c665c709dd8e4fd9402824df904aafcfde72be3",
    "src/vieneu_reader/speech/voxcpm/voices/gia-phong.wav": "998604b21a6195914371633aa3328f111458bf86538483b176fec550f84f36cf",
    "src/vieneu_reader/speech/voxcpm/voices/ha-vy.wav": "0753e13c4f59b59fa3317f2afc7de9d9f99dbbaea34f5b6fa8c6e10c3cd39a47",
    "src/vieneu_reader/speech/voxcpm/voices/hoai-thuong.wav": "88b2e0a7c0210d7a5f058bd3c62c9d251b52f5238c3e1425560275bfbd178224",
    "src/vieneu_reader/speech/voxcpm/voices/hoang-nam.wav": "24ac4607a30b86b86a569170e42728ea696d51cbbc4406604004bde04fb579ff",
    "src/vieneu_reader/speech/voxcpm/voices/khai-minh.wav": "70c837820076fc07d80d678ea8808b2fa01e84660122aedcfdb49231d4b67f4d",
    "src/vieneu_reader/speech/voxcpm/voices/minh-khoi.wav": "50f7f7ef9956328c203f49d445eecabab576295abec3d634fbb666c6a2b956a0",
    "src/vieneu_reader/speech/voxcpm/voices/ngoc-tram.wav": "4b6d3c0512f10da612784d8f10a6e2f1959a48712a41450d39a46deba688e924",
    "src/vieneu_reader/speech/voxcpm/voices/ong-khang.wav": "f2b4aa979af52dcb4ce4204feeca3e31f210852591edcd3a81643bac86cee980",
    "src/vieneu_reader/speech/voxcpm/voices/tan-loc.wav": "4b070c310e67f2e24706b077f9bc0c629e5eac14ca886a74e51b88694c4a78d3",
    "src/vieneu_reader/speech/voxcpm/voices/thanh-van.wav": "503ceab2224be4394f6984a9864b7ca9d13c2059d791ac73def5ba0b8c054caf",
    "src/vieneu_reader/speech/voxcpm/voices/thu-ha.wav": "0ffe2f3364ebdd60954382595480957436a39ffa1793621413a8194eb2c95edf",
}
FORBIDDEN_BUNDLE_NAMES = {
    "QtVirtualKeyboard",
    "QtVirtualKeyboardQml",
    "libqtvirtualkeyboardplugin.dylib",
}
LEGAL_PAYLOAD = {
    "BINARY_DISTRIBUTION.md",
    "LICENSE",
    "NOTICE.md",
    "THIRD_PARTY_INVENTORY.md",
    "THIRD_PARTY_LICENSES.txt",
    "THIRD_PARTY_MANIFEST.json",
    "THIRD_PARTY_NOTICES.md",
}
FORBIDDEN_MODEL_NAMES = {
    "moss_audio_tokenizer_decode_full.onnx",
    "vieneu_prefill.onnx",
    "vieneu_decode_step.onnx",
    "vieneu_acoustic_cached.onnx",
    "vieneu_backbone_shared.data",
    "vieneu_v3_heads.npz",
}
PERSONAL_PATH = re.compile(r"/(?:Users|var/folders)/")
EMAIL = re.compile(
    r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@"
    r"[A-Za-z][A-Za-z0-9.-]*\.[A-Za-z]{2,}(?![A-Za-z0-9])"
)
SECRET = re.compile(r"(?:AKIA[0-9A-Z]{16}|hf_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,})")
SOURCE_LICENSE = "PolyForm-Noncommercial-1.0.0"
OFFICIAL_LICENSE_SHA256 = (
    "c0ea4a896d2c8c394b29f9427589996db826cd501c512279ff0ed3ef48fabbe5"
)
PROVENANCE_ID = "READEASE-THU-AM-NC-2026-01"
REQUIRED_NOTICE = (
    "Required Notice: Copyright © 2026 Lê Khoa. "
    "ReadEase — Thư Âm original scaffold. "
    "Provenance ID READEASE-THU-AM-NC-2026-01. "
    "Noncommercial use only under PolyForm Noncommercial 1.0.0."
)


def _digest(path: Path) -> str:
    result = sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def _load_manifest(root: Path) -> dict[str, object]:
    path = root / "scripts" / MANIFEST_NAME
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("schema_version") != 1:
        raise RuntimeError("unsupported public-source manifest")
    for key in ("root_files", "directories", "excluded_names", "excluded_suffixes"):
        values = payload.get(key)
        if not isinstance(values, list) or not all(isinstance(item, str) for item in values):
            raise RuntimeError(f"invalid public-source manifest field: {key}")
    return payload


def _excluded(path: Path, manifest: dict[str, object]) -> bool:
    excluded_names = set(manifest["excluded_names"])
    excluded_suffixes = set(manifest["excluded_suffixes"])
    return any(
        part in excluded_names or Path(part).suffix in excluded_suffixes
        for part in path.parts
    )


def _tracked_files(root: Path) -> list[Path] | None:
    """Exactly what this repository publishes, asked of git rather than guessed.

    The manifest allowlist was written for a clean source export that no
    longer exists (`export-public-source.py` went with the Qt lane). In a
    worktree the honest answer is `git ls-files`: it is the set a push makes
    public, it needs no maintenance when a directory is added, and it leaves
    out build output that happens to sit in the tree - which an allowlist
    naming `app` would otherwise scan, reporting the frozen sidecar's own
    dist-info as findings.
    """

    completed = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z"],
        check=False,
        capture_output=True,
    )
    if completed.returncode != 0:
        return None
    names = completed.stdout.decode("utf-8").split("\0")
    return [root / name for name in names if name]


def _public_files(
    root: Path,
    manifest: dict[str, object],
    errors: list[str],
) -> tuple[Path, ...]:
    paths: set[Path] = set()
    for name in manifest["root_files"]:
        path = root / name
        if path.is_file():
            paths.add(path)
        else:
            errors.append(f"missing public source file: {name}")
    for name in manifest["directories"]:
        directory = root / name
        if not directory.is_dir():
            errors.append(f"missing public source directory: {name}")
            continue
        paths.update(
            path
            for path in directory.rglob("*")
            if path.is_file() and not _excluded(path.relative_to(root), manifest)
        )
    return tuple(sorted(paths, key=str))


def _is_git_worktree(root: Path) -> bool:
    completed = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--show-toplevel"],
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        return False
    try:
        return Path(completed.stdout.strip()).resolve() == root.resolve()
    except OSError:
        return False


def _audit_source(root: Path, errors: list[str]) -> tuple[int, str]:
    # A worktree publishes what git tracks; a downloaded source tree has no
    # git, and then the manifest allowlist is the only description of the
    # surface there is. The manifest is read only when it is needed, so a
    # tree without one is still auditable through git.
    manifest: dict[str, object] = {"excluded_names": [], "excluded_suffixes": []}
    public_files = _tracked_files(root)
    if public_files is None:
        try:
            manifest = _load_manifest(root)
        except (OSError, RuntimeError, ValueError, json.JSONDecodeError) as error:
            errors.append(f"public-source manifest error: {error}")
            return 0, "unknown"
        public_files = _public_files(root, manifest, errors)
    try:
        with (root / "pyproject.toml").open("rb") as source:
            project_license = tomllib.load(source)["project"]["license"]
        license_text = (root / "LICENSE").read_text(encoding="utf-8")
        notice_text = (root / "NOTICE.md").read_text(encoding="utf-8")
        provenance_source_path = (
            root / "src" / "vieneu_reader" / "provenance.py"
        )
        provenance_tree = ast.parse(
            provenance_source_path.read_text(encoding="utf-8"),
            filename=str(provenance_source_path),
        )
        provenance_constants: dict[str, object] = {}
        for node in provenance_tree.body:
            if not isinstance(node, ast.Assign) or len(node.targets) != 1:
                continue
            target = node.targets[0]
            if isinstance(target, ast.Name):
                try:
                    provenance_constants[target.id] = ast.literal_eval(node.value)
                except (ValueError, TypeError):
                    continue
        if project_license != SOURCE_LICENSE:
            errors.append(f"unexpected first-party source license: {project_license}")
        if "PolyForm Noncommercial License 1.0.0" not in license_text:
            errors.append("root LICENSE is not PolyForm Noncommercial 1.0.0")
        if _digest(root / "LICENSE") != OFFICIAL_LICENSE_SHA256:
            errors.append("root LICENSE does not match the official PolyForm license digest")
        if REQUIRED_NOTICE not in notice_text:
            errors.append("NOTICE.md is missing the required provenance notice")
        expected_constants = {
            "PROVENANCE_SCHEMA_VERSION": 1,
            "PROVENANCE_ID": PROVENANCE_ID,
            "LICENSE_ID": SOURCE_LICENSE,
            "REQUIRED_NOTICE": REQUIRED_NOTICE,
        }
        for name, expected in expected_constants.items():
            if provenance_constants.get(name) != expected:
                errors.append(f"source provenance constant is invalid: {name}")
    except (KeyError, OSError, SyntaxError, tomllib.TOMLDecodeError) as error:
        errors.append(f"first-party license audit failed: {error}")
    history = "requires-clean-squash" if _is_git_worktree(root) else "clean-export"
    if history == "clean-export":
        public_set = set(public_files)
        unexpected: list[Path] = []
        for path in root.rglob("*"):
            relative = path.relative_to(root)
            if path.is_file() and path not in public_set and not _excluded(relative, manifest):
                unexpected.append(relative)
        if unexpected:
            examples = ", ".join(str(path) for path in unexpected[:12])
            errors.append(
                "unexpected clean-export artifact"
                f" count={len(unexpected)} examples={examples}"
            )
    checked = 0
    for path in public_files:
        checked += 1
        relative = path.relative_to(root)
        pinned = PUBLIC_MODEL_ASSETS.get(relative.as_posix())
        if pinned is not None:
            if sha256(path.read_bytes()).hexdigest() != pinned:
                errors.append(f"public model asset does not match its pin: {relative}")
        elif path.name == ".env" or path.suffix.casefold() in FORBIDDEN_SUFFIXES:
            errors.append(f"forbidden public artifact: {relative}")
        if path.stat().st_size > 10 * 1024 * 1024:
            errors.append(f"public blob exceeds 10 MiB: {relative}")
        if path.stat().st_size > 2 * 1024 * 1024 and path.suffix.casefold() not in {
            ".icns",
            ".png",
        }:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeError, OSError):
            continue
        if PERSONAL_PATH.search(text):
            errors.append(f"personal absolute path: {relative}")
        if EMAIL.search(text):
            errors.append(f"email in public export: {relative}")
        if SECRET.search(text):
            errors.append(f"credential-like value: {relative}")
    return checked, history


def _audit_bundle(
    bundle: Path,
    source_root: Path,
    errors: list[str],
) -> str:
    if not bundle.is_dir():
        errors.append(f"bundle does not exist: {bundle}")
        return "missing"
    paths = tuple(path for path in bundle.rglob("*") if path.is_file())
    names = {path.name for path in paths}
    for forbidden in FORBIDDEN_BUNDLE_NAMES | FORBIDDEN_MODEL_NAMES:
        if forbidden in names:
            errors.append(f"forbidden bundle artifact: {forbidden}")
    if any("mupdf" in str(path).casefold() for path in paths):
        errors.append("bundle contains MuPDF")
    for qt in ("QtPdf", "PySide6", "libshiboken"):
        if any(qt in str(path) for path in paths):
            errors.append(f"bundle carries Qt-era artifact: {qt}")

    legal = bundle / "Contents" / "Resources" / "Legal"
    if not legal.is_dir() or {path.name for path in legal.iterdir()} != LEGAL_PAYLOAD:
        errors.append("bundle legal payload is missing or has unexpected files")
        return "unknown"
    manifest = json.loads(
        (legal / "THIRD_PARTY_MANIFEST.json").read_text(encoding="utf-8")
    )
    if manifest.get("schema_version") != 2:
        errors.append("bundle manifest is not schema 2")
    if manifest.get("source_license") != SOURCE_LICENSE:
        errors.append("bundle manifest has the wrong first-party source license")
    for lock, key in (("uv.lock", "uv_lock_sha256"), ("app/src-tauri/Cargo.lock", "cargo_lock_sha256")):
        if manifest.get(key) != _digest(source_root / lock):
            errors.append(f"bundle manifest is not bound to this tree's {lock}")
    if _digest(legal / "LICENSE") != _digest(source_root / "LICENSE"):
        errors.append("bundle first-party LICENSE does not match the source")
    if _digest(legal / "NOTICE.md") != _digest(source_root / "NOTICE.md"):
        errors.append("bundle NOTICE.md does not match the source")
    if REQUIRED_NOTICE not in (legal / "NOTICE.md").read_text(encoding="utf-8"):
        errors.append("bundle legal payload is missing the required notice")

    provenance_path = (
        bundle
        / "Contents"
        / "Resources"
        / "Provenance"
        / "READEASE_PROVENANCE.json"
    )
    plist_path = bundle / "Contents" / "Info.plist"
    try:
        provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
        with plist_path.open("rb") as handle:
            plist = plistlib.load(handle)
        expected = {
            "schema_version": 1,
            "product": "ReadEase — Thư Âm",
            "provenance_id": PROVENANCE_ID,
            "license_id": SOURCE_LICENSE,
            "required_notice": REQUIRED_NOTICE,
            "scope": "first-party-software-and-scaffold",
            "tracking": False,
        }
        if provenance != expected:
            errors.append("bundle provenance resource is missing or noncanonical")
        if plist.get("ReadEaseProvenanceID") != PROVENANCE_ID:
            errors.append("Info.plist provenance ID does not match the source")
        if plist.get("ReadEaseLicenseIdentifier") != SOURCE_LICENSE:
            errors.append("Info.plist license identifier does not match the source")
        if plist.get("ReadEaseRequiredNotice") != REQUIRED_NOTICE:
            errors.append("Info.plist required notice does not match the source")
        if plist.get("ReadEaseProvenanceTracking") is not False:
            errors.append("Info.plist must declare non-tracking provenance")
    except (OSError, ValueError, json.JSONDecodeError, plistlib.InvalidFileException) as error:
        errors.append(f"bundle provenance audit failed: {error}")
    completed = subprocess.run(
        ["codesign", "-dv", "--verbose=4", str(bundle)],
        check=False,
        capture_output=True,
        text=True,
    )
    signature = completed.stderr + completed.stdout
    return "adhoc" if "Signature=adhoc" in signature else "developer-id-or-unknown"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--source-root", type=Path, default=ROOT)
    parser.add_argument("--bundle", type=Path)
    parser.add_argument("--require-distribution-signing", action="store_true")
    arguments = parser.parse_args()

    errors: list[str] = []
    source_root = arguments.source_root.expanduser().resolve()
    checked, history = _audit_source(source_root, errors)
    signing = "not-checked"
    if arguments.bundle is not None:
        signing = _audit_bundle(arguments.bundle, source_root, errors)
    if arguments.require_distribution_signing and signing != "developer-id-or-unknown":
        errors.append("Developer ID signing is required for public binary distribution")

    if errors:
        for error in errors:
            print(f"PUBLIC_RELEASE_AUDIT RED {error}", file=sys.stderr)
        return 1
    print(
        "PUBLIC_RELEASE_AUDIT PASS "
        f"files={checked} history={history} signing={signing}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
