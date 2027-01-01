#!/usr/bin/env python3
"""Write voxcpm-server/Legal/: the licence of everything frozen into the runtime.

    <runtime build python> scripts/package-voxcpm-legal.py <pyinstaller work folder> <Legal folder>

Run by scripts/build-voxcpm-runtime.sh with the Python that froze the runtime:
the licences are read from that environment's own packages, chosen by the
PyInstaller TOC, with the same rules as the app's payload
(scripts/package-license-payload.py). A component without a text stops the build.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _payload():
    spec = importlib.util.spec_from_file_location("license_payload", ROOT / "scripts" / "package-license-payload.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def write_legal(work: Path, output: Path) -> int:
    payload = _payload()
    runtime = [c for c in payload.other_components() if c["name"] in {"CPython", "PyInstaller bootloader", "PyInstaller"}]
    if not any(c["name"] == "CPython" for c in runtime):
        raise payload.PayloadError("no licence for CPython")
    components = runtime + payload.engine_components(work)
    if not any(c["name"] == "mlx" for c in components):
        raise payload.PayloadError("mlx is not among the frozen packages: wrong work folder?")
    output.mkdir(parents=True, exist_ok=False)
    by_digest: dict[str, tuple[Path, list[str]]] = {}
    for component in components:
        if not component["receipts"]:
            raise payload.PayloadError(f"no licence receipt for component: {component['name']}")
        holder = component.get("copyright")
        label = f"{component['name']} {component['version']}" + (f" (Copyright {holder})" if holder else "")
        for receipt in component["receipts"]:
            by_digest.setdefault(payload._digest(receipt), (receipt, []))[1].append(label)
    sections = [
        f"===== {path.name} | sha256:{digest} =====\nApplies to: {'; '.join(sorted(set(users)))}\n\n{payload._readable(path)}"
        for digest, (path, users) in sorted(by_digest.items(), key=lambda item: (item[1][0].name.casefold(), item[0]))
    ]
    (output / "THIRD_PARTY_LICENSES.txt").write_text("\n\n".join(sections) + "\n", encoding="utf-8")
    rows = ["# voxcpm-server: third-party inventory", "",
            "| Component | Version | Licence | Source |", "| --- | ---: | --- | --- |"]
    rows += [f"| {c['name']} | {c['version']} | {c['license']} | <{c['source']}> |" for c in components]
    (output / "THIRD_PARTY_INVENTORY.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    return len(components)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    print(f"VOXCPM_LEGAL PASS components={write_legal(Path(sys.argv[1]), Path(sys.argv[2]))}")
