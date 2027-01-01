---
id: readease-logic-privacy
type: logic
product: readease
title: "ReadEase — Privacy switches (logic)"
status: active
updated: 2026-11-14
summary: "The engine switches off onnxruntime's built-in usage reporting before any module can import it, so the no-telemetry promise holds."
tags: [area/security, stack/python, surface/macos]
reqPrefix: RE-PRIVACY
relations:
  implements: [readease:src/vieneu_reader/__init__.py, readease:scripts/engine_entry.py]
---
# ReadEase — Privacy switches

## Purpose

Keep the promise in `PRIVACY.md` (no telemetry) true for the libraries the engine loads, not only for ReadEase's own code.

## Rules

| REQ-ID | Rule | Status | Evidence |
|---|---|---|---|
| RE-PRIVACY-001 | The engine sets `ORT_DISABLE_TELEMETRY=1` (a value already set is kept) before any module can import onnxruntime: the package does it on import and the engine entry imports the package first. | live | [001](#evidence) |

## Evidence

- **001**: `tests/test_privacy_telemetry.py` (`test_importing_the_package_turns_the_switch_on`, `test_a_value_the_person_set_is_not_overwritten`, `test_onnxruntime_starts_no_telemetry_worker_after_the_package`, `test_the_engine_entry_imports_the_package_before_anything_else`)
