"""The engine never lets onnxruntime phone home.

PRIVACY.md promises no telemetry, but onnxruntime ships its own: importing it
starts a background worker that sends usage events, and at interpreter exit
that worker can race the shutdown and abort the process. The switch is an
environment variable read at import time, so the package sets it before any
module can import onnxruntime.

Each check runs in a fresh interpreter (the variable is read once per
process) and never makes a network request: onnxruntime is imported only
after the variable is confirmed on.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _run(code: str, **env: str) -> subprocess.CompletedProcess[str]:
    environment = {k: v for k, v in os.environ.items() if k != "ORT_DISABLE_TELEMETRY"}
    environment["PYTHONPATH"] = str(ROOT / "src")
    environment.update(env)
    return subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        env=environment,
        timeout=60,
        check=False,
    )


class OnnxRuntimeTelemetryOffTests(unittest.TestCase):
    def test_importing_the_package_turns_the_switch_on(self) -> None:
        run = _run("import os, vieneu_reader; print(os.environ.get('ORT_DISABLE_TELEMETRY'))")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stdout.strip(), "1")

    def test_a_value_the_person_set_is_not_overwritten(self) -> None:
        run = _run(
            "import os, vieneu_reader; print(os.environ.get('ORT_DISABLE_TELEMETRY'))",
            ORT_DISABLE_TELEMETRY="0",
        )
        self.assertEqual(run.stdout.strip(), "0")

    def test_onnxruntime_starts_no_telemetry_worker_after_the_package(self) -> None:
        code = """
import os, subprocess, sys
import vieneu_reader
if os.environ.get("ORT_DISABLE_TELEMETRY") != "1":
    print("SWITCH-OFF"); raise SystemExit(0)
def threads():
    out = subprocess.run(["ps", "-M", "-p", str(os.getpid())], capture_output=True, text=True).stdout
    return max(len(out.strip().splitlines()) - 1, 1)
before = threads()
import onnxruntime
print("OK", before, threads())
"""
        run = _run(code)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertNotIn("SWITCH-OFF", run.stdout)
        if run.stdout.startswith("OK") and sys.platform == "darwin":
            _, before, after = run.stdout.split()
            self.assertLessEqual(int(after), int(before), "importing onnxruntime grew the thread count")

    def test_the_engine_entry_imports_the_package_before_anything_else(self) -> None:
        source = (ROOT / "scripts" / "engine_entry.py").read_text()
        imports = re.findall(r"^(?:from|import)\s+(\S+)", source, re.MULTILINE)
        self.assertTrue(imports and imports[0].split(".")[0] == "vieneu_reader", imports)
        self.assertNotIn("onnxruntime", imports)


if __name__ == "__main__":
    unittest.main()
