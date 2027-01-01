---
id: readease-decisions
type: decision
product: readease
title: "ReadEase — Decisions"
status: active
updated: 2027-01-02
summary: "Append-only record of why ReadEase is built as it is: noncommercial licence, Tauri shell over a Python engine, own-key paid voices, signing, on-device voices and memory, bundle id, audio export, pronunciations and the default voice."
tags: [area/voice, area/audio, area/release, area/signing, stack/tauri, stack/python, surface/macos]
---
# ReadEase — Decisions (append-only, newest first)

Entries before 2026-10-10 are reconstructed from commits, the CHANGELOG and docs in this repo; each cites its source.

## 2027-01-02 · VoxCPM2 runtime 2 is published and pinned
- **Context**: the download of 2026-11-14 had an empty pin, so nobody could fetch the runtime.
- **Decision (owner, "Đăng gói lên GitHub")**: runtime 2 is public as the prerelease `voxcpm-runtime-2`, signed with the
  Developer ID and notarized; the app pins its address, SHA-256 and sizes. It leaves out soundfile and sounddevice, so it
  carries no LGPL library, and is built with the macOS 15 MLX wheels from a hash-locked requirements file.
- **AI default, not owner-confirmed**: the wording of the first-open message ("Lần đầu có thể mất đến một phút").
- **Evidence**: a download into an empty data folder listed 14 voices and all 14 spoke; cancel and Remove left nothing
  behind; the archive fetched back from GitHub matched the pin. Not tested on a 16 GB Mac or on macOS 15. REQ RE-VOICE-023.
- **Reversal**: empty the pin; a new entry here. Never replace the file under a published tag: publish the next version.

## 2027-01-01 · VoxCPM2 ships with all fourteen voices of the owner's installed build
- **Context**: with numbers now spelled out before the runtime (RE-VOICE-018), Ông Khang, Bảo Lâm, Thu Hà, Hạ Vy and
  Tấn Lộc each read one short story and four sentences with numbers ("Chương 04", dates, times, prices, "2,5 cm").
- **Decision (owner, 2027-01-01)**: keep those five, and ship every VoxCPM2 voice of the installed build
  (0.1.29+cb2f485): the fourteen clips here are byte-identical to it. Whoever downloads the VoxCPM2 model gets all
  fourteen with it, with no separate voice download (RE-VOICE-016).
- **Known limits**: a Whisper transcript of the samples found no Chinese, but flagged a garbled "2027" (Bảo Lâm) and a few
  tone slips in the other voices; these are not fixed.
- **Reversal**: drop a voice from `voices.py`; a new entry here.

## 2026-12-05 · Two VoxCPM2 voices redesigned: Minh Khôi and Bảo Lâm
- **Context**: the owner heard glitches and an uneven level in Minh Khôi; measured on an 8-sentence cloned read, the old
  clips gave 17.2 (Minh Khôi) and 4.8 (Bảo Lâm) clicks per minute.
- **Decision (owner, by listening 2026-12-05)**: new clips designed the 13/11 way (English instruct, `cfg_value` 2.0,
  a seed whose clip has no clicks, pitch in range and a low noise floor), 0 clicks/min on the same read; gains re-measured
  against the old clips' cloned level (Minh Khôi 5.4 → 3.4 dB, Bảo Lâm 4.4 → 3.7 dB). Hoàng Nam, Khải Minh, Hà Vy and
  Hoài Thương keep their old clips: the owner preferred them.
- **Evidence**: `src/vieneu_reader/speech/voxcpm/voices/{minh-khoi,bao-lam}.wav`, `voices.py`; pins in
  `scripts/audit-public-release.py`. The voice digest changes, so cached audio of these two voices is re-made.
- **Reversal**: restore the two clips and gains from git; a new entry here.

## 2026-11-15 · Full Disk Access: a native drag helper beside System Settings
- **Context**: the pane lists apps by drag, and showing ReadEase in Finder leaves the person to arrange two windows.
- **Decision**: a non-activating floating AppKit panel (`native/macos/AccessHelper.m`, system frameworks only) beside
  the Settings window, found through the window list by the Settings process (bundle id) and window bounds, never a
  title (that needs Screen Recording). It drags the bundle's file URL. A tracked-window timer follows Settings and
  closes the panel when it closes; a 3-minute limit bounds it. Chosen over a second Tauri window (new capability) and the
  PermissionFlow plugin (new dependency). `show_access_helper` also takes the close label, so every string has its twin.
  Outside a bundle it returns false and the Finder reveal remains. Placement maths is a pure C function tested from Rust.
- **Evidence**: `app/src-tauri/src/access_helper.rs` tests; the `.m` compiles with `-Wall` without warnings.
- **Reversal**: remove the helper; the Finder reveal alone is the earlier flow. A new entry here.

## 2026-11-15 · Full Disk Access: a read that works is a grant; Relaunch is a quiet fallback
- **Context**: whether macOS 27 applies Full Disk Access to the running app or only after a restart was not known, and
  could not be tested without a real grant. The first flow forced a relaunch after every grant.
- **Decision**: both behaviours work without a test. A successful shelf read after a refusal shows the normal sheet
  with "Đã cấp quyền." and no relaunch. While still refused after Open Settings, the window leaving and coming back,
  the row adds a secondary **Khởi động lại**. The reopen note is set when Settings opens (so macOS's own Quit & Reopen
  also brings the sheet back), cleared on a grant, on a refused relaunch, and on a close while not refused. A reading
  in progress (the shell's `reading_busy`) makes the first press ask and the second go ahead, in the row itself, because
  a native confirm needs a new dialog permission. While an export runs (the shell's `export_busy`) Relaunch waits with
  "Đang xuất file. Khởi động lại khi xong.": Tauri's restart request stays set after the export check holds the app open,
  so the next ordinary quit would relaunch. The drag helper closes only when System Settings quits; a minimised window or
  one on another Space keeps it. Accepted: a sheet closed while still refused keeps the reopen note, so returning to the
  library within 10 minutes opens it once more.
  The long refusal sentence (`apple.error.not_permitted`) is the row line's hover text.
- **Evidence**: `app/tests/appleBooksAccess.test.ts`; dev mock `?apple=denied` in light and dark.
- **Reversal**: a new entry here.

## 2026-11-14 · Correction: every local voice loads onnxruntime, and whole means the engine says so
- **Context**: the entry below says onnxruntime is imported for the English voices. VieNeu, Kokoro and the English
  fallback all load it, when a voice is loaded rather than at engine start, so the switch covers all of them.
  Separately, the voice library judged a VieNeu build whole by a byte share, which marked a cut-off build as on this Mac
  and could read a whole Standard build as unfinished.
- **Decision**: `model.status` carries `whole` (per build: its model files, the shared codec and its ready marker, the
  checks `is_model_ready` runs), and the app uses it; the byte share stays only as the fallback for an older engine.
- **Evidence**: `tests/speech/test_precision.py` (`WholeBuildTests`), `app/tests/voiceLibrary.test.ts` ("whole: ...").
- **Reversal**: a new entry here.

## 2026-11-14 · onnxruntime's own telemetry is switched off in every engine process
- **Context**: `PRIVACY.md` says ReadEase sends no telemetry, but the engine imports onnxruntime (English voices), and
  onnxruntime 1.29 starts its own usage reporting at import (the process goes from 1 to 3 threads). Crash reports show
  that worker racing interpreter shutdown and aborting the process (exit 134). Whether an event left the Mac was
  inferred from stack traces, not from traffic.
- **Decision**: `src/vieneu_reader/__init__.py` sets `ORT_DISABLE_TELEMETRY=1` (a value already set wins) before any
  module can import onnxruntime; the engine entry imports the package first. Owner approved a short honest release note.
- **Evidence**: `tests/test_privacy_telemetry.py`; REQ RE-PRIVACY-001.
- **Reversal**: a new entry here; the promise in `PRIVACY.md` would have to change with it.

## 2026-11-14 · The earlier build is put back only when the app runs and that build is whole
- **Context**: the entry below says a cancelled or failed download puts the earlier build back. That holds only while the
  app keeps running (what it remembers is not saved) and only when the earlier build is whole on disk. Otherwise the
  engine stays on the build that was being fetched, and "the build in use is unchanged" would be false.
- **Decision (AI default, not owner-confirmed)**: both conditions are the rule. A status that cannot be read counts as
  not whole: nothing is set back and the engine is not restarted. On that path the note says the download was cancelled
  (or failed) and asks the person to choose a build in the voice library; after a set-back the plain note stays.
  Quitting during the download keeps the chosen build until the person chooses again.
- **Evidence**: `app/tests/modelRemoval.test.ts`; REQ RE-VOICE-021.
- **Reversal**: a new entry here.

## 2026-11-14 · A cancelled VieNeu download puts the earlier build back
- **Context**: starting a download of the other VieNeu build sets the precision to it and restarts the engine. Cancelled
  or failed, the Mac stayed configured for a build that was not here: VieNeu could not read after a relaunch until the
  person switched back. The VoxCPM2 row with whole weights said "Tải chưa xong · 3,2 GB đã về máy" while 85.7 MB was
  all that was left.
- **Decision (AI default, not owner-confirmed)**: the download remembers the precision in use when it switched builds;
  cancel or failure sets it back and restarts the engine (one function taking its engine calls as parameters, so each
  outcome has a test), success does nothing more, and a failed restore says so. The VoxCPM2 row with whole weights reads
  "Còn {size}" from `download_bytes`. Only a whole VieNeu build counts as "VieNeu was here" for the quick picker.
- **Evidence**: `app/tests/modelRemoval.test.ts`, `app/tests/voiceLibrary.test.ts`; REQ RE-VOICE-019, RE-VOICE-021.
- **Reversal**: a new entry here.

## 2026-11-14 · The VoxCPM2 row follows the runtime download
- **Context**: the engine now reports `runtime_download`, `runtime_current` and a `download_bytes` that adds the runtime
  archive. The row used to read whole weights as ready and offered Download only on a Mac that already had the runtime.
- **Decision (AI default, not owner-confirmed)**: the row offers Download (Resume when bytes are on disk) whenever the
  weights are missing, or a pinned runtime is missing or not the pinned one; it is ready only when the weights are whole
  and the runtime is usable. `runtime_download` alone is not read as "missing": it stays true once the runtime is here.
  With no pin (none ships today) a Mac without a runtime keeps the not-available copy. No string states the download
  size: the row reads it from the status, and the weights phase's progress sentence is shown without the size the
  engine words it with.
- **Evidence**: `app/tests/readingSources.test.ts`, `app/tests/voiceLibrary.test.ts`; REQ RE-VOICE-017, RE-VOICE-019,
  RE-VOICE-023.
- **Reversal**: a new entry here.

## 2026-11-14 · Voice library fixes after review: one accent, stored ids kept, a rollback, the translator asks
- **Context**: an independent review of the one voice library found that removing a library dropped its stored
  quick-picker ids, that a failed switch before removing the VieNeu build in use was not rolled back, and that the
  translator was removed with no confirm.
- **Decision**: featured voices are added from the model status (a library's engine going from not ready to ready),
  and no stored id is dropped; the switch needs a spare build whole by its bytes (`model.status` marks only the
  configured build ready, so half the download size counts as whole: the status counts only the ONNX folder, and a whole Highest build measured 76% of its 625 MB download) and, when any step fails, the precision
  is set back, the engine restarted and nothing removed; the translator gets the same confirm. Row Download and
  Resume are neutral so a screen keeps one accent (this overrides the spec's "primary" row button).
- **Evidence**: `app/tests/voiceLibrary.test.ts`, `app/tests/modelRemoval.test.ts`; REQ RE-VOICE-019 to RE-VOICE-021,
  RE-PLAY-031.
- **Reversal**: a new entry here.

## 2026-11-14 · The VoxCPM2 runtime is downloaded as one pinned archive
- **Context**: the runtime (about 420 MB, 87 MB as `tar.xz`) was hand-installed only, so the voices could not ship; the
  owner picked a separate prerelease tag on the public repo, signed and notarized.
- **Decision (owner forms 1 and 4)**: each app version pins exactly one runtime (version, SHA-256, sizes in
  `speech/voxcpm/runtime.py`); the engine fetches it with the weights as one job, unpacks it under the tar `data` filter
  with its own checks, runs `--version`, swaps it in and writes `ready.json` last. A hand-installed runtime has no marker
  and counts as absent once a pin exists. The ready line reports the version and the engine refuses another; the
  cache identity ends `+rt-{version}` with a pin and `+rt-none` without one, so a hand-installed runtime's audio is never
  replayed as the pinned runtime's; the first published runtime is version "2" because "1" keyed audio made by a
  hand-installed runtime during development. The runtime server sends replies on a private copy of fd 1 and joins every
  segment of a sentence. **Nothing is published or pinned yet**: the pin ships empty, so nothing is fetched and the
  hand-installed runtime keeps working until the owner signs, uploads and pins a build.
- **Evidence**: `tests/speech/test_voxcpm_runtime.py`, `tests/native/test_voxcpm_server.py`; REQ RE-VOICE-023.
- **Reversal**: empty the pin; a new entry here.

## 2026-11-14 · One voice library, and Remove always asks
- **Context**: Voices & models had a block per language with a row per model; the owner asked why one cannot see every
  voice library and its size in one place, and what happens to voices in use when a library is removed.
- **Decision (AI defaults except the quick-picker pairs, which the owner chose)**: one list of four rows with the total
  in its heading; every Remove opens a confirm that names the voices in use; the VieNeu build in use is removed only
  after the other, whole build has taken over; after a removal the voice falls back to a local voice, never a paid one;
  a library's featured pair joins the quick picker once when it arrives.
- **Evidence**: `app/tests/voiceLibrary.test.ts`, `app/tests/voiceShortlist.test.ts`; REQ RE-VOICE-019 to RE-VOICE-022.
- **Reversal**: a new entry here; the pairs are one table (`FEATURED` in `app/src/ui/voiceShortlist.ts`).

## 2026-11-14 · VoxCPM2 number readings for phones, amounts, ranges and speller failure
- **Decision (AI defaults, not owner-confirmed)**: a speller failure is logged on stderr and every digit read digit by digit, never sent raw; a phone number is 2-4-digit groups led by "0" with 9-11 digits in all; spaced thousands need two or more groups of three and no "+" in front ("2 500" stays two numbers); a hyphen or en dash between numbers or clocks is "đến"/"to", except after a letter ("Q1-2025") or in a falling pair ("2-1"), which keep it; an English ISO date reads "November fourteenth twenty twenty-six". Evidence: `tests/speech/test_voxcpm_numbers.py`; REQ RE-VOICE-018. Reversal: a new entry here.

## 2026-11-14 · VoxCPM2 numbers are spelled before its runtime, with sea_g2p declared
- **Context**: the VoxCPM2 runtime has no text normaliser and no language parameter, and the reader hands it digits as
  written; the owner heard "04" read in Chinese. VieNeu spells numbers through sea_g2p (inside the vieneu package), Kokoro
  through `speech/english/numbers.py`; spelling in `speakable_text` would change every voice, the price estimate and
  subtitle pairing.
- **Decision**: the VoxCPM2 engine spells only number spans, per sentence, just before the runtime
  (`speech/voxcpm/numbers.py`); the sentence's language is read off the sentence with the reading's language as the
  fallback. **Owner**: `sea-g2p==0.9.1` (the version vieneu already brings) is declared in `pyproject.toml` because the
  engine now imports it directly. **AI defaults, not owner-confirmed**: "04" drops its zero, "007" and runs of 8+ digits
  are read digit by digit, a bare "3/4" is a fraction and "14/11" a date, "7:30" keeps sea_g2p's "phút", and "$3.50" is
  "three dollars fifty".
- **Evidence**: `tests/speech/test_voxcpm_numbers.py`; REQ RE-VOICE-018. Not yet heard by the owner on the real voice.
- **Reversal**: drop the `spoken_text` call in `VoxcpmSpeechEngine.stream` and bump `ENGINE_VERSION`; a new entry here.

## 2026-11-14 · The VoxCPM2 runtime is released when idle, even for the saved voice
- **Context**: since 08/10 the saved voice's model is never released when idle, so the next reading starts at once. The
  Vietnamese and English models together hold ~1.7 GB; the VoxCPM2 runtime holds about 7 GB. A reader who saved a VoxCPM2
  voice kept those 7 GB for as long as the app ran, though the engine's own docstring promised they go when idle.
- **Decision (AI default, not owner-confirmed)**: `_release_idle_models` keeps its saved-voice exemption for the other
  local models and drops it for VoxCPM2: after 300 s with no VoxCPM2 sentence the runtime stops, and the next sentence
  starts it again (about 2 s).
- **Evidence**: `tests/headless/test_server_voxcpm.py` (`test_a_saved_voxcpm_voice_is_released_when_idle`,
  `test_a_saved_english_voice_is_still_kept_beside_voxcpm`); REQ RE-VOICE-005.
- **Reversal**: drop the `engine is not self._voxcpm_engine` exception in `headless/server.py`; a new entry here.

## 2026-11-14 · VoxCPM2 is to be downloadable like the other models
- **Context**: the VoxCPM2 voices speak through a separately built runtime that has no download yet, so Voices & models
  offers the weights only on a Mac that already has the runtime (RE-VOICE-017).
- **Decision (owner)**: VoxCPM2 is to be downloadable like the other model options.
- **AI defaults, not owner-confirmed**: until the runtime has a pinned, reviewed download it is not distributed with a
  release, and the Voices & models row keeps its current rule.
- **Evidence**: not built yet; `THIRD_PARTY_NOTICES.md` (runtime not distributed with this release); REQ RE-VOICE-017.
- **Reversal**: a new entry here.

## 2026-11-14 · The fourteen VoxCPM2 voice clips live in the repository, pinned by hash
- **Context**: each VoxCPM2 voice is a short designed reference clip (14 WAV files, about 7.9 MB together, not a
  recording of anyone). Each voice is its clip: the engine cannot speak it without the file.
- **Decision (owner, "Cho vào repo")**: the clips are committed under `src/vieneu_reader/speech/voxcpm/voices/`, each
  pinned by SHA-256 in `scripts/audit-public-release.py` like the chimes; provenance in `THIRD_PARTY_NOTICES.md`.
- **Evidence**: `python3 scripts/audit-public-release.py` (fails on a changed or extra clip);
  `tests/speech/test_voxcpm_engine.py` (`test_fourteen_named_voices_each_with_its_clip`).
- **Reversal**: remove the clips and their pins from `scripts/audit-public-release.py`; a new entry here.

## 2026-11-09 · Preview states become the product's screen IDs
- **Context**: the owner wants information "từ tài liệu từ spec của sản phẩm cho tới thiết kế thật của nó được đồng nhất với nhau". The
  eight preview states already existed; docs described the same screens in prose with no key a machine could check.
- **Decision (owner, "Duyệt, bắt đầu")**: a registry beside the code owns the IDs, docs cite them, the doc index checks both ways. ReadEase is the
  pilot.
- **AI defaults, not owner-confirmed**: the registry moved from TypeScript to JSON so the index can read it without running product code; the
  doc-to-state mapping (Library shelf row and Reader row carry the IDs; other rows show "—" until they have a preview state); an uncited state stays
  a warning (no `stateCoverage: required` yet).
- **Scope of the merge**: registry, driver and seam, plus the eight-recents wording in `docs/product/logic/home.md` and `ux/home.md`, which came in the same cherry-pick. The showcase work on the same branch (English sample book, full shelf, translation pairing, voice shortlist) stays on `codex/jak-playground-handoff-20261025`.
- **Evidence**: `RE-PG-001`, `RE-PG-004`; `doc-graph impact readease:reader/paused`.
- **Reversal**: inline the JSON back into `app/src/dev/playgroundScenarios.ts`; drop `docs/product/contracts/app-states.md`.

## 2026-11-04 · The chapter scope caps paid voices only; a local voice reads on
- **Context**: the owner (04/11): the reading stops partway instead of carrying on into the next chapter. The page
  sent its stored scope with every `read_book` since RE-PLAY-027 (2026-10-20). That scope defaults to "this chapter"
  so a paid voice never runs up a book by accident, and its picker shows only under a paid voice - so a local voice
  stopped at every chapter's end with no control in sight.
- **Decision**: `readingScope(voice, scope)` sends the scope for a paid voice and `null` (the whole book) for a local
  one, in plain and translated book readings alike. The remaining-time label and the estimate follow it.
- **Evidence**: `app/tests/readingCost.test.ts` (failed before the change, passes after); `./scripts/verify.sh`.
- **Reversal**: send `scope` again in `app/src/App.tsx` (`read_book`, `switchVoice`, `readBookTranslated`, estimate).

## 2026-11-04 · The main window opens inside a screen, never larger than one
- **Context**: the owner's ReadEase opened edge to edge and past the screens. The saved frame had grown to
  6912×1996 px: the window-state plugin saves and restores physical pixels, so a frame saved on the 2x MacBook panel
  came back at twice its size on a desk with 1x monitors, and the next save kept the doubled size.
- **Decision**: the plugin still saves the frame, but the main window skips its restore. `window_frame.rs` reads the
  saved frame, converts it to logical points with the scale of the screen it was saved on, and keeps it inside the
  screen holding most of it: a frame that fits stays, one hanging off an edge moves in at its size, one as large as
  the screen's work area (16 pt margin) or larger reopens at 1280×820, capped to 90% of that screen, centred.
- **Evidence**: `cargo test --lib window_frame` (9 tests, including the owner's saved frame); a debug build launched
  three times with the owner's saved file opened at 1280×820 centred on the MacBook (before: 6912×1002 points), and
  quit + relaunch kept that frame.
- **Reversal**: drop `skip_initial_state("main")` and the `window-fit` hook in `app/src-tauri/src/lib.rs`.

## 2026-10-24 · Keep eight Recent items on Read home
- **Context**: Home already renders up to eight Recent items, while its UX and logic documents still said five. The owner chose to keep eight ("Giữ 8 mục Recent nhé").
- **Decision**: Read home shows up to eight items from its merged recent-content list, newest first. Align the Home UX and logic with this existing behavior; the sidebar's five saved-position books and the recents helper's default limit are separate contracts.
- **Evidence**: `app/src/screens/Home.tsx` (`RECENT_LIMIT = 8` and the final slice); local browser observation of eight Recent rows with the existing default mock in Vietnamese/English and light/dark. No runtime change.
- **Reversal**: a different Home limit needs a new product decision, matching UX/logic and UI acceptance; no data migration is required.

## 2026-10-21 · Library translation: by paragraph, a chapter at a time, kept per book
- **Context**: the owner's choices (20/10): bilingual paragraphs, translations saved on this Mac per book, Library after Paste.
- **Decision**: the unit is the paragraph (a block segment and its split pieces) - a 240-character piece ends mid-sentence.
  The host translates (only it can reach Apple's bridge and the bundled server); the engine keeps rows in its own
  `translations.sqlite3` and speaks them. A chapter is translated before it is read and the next one while it plays;
  the page carries on at each chapter's end. Rejected: translating the whole scope first (minutes for a book), and
  driving the continuation from Rust's audio thread (the done event is subtle there; the page already owns it).
- **Evidence**: engine tests (`test_server_book_translation.py`), harness run and render audit cell 21/10.
- **Reversal**: switch the Library source off; delete `translations.sqlite3`.
## 2026-10-21 · Text documents as books, with no new dependency
- **Context**: the owner asked for more readable formats ("như là .md, .doc…").
- **Decision**: TXT, Markdown, HTML and DOCX read with the standard library; DOC, RTF and ODT through macOS's own
  `textutil` (always present, no download) converted to HTML for the same reader. Each format is its own
  `source_format` = suffix. Legacy 8-bit encodings are refused rather than guessed. Open With registration for
  .docx/.doc/.rtf/.odt/.md only.
- **Evidence**: `tests/importers/test_text.py`; probe of macOS-written docx/doc/rtf/odt.
- **Downgrade**: a book imported from one of these formats shows as damaged (removable) on the shelf of an older
  ReadEase - the shelf reads row by row; the other books are unaffected.
- **Reversal**: drop `TEXT_PARSERS` from the service; existing rows stay readable only while the formats stay allowed.
## 2026-10-20 · ReadEase's own translator: Hy-MT2 1.8B on a bundled llama.cpp server
- **Context**: translation needed Apple's packs (macOS 26) or the reader's own Ollama/LM Studio; the owner asked for a
  model ReadEase installs itself.
- **Decision** (owner's choices 20/10): Hy-MT2 1.8B Q4_K_M (Apache-2.0) run by a bundled `llama-server` (llama.cpp, MIT,
  ~21 MB, static, Metal embedded), downloaded on request; default provider **Automatic** = ReadEase once downloaded,
  else Apple. Rejected: MLX in the engine (+~290 MB to the sidecar: a 206 MB metallib plus transformers), OPUS-MT
  (no new dependency but EN→VI mistranslations, e.g. "Reading every day" → "Mỗi ngày trôi qua"), NLLB (CC-BY-NC,
  "not for production").
- **Evidence**: probes 20/10 on the owner's Mac - Hy-MT2 via MLX and via llama.cpp both 0.2-0.4 s a paragraph,
  ~1.4-1.5 GB resident; the bridge end-to-end test against the real server; hardened-runtime signed binary runs Metal.
- **Reversal**: drop the `translator` resource and provider; Automatic resolves to Apple when no model path exists.
## 2026-10-20 · Translate before reading: one setting, a switch per source; Paste first
- **Context**: translation applied only to Read a selection. The owner asked for it app-wide, Paste and Library.
- **Decision** (owner's choices): one translation setting with a switch per source rather than separate settings;
  Paste ships first, Library (bilingual paragraphs, translations saved per book on this Mac) later. A setting saved
  before sources existed reads back Selection-only, so nobody's paste starts translating unasked. A paste is
  translated whole before reading (pieces ≤5,000 characters) rather than streamed piece by piece - simpler cancel and
  history, at the cost of a wait on long text. Export follows what was heard (21/10, RE-PLAY-033).
- **Evidence**: `app/tests/translation.test.ts`, the Rust `pieces` test, harness check of the Paste flow (20/10).
- **Reversal**: drop `sources` from the setting; `translates(settings, "scan")` falls back to `enabled`.
## 2026-10-20 · App icon: flat two-strand wave ring (B4·4), one template for the app family
- **Context**: the glowing wave ring of 22/09 was the odd one out beside SpeakEase and Spotkey (flat colour, one white
  glyph) and blurred at small sizes. The owner asked for a simpler logo that fits several apps.
- **Decision**: B4·4 - two 5-lobe wave strands (white over `blue-b40`) on a flat `blue-b100` squircle; family template:
  flat brand colour, one white glyph, no gradient or glow, legible at 16 px.
- **Evidence**: owner chose among 3 directions, then 8 ring variants, then 8 B4 refinements (20/10), viewed at 88/32/16 px
  and on a dark Dock beside SpeakEase and Spotkey. `tests/packaging/test_package_files.py` builds the new master into a
  valid `.icns`.
- **Reversal**: restore the previous `assets/branding/readease-icon-master.png` from git and regenerate (`build-icon.sh`,
  `tauri icon`).
## 2026-10-20 · Paste and scan history kept on this Mac, on by default
- **Context**: pasted and scanned text vanished on quit by design (PRIVACY: "transient"). The owner asked to keep the
  history of both.
- **Decision** (owner's choices): on by default with a switch; retention chosen by days (7/30/90/365, default 30, or
  until deleted); text and translation only, no audio. Stored in its own `history.sqlite3` (0600, secure_delete) rather
  than the library database, so no schema migration and one-press wipe.
- **Evidence**: RE-HIST-001…004 tests (store, protocol, UI helpers); browser mock: reopen, save-on-read, off writes
  nothing, dark/light panel.
- **Reversal**: set the default of `history_enabled` to false, or remove `history.*` and the store; PRIVACY returns to
  the transient wording.

## 2026-10-20 · Separate logic owners and shorten retrieval

- **Context**: The owner approved the proposed documentation optimization: separate playback/translation/export, shorten rules and link shared policy instead of repeating it.
- **Decision**: Keep the app map for ownership, data lifetime and operation precedence. Move translation/export rules into their owning logic files without changing IDs, status or test annotations. Keep operational detail and evidence below short rule tables; leave presentation with UX.
- **Compatibility**: Existing rule IDs remain valid across files. Historical decisions/releases are retained. Native acceptance holds and the chapter-scope bridge gap stay explicit; no runtime change or new release is implied.
- **Verification**: Compare the original rule/evidence inventory, validate links/relations and confirm non-document files are unchanged.
- **Reversal**: Regroup files only if retrieval becomes worse; keep one definition per rule and stable IDs.

## 2026-10-19 · Make logic documentation traceable to the current app

- **Context**: The owner asked to focus on completing app logic documentation after reviewing Read home.
- **Decision**: One app logic map links feature owners and records data lifetime, shared transport/concurrency, release status and verification gaps. Keep implementation evidence separate from native/manual acceptance; no new runtime behavior is authorized by a documentation status change.
- **Identity repair**: Preserve RE-VOICE-009 for the default voice; the previously colliding rejected-key rule is RE-VOICE-014. Retag only its test comment, retain historical decision/release records and add missing existing export evidence annotations.
- **Known source mismatch**: UI chapter scope is not forwarded by native `read_book`. Document it as an open contract gap, not a guaranteed playback bound. No fix is claimed in this pass.
- **Evidence**: `systems/app/system.md`, feature logic documents and the cited source/tests. Feedback privacy distinguishes URL metadata transmission from issue submission; Apple Books mirroring differs from explicit Move notes writes.
- **Reversal**: Update the owning contract after behavior or acceptance actually changes; do not erase open checks based only on a new build or screenshot.

## 2026-10-19 · Name the shared reading home Đọc

- **Context**: The owner wants an overall home rather than Library as the app's starting page, with recent work and reading settings, then specified: “tab sẽ có tên là đọc” and an empty state suggesting file, typed/pasted content and selection capture.
- **Decision**: Read is the first/default tab. Keep Library/Paste/Selection as existing workspaces and group Move notes under Tools. Empty Read offers three entry actions; a populated Read derives up to five recent items and exposes existing voice/selection-translation settings.
- **Privacy**: Keep the current draft and captures transient. No persistent recent-text archive, automatic clipboard read, upload or new dependency.
- **Interactions**: Picking/dropping files opens the last successful import. Recent opens without autoplay. The current reading remains active across navigation.
- **Evidence**: `app/tests/homeReading.test.ts`, UI build and browser/render checks. Native file/drag acceptance remains separate.
- **Reversal**: Restore the launch route and remove the derived surface without migrating stored user content.

## 2026-10-19 · Prepare updates without blocking reading

- **Context**: The owner reported the update dialog prevents continued use, and chose the proposed sidebar notice plus detail popover ("theo đề xuất của bạn nhé").
- **Decision**: Keep a quiet status above the sidebar footer, with an icon in the folded rail. Details are dismissible and non-modal. Download only prepares the signed archive; install only on explicit restart or armed quit. Keep the opt-in auto preference and menu entry.
- **Safety**: Check export state again before apply, serialize duplicate operations, show recoverable failures, and invalidate cancelled quit timeouts. Warn about clearing temporary reading content on restart; do not persist it to solve an update UI issue.
- **Evidence**: `app/tests/updateFlow.test.ts`, native quit-timeout test, build and browser preview checks. Signed old-to-new replacement remains a release-candidate check.
- **Reversal**: Presentation can change after owner review; retain preparation/apply separation and export guards.

## 2026-10-18 · Finalize shared reading controls and release 0.1.23

- **Context**: The owner approved the revised selection blocks and requested commit, push and release.
- **Decision**: Keep the white light-theme ground, quiet borders and diffuse card shadows. Use a solid 1px reading underline with an 18px blue Pause/Resume button and 9px white icon, 12px left of the text and 10px below the paragraph top. Share the component across selection history and document detail.
- **Interaction**: The control toggles the existing transport without starting a sentence again. The expanded pagination clip is centered, and its empty padding passes clicks to Next/Previous. Text width and paragraph height remain unchanged.
- **Evidence**: 236 UI tests; browser pause/resume and keyboard checks, geometry measurements, and direct page-arrow clicks at wide/narrow viewport sizes. Apple translation bridge passed VI→EN and EN→VI; local-model fixture passed protocol and cancellation checks. Native focus/fullscreen/accessibility and total-process performance acceptance remain separate from these checks.
- **Reversal**: Revisit visuals with options approved by the owner before implementation; retain the shared playback semantics.

## 2026-10-18 · Group selection history into readable blocks
- **Owner direction**: optimize the other UI areas shown in the selection screenshots; try blocks like SpeakEase.
- **Decision**: one paper Surface per capture, with summary/time and existing actions in its header. Put translated
  speech first and the original in a separate collapsed disclosure below. Group setup controls in their own block.
- **Scope**: selection history and focused-passage view. Reuse existing tokens and Surface; no new stats, search,
  storage, polling or dependency. Engine sentence IDs and playback/follow behavior remain authoritative.
- **Reversal**: presentation only; no history schema or persisted preference migration.

## 2026-10-18 · Simplify translation controls and reuse the voice picker
- **Owner direction**: use the same quality dropdowns as elsewhere, show translation status in general voice
  settings, and simplify the three footer targets.
- **Decision**: two footer openers: Translate (label plus chevron in one hit area) and Voice. Move the toggle
  inside Translation settings. This supersedes the split-toggle decision below; toggling takes one extra click.
- **Consistency**: reuse VoicePicker for installed target voices, including sample, favorites and keyboard
  navigation; keep shared Select for simple choices. No new UI dependency or background polling.
- **Visibility**: Voice settings and Voices & models show a compact On/Off + target status/link, explicitly scoped
  to selection capture. Book and pasted-text voices remain independent.
- **Reversal**: UI-only arrangement; saved translation and voice preferences require no migration.

## 2026-10-18 · Give translation its own footer control
- **Owner direction**: add a translation toggle and settings beside Voice settings.
- **Decision**: the Translate label toggles on/off and shows the target when on; a separate arrow opens Translation
  settings. Voice settings retains the effective voice and speed. Target and matching local voice remain together
  in Translation settings; provider options stay disclosed. Opening either panel closes the other.
- **Scope**: selection capture only; no change to saved book voice, engine translation or downloads. Toggle is locked
  while reading/exporting/saving. Load/save failures expose the retry path in Translation settings.
- **Reversal**: move the same persisted preference back into Voice settings without a data migration.

## 2026-10-17 · Settings follow the reading task
- **Owner direction**: when translation is on, pair the target language with its voice and avoid unrelated settings.
- **Decision**: Selection settings shows target, matching local voice and speed together; source/provider/model
  move into Translation options. Errors remain visible when folded. Original-reading controls return when translation
  is off; book-only controls stay in book settings. The selection footer names the effective target voice.
- **Implementation default**: keep the existing shared speech rate and separate translation voice preference;
  no new model downloads, provider calls on disclosure, or changes to book voice persistence.
- **Evidence**: target-voice regression test and interactive selection settings checks; native acceptance remains
  separate from automated checks. RE-PLAY-025 remains candidate.
- **Reversal**: rearrange the controls without migrating saved voice or translation preferences.

## 2026-10-17 · Translate selected text before reading, on device
- **Owner direction**: “Apple và các model local giống speakease”. The owner wants a translation setting so a
  Vietnamese selection can be translated and spoken in English (and vice versa).
- **Decision**: opt-in translation for external selection capture; Apple Translation or a local Ollama/LM Studio
  server. SpeakEase's custom local-provider pattern is the reference, not its speech-recognition models. No paid
  translation fallback, API key, automatic model download or persisted passage. Use an installed local voice for
  the target language without replacing the user's saved book voice.
- **Compatibility**: the installed-language headless Apple API requires macOS 26. The app retains its macOS 15
  floor; local-server translation works there. Missing Apple language packs have an explicit setup message.
- **Scope**: source auto-detection or explicit Vietnamese/English; target Vietnamese/English, matching the local
  speech models. Books, audiobook exports and pasted text are unchanged. Selections are limited to 6,000 characters.
- **Failure rule**: Stop and superseding playback invalidate translation; a failed translation never silently
  speaks the original. History holds the original plus the spoken translation in memory for this session.

## 2026-10-17 · Start with a roomier main window
- **Context**: the owner requested a larger default after the Library toolbar and shelf appeared cramped.
- **Decision**: change the initial window from 1060×720 to 1280×820 logical pixels, using Tauri's work-area overflow
  prevention. Keep the 960×600 minimum and the existing saved size/position restoration.
- **Evidence**: `app/src-tauri/tauri.conf.json` owns the initial geometry; `app/src-tauri/src/lib.rs` registers size and
  position persistence. Existing saved frames take precedence over the initial size.
- **Reversal**: adjust the initial dimensions after desktop feedback without resetting readers' saved layouts.

## 2026-10-17 · Give floating controls a generous hover surface
- **Context**: the owner found the small hover disks cramped around the Pause/Resume and Stop symbols.
- **Decision**: expand both hover/press disks from 24pt to 36pt inside the existing 40pt targets, retaining the capsule
  geometry. Paint the hit-test-transparent progress ring above the wash so feedback does not dull its stroke.
- **Evidence**: the native pixel check fails on the small disk and passes on both expanded disks in light/dark
  appearances; the existing action, transparent-corner and surface-opacity checks remain passing.
- **Reversal**: tune the disk inset without enlarging the capsule or adding motion.

## 2026-10-17 · Give the reading controller SpeakEase's flat silhouette
- **Context**: the owner reported that the controller's shadow looks cropped inside a rectangle and supplied the
  SpeakEase recording pill as the visual reference.
- **Decision**: remove the AppKit window shadow and visual-effect backdrop; draw only an opaque, rounded system
  surface with a thin separator border and transparent corners. Reduce height from 64pt to 48pt and width to 96pt, with equal 4pt outer insets,
  preserve 40pt native hit targets, and reduce the progress ring and symbols. This supersedes the earlier controller geometry.
- **Owner correction**: the initial 120pt-wide refinement left excessive padding at both ends. The owner rejected
  that layout; the revised width follows the two 40pt targets, 8pt gap and two 4pt insets.
- **Evidence**: the previous implementation enabled the window shadow with a masked visual-effect view filling its
  bounds. SpeakEase's current overlay explicitly disables native shadows and uses a flat surface without blur.
  Native view checks cover geometry, transparent corners and the disabled shadow; real desktop appearance still
  needs owner review. This change does not establish focus, accessibility or performance acceptance.
- **Delivery audit**: a subsequent screenshot still showed the original large, blurred controller. The installed
  build was confirmed as the previous candidate; source previews had not updated the running application.
  `bash scripts/test-native-reading-panel.sh` now exercises the production views at 1×/2× in both appearances,
  checking corner alpha, surface opacity, balanced insets and button actions across six states without opening a window.
  A signed build and explicit installed-build verification are required before asking for another desktop review.
- **Contrast correction**: the native render over adjacent white/dark backdrops exposed a faint seam through the
  initial 98% surface. Use a fully opaque interior while preserving transparent corners; the pixel regression check
  fails on the translucent surface and passes on the solid one.
- **Local delivery**: rebuilt the solid-surface candidate through the canonical release script with Developer ID
  signing (local, unnotarized). After verifying ReadEase was no longer running, installed it with a rollback copy;
  the installed executable hash matches the verified bundle. Desktop visual acceptance remains pending.
- **Reversal**: adjust the native flat surface if desktop review fails; keep the shared controls and playback path.

## 2026-10-16 · Build the floating controller in regular ReadEase for owner testing
- **Context**: the owner asked to stop separate test apps and continue in the regular app, with manual testing by the owner.
- **Decision**: integrate B as an AppKit non-activating NSPanel with native buttons and progress, using the existing Cocoa
  bridge and dependencies. This avoids an extra webview, JavaScript renderer and controller polling loop. Menu and panel
  share playback state, and the external-reading screen has the default-on switch.
- **Evidence**: owner's instruction, 2026-10-16: "làm trên app chuẩn rồi để tôi tự test". The owner subsequently confirmed
  the controller is visible and "các nút hoạt động tốt nhé", then requested UI refinement. This confirms the visible
  controls and button actions only; focus/selection, fullscreen, accessibility and performance acceptance remain pending.
  The earlier diagnostic's timing/focus results belong to its second-webview experiment only.
- **UI refinement**: owner confirmed the scope: "Viên điều khiển nổi: cân lại nút, vòng tiến độ, padding và hover".
  Use equal 48pt targets, 8pt inset/gap, 16pt symbols and the HIG's native 10%/20% hover/press feedback.
  The compact size and existing actions stay the same; appearance changes redraw on pointer events without timers.
- **Reversal**: disable the floating controller and retain the menu if focus, selection, fullscreen, accessibility or
  performance checks fail on the real build. This is a local candidate, not public-release acceptance.

## 2026-10-16 · External reading uses menu controls first, floating controller B after a native spike
- **Context**: selection reading gives no immediate visible response and its menu-bar icon stops on click.
- **Decision**: the owner chose B: the smallest immediately visible controller that still offers Pause/Resume
  (sentence-progress ring) and Stop. Open ReadEase belongs in the menu-bar menu, keeping the pill to two buttons
  and revealing no document text. First implement the localised native menu and preparation feedback (RE-PLAY-023).
- **Evidence**: owner's approved handover, 2026-10-16. B remains unbuilt (RE-PLAY-024) pending a second-webview
  non-activating NSPanel spike using existing dependencies: TextEdit remains frontmost with its test selection,
  fullscreen/Spaces visibility, ≤150 ms appearance, <40 MB added RSS. Test on the secondary display only.
- **Reversal**: if focus is stolen, stop at the menu implementation; do not ship the floating controller.

## 2026-10-16 · Short sentences stay at temperature 0.3 after the blind listening test
- **Context**: RE-PLAY-017 shipped 0.3 for sentences of three words or fewer on a machine measure (heard exactly 61 % →
  71 %) while its blind listening test was still open; the reversal was "back to 0.8 if the owner hears it worse".
- **Decision**: keep 0.3.
- **Evidence**: owner's blind ratings, Adam, 10 phrases × 2 takes, labels shuffled: 0.3 preferred 8, 0.8 preferred 7,
  equal 5 - to the ear a draw, so the machine-measured accuracy decides. Ngọc Linh's rows were not rated.
  `docs/local-voice-model-survey-2026-10.md` §9.
- **Reversal**: `SHORT_UTTERANCE_TEMPERATURE` back to 0.8 and `SYNTHESIS_REVISION` bumped, in
  `src/vieneu_reader/speech/vieneu.py`.

## 2026-10-15 · Background audiobook export shares one voice lane
- **Context**: the owner asked to continue audiobook development, protect app performance, and let a reader export in
  the background with understandable status. This authorises the chapter/book export scope previously a non-goal.
- **Decision**: one local voice job at a time; navigation continues, playback waits. Reuse the book utterances and the
  existing on-disk sink. Finalise loudness/AAC on one worker while the request thread answers quick navigation calls;
  cancellation reaches both batched audio processing and the encoder process. Keep a global receipt and use Dock
  attention when unfocused. Closing the window minimises during an export; quitting requires keep/cancel-and-quit.
  No new dependency, extra model process, automatic relaunch resume or paid book synthesis.
- **Evidence**: RE-PLAY-020…022, `BookExportTests`, `CancelWriterTests`, Rust EOF test and the synthetic benchmark
  `scripts/measure-audiobook-export.py`. Native window/Dock smoke remains unverified; synthetic timings exclude model cost.
- **Reversal**: remove the book entry point; keep the shared sink and Paste-text export intact.

## 2026-10-15 · Audiobook export (.m4b): macOS encodes, the engine writes the chapter track itself
- **Context**: roadmap P2 asks for chapter-marked audiobooks without a new dependency (no ffmpeg, no mutagen).
- **Decision**: the WAV the export already makes is encoded by `/usr/bin/afconvert` (AAC 64 kbit/s, on every Mac);
  `headless/m4b.py` (stdlib only) lays the file out as ftyp · mdat · moov and adds a QuickTime chapter track - the
  layout AVFoundation itself wrote in the spike: a disabled 'text' track, one UTF-8 sample per chapter with an 'encd'
  atom, the audio track pointing at it through tref/chap - plus iTunes tags (title, artist, comment, cover, stik =
  audiobook). Rejected: AVFoundation from Rust (needs a new `objc2-core-media` crate) and a timed-metadata chapter
  track (AVAssetWriter refuses metadata tracks in .m4a).
- **Evidence**: a Swift probe reading the Python-written file through AVFoundation (`scripts/check-m4b-chapters.swift`):
  playable, 3 chapters at 0/4/8 s with Vietnamese titles, title/artist tags; `afinfo` reports file type m4bf;
  decoded back, each chapter's tone is intact (440/550/660 Hz, same level). 8 tests in `tests/headless/test_m4b.py`,
  including a real encode on macOS. Not yet opened in Apple Books by hand.
- **Reversal**: delete `headless/m4b.py`; nothing else uses it yet.

## 2026-10-15 · No ready-made pronunciation pack; only "OK" is rewritten
- **Context**: roadmap P1 step 7 proposed an optional pack of tech terms and common names to import into the
  reader's pronunciation list.
- **Decision**: no pack ships. The voice SDK already reads English tech words and acronyms well; respelling them the
  Vietnamese way made them worse. The one clear failure, "OK" read as letters, is fixed in the Vietnamese normaliser
  (RE-PLAY-019) for everyone instead of behind an import.
- **Evidence**: 20 terms × raw vs respelled × 3 renders (Đức Trí, int8), Whisper large-v3-turbo: heard right 54/60
  raw vs 49/60 respelled; KPI 3/3 → 0/3, online 3/3 → 1/3, ChatGPT 3/3 → 1/3; OK 0/3 → 3/3.
  `docs/local-voice-model-survey-2026-10.md` §8.
- **Reversal**: a pack can still be added later from words readers actually add (needs the feedback channel, P0).

## 2026-10-15 · Default voice: Đức Trí instead of Adam, on measurement
- **Context**: the roadmap (P1) asked for the default voice to be chosen on evidence. Adam, the default since the
  start, missed short headings and replies most often (e.g. "Vâng." heard as "Văng"/"Văn" in 3 of 3 takes). The owner
  asked for the roadmap to run without stopping for questions (15/10), so this is decided here and reported.
- **Decision**: `DEFAULT_VOICE_ID` = "Đức Trí" (male, Southern, storytelling - same gender and region as Adam). In the
  switcher's starting five, Đức Trí takes the male storytelling slot from Thái Sơn; Adam stays as the familiar natural
  voice. Only readers who never chose a voice are affected; saved choices and each book's voice stay.
- **Evidence**: Whisper large-v3-turbo listening back, VieNeu 3.6.3 int8, short sentences at temperature 0.3.
  Short headings heard exactly: Mai Anh 98 %, Đức Trí 96 %, Trúc Ly 96 %, Ngọc Linh 71 %, Adam 64 %, Thái Sơn 31 %.
  Six passages × 3 takes, mean word error: Đức Trí 5.7 %, Mai Anh 8.9 %, Trúc Ly 12.3 %, Ngọc Linh 23.6 %, Adam 24.5 %
  (long passages only: 8.6 / 9.2 / 10.2 / 10.5 / 11.8 % - close; the gap is mostly short sentences). Caveat: Whisper
  favours Northern speech, and Đức Trí is Southern, so the ranking leans against him and he still leads.
  `docs/local-voice-model-survey-2026-10.md` §7.
- **Reversal**: set `DEFAULT_VOICE_ID` back to "Adam" and restore "Thái Sơn" in `STARTING_VOICES`.

## 2026-10-14 · Review sentences: re-takes kept by sentence until the file is saved
- **Context**: VieNeu samples (temperature 0.8), so a sentence never comes out the same way twice - the short-utterance
  weakness measured on 13/10 is worst on titles. A creator needs to keep the take they like.
- **Decision**: the export's audio is tagged by sentence; a finished export stays reviewable in the engine (nameless
  temp file) until Done / text changed / new export / quit, stated in PRIVACY. Play = the stored take, never a new one;
  Say again = VieNeu only (Kokoro is deterministic; paid voices would spend unquoted); the file is rewritten only on
  Save, since a rewrite measures the whole file. In export mode the stretcher drains per sentence so a take is exactly
  one sentence. The temperature change for short sentences stays out (its listening test is unanswered).
- **Evidence**: RE-PLAY-016 tests (incl. rate 1.5); real-voice probe: "Mở đầu." 0.56 s → 0.72 s new take in 0.09 s,
  later cue moved 160 ms, file re-saved at -14.0 LUFS.
- **Reversal**: drop `export.play/retake/save/close` and close the sink in `_export_text` as before.

## 2026-10-14 · Pronunciations: the reader's own, applied before the text is made speakable
- **Context**: a voice reads a brand, an acronym or an English word inside Vietnamese by its own guess - the error a
  creator hears most (14/10 analysis). The owner asked to proceed with the proposed steps.
- **Decision**: one list in settings (`pronunciations`), applied in both utterance builders to the written words before
  `speakable_text`, so the voice, the estimate and the cache key move together and display/subtitles never change.
  Whole-word, case-insensitive, longest first; no per-language or per-voice lists in v1. Edited in a panel opened from
  Voice settings; each change saves at once and re-counts a paid price.
- **Evidence**: RE-PLAY-015 tests; real-voice A/B export of one sentence with and without three entries, sent to the
  owner for listening (14/10).
- **Reversal**: remove the key from `_CONFIG_KEYS` and the `say`/`pronounce` calls; stored rows are then ignored.

## 2026-10-14 · Paste text can be exported as audio with subtitles (non-goal lifted)
- **Context**: creators asked to use ReadEase's voices for video narration. The goal listed "no audio export" as a
  non-goal. The owner's position (14/10): ReadEase is a tool; where a user publishes its output (YouTube or anywhere) and
  that platform's rules are the user's responsibility, so the app adds no platform checks or warnings.
- **Decision**: export Paste text only, as WAV (48 kHz, 16-bit) + SRT, normalised to -14 LUFS with a gentle limiter, and a
  machine-readable AI-speech mark in the WAV's RIFF INFO chunk. The mark is the one duty that falls on the tool, not the
  user: Vietnam's Law on AI (134/2025/QH15, in force 2026-03-01, implementing decree pending) and EU AI Act Art. 50(2)
  (from 2026-08-02) ask providers of synthetic-audio tools for machine-readable marking (read from law-firm summaries,
  not the official texts, 14/10). Metadata, not an audible watermark: it restricts nobody. Books, chapters, re-takes per
  sentence and a pronunciation dictionary are later steps. `LICENSE` (PolyForm Noncommercial) is unchanged; whether a
  commercial licence is offered is still the owner's call.
- **Evidence**: VieNeu-TTS v3 Turbo model card (fetched 2026-10-14): preset voices are Apache-2.0 with the speakers'
  consent, and generated audio "may be used in commercial and monetized content". Real-voice probe on a model copy:
  14.6 s of Ngọc Linh exported in 3.9 s, -14.06 LUFS, peak -1.0 dBFS, 6 cues. A 90-minute export (test voice, 92 489
  characters) peaked at 213 MB resident: audio is staged in a temporary file and processed in batches. RE-PLAY-010…014.
- **Reversal**: drop the export button and `export.text`; nothing else depends on them.

## 2026-10-11 · Design tokens re-synced from WAVE (snapshot of 2026-08-31 replaced)
- **Context**: `app/src/styles/ds-tokens.css` is a verbatim, locked copy of the design system's token bundle. The design
  system moved to WAVE; the copy was still the 2026-08-31 bundle. The re-sync waited until the owner settled which
  colour ramps (success / warning / purple) are canonical: the ramps in use were kept.
- **Decision**: replace the whole snapshot with WAVE's bundle (`npm run tokens:build` output, `wave@e69471c`), header
  records the source, hash and date; no partial copy, no local edit. Every DS variable the app references still exists
  (no renames needed). Resolved changes, of the 42 DS variables the app uses (12 light, 6 dark):

  | Variable | Used for | Light | Dark |
  |---|---|---|---|
  | `--border-color-info-secondary` | focus ring | `#6f8ae2` → `#839ff9` | `#4159a6` → `#3456ae` |
  | `--fill-info-haze`, `--border-color-info-haze` | blue highlight, info edge | `#002dca58` → `#003dee4e` | `#5881fd6d` → `#447afd73` |
  | `--fill-info-wash` | info wash | = | `#4c6efa29` → `#3268f82d` |
  | `--fill-warning-bold` | favourite star | `#b07e0f` → `#5f3a00` | = |
  | `--text-color-warning-stress` | warning text | `#996d0d` → `#4c2f00` | = |
  | `--fill-warning-haze` | yellow highlight (default) | `#dd99007b` → `#b97d0093` | = |
  | `--yellow-alpha-ya50`, `--yellow-y100` | mark backgrounds | `#dd9a00c5` → `#9d6c00`; `#e0a011` → `#855300` | = |
  | `--fill-success-primary`, `--fill-success-haze` | OK state, green highlight | `#329546` → `#006e25`; `#007a1659` → `#00a1278e` | = |
  | `--fill-purple-haze` | purple highlight | `#2e00c652` → `#2f00cd4f` | = |
  | `--fill-pink-haze` | pink highlight | `#c9052d4d` → `#d800515e` | `#fe5a7765` → `#fe5a7666` |
  | `--border-color-neutral-soft` | input and secondary borders | = | `#444546` → `#363637` |

  Info values follow the design system's new blue-violet brand ramp; warning/success/purple are the darker ramps the
  design system now uses (more contrast on white). The app's own brand (`--blue-b100`) is unchanged.
- **Evidence**: `app/src/styles/ds-tokens.css` header; Python `unittest` 915 OK (7 skipped) before and after; app
  `node --test tests/*.test.ts` 218/218 before and after; `pnpm build` passes; CI on the temporary branch.
- **Reversal**: restore the previous snapshot from git history; a new entry here.

## 2026-10-09 · Bundle id moves to `com.wblekhoa.readease`
- **Context**: the previous bundle id referenced an organisation the app has nothing to do with.
- **Decision**: ship 0.1.20 under `com.wblekhoa.readease`; keep the data folder (`VieNeu Reader`) so the library,
  notes, voices and settings stay; copy window state and interface storage on first launch. Accepted cost: macOS asks
  once more for the Accessibility permission (it is tied to the id).
- **Evidence**: commit `82ce4de`; CHANGELOG 0.1.20; `app/src-tauri/src/identity.rs`.
- **Reversal**: not practical - a second id change would cost the permission again; a new entry would be needed.

## 2026-10-08 · Release a local model after five quiet minutes; suggest Standard on 8 GB Macs
- **Context**: holding the Vietnamese and English models in memory left an 8 GB Mac short of room.
- **Decision**: a local model unused for 300 s releases its memory and reloads on the next sentence; at about 8 GB or
  less, Voices & models suggests the Standard build (measured: ~0.44 GB less memory, same speed).
- **Evidence**: commits `291ff17`, `d335131`, `6aefe2a`; `IDLE_RELEASE_SECONDS` in `headless/server.py`;
  `LOW_MEMORY_BYTES` in `app/src/ui/ModelPanel.tsx`; REQ RE-VOICE-005, RE-VOICE-006.
- **Reversal**: raise or remove `IDLE_RELEASE_SECONDS`; a new entry here.

## 2026-09-15 · The reader chooses what to download; no voice is refused for a language
- **Context**: the first-run gate made the Vietnamese model the price of entry, and a voice could be refused for the
  language of the text.
- **Decision**: no model is required - first run offers each model, an API key, or nothing; the voice panel asks the
  language first; a voice is refused only when its model is missing, and for a language mismatch the app suggests,
  never blocks. Rejected: a `wrong_language` refusal.
- **Evidence**: commits `967ff83`, `f0ff3f0`; `app/src/screens/Setup.tsx` header comment;
  `src/vieneu_reader/speech/external/route.py`; REQ RE-VOICE-001, RE-VOICE-007.
- **Reversal**: reintroduce a gate in `firstRunNeeded` / a refusal reason in `route.py`; a new entry here.

## 2026-09-15 · Kokoro-82M as the on-device English voice
- **Context**: English books needed a local voice with the same privacy promise as Vietnamese.
- **Decision**: after a survey and measurements of local English voices, add Kokoro-82M (Apache-2.0, six American
  voices, ~330 MB) as a second, optional model.
- **Evidence**: commits `7d2236d`, `73508cb`; `docs/english-voice-research-2026-09-15.md`,
  `docs/local-voice-model-survey-2026-09.md`; CHANGELOG 0.1.3.
- **Reversal**: remove the English engine (`speech/kokoro.py`); a new entry here.

## 2026-09-15 · Sign with Developer ID and notarize every release
- **Context**: the first builds (0.1.0, 0.1.1) were blocked by Gatekeeper and needed manual steps.
- **Decision**: from 0.1.2, releases are signed with an Apple Developer ID certificate (hardened runtime) and notarized.
- **Evidence**: commits `ba7b9d5`, `228f7b1`; CHANGELOG 0.1.2; `PUBLIC_RELEASE_CHECKLIST.md`.
- **Reversal**: none planned.

## 2026-09-04 · Paid voices only on the reader's own key, capped and priced up front
- **Context**: some readers want cloud voices; the on-device promise must survive that.
- **Decision**: OpenAI and ElevenLabs voices run on the reader's own key, sent directly from the Mac (no ReadEase
  server); the key stays local and write-only; cost is shown before Read; scope and session budget caps stop a reading
  before text is sent. Off unless the reader adds a key.
- **Evidence**: commits `1268e26`, `2df6b84`; `PRIVACY.md`; `src/vieneu_reader/speech/external/`; REQ RE-VOICE-008…013.
- **Reversal**: remove the external providers; a new entry here.

## 2026-08-31 · Tauri shell over a Python engine (Qt shell retired)
- **Context**: the speech engine is Python and cannot be ported (Vietnamese phonetics, ONNX voice runtime, time
  stretching); the owner's design system is web-based (Tailwind/CSS variables, see `app/src/styles/ds-tokens.css`).
- **Decision**: a thin Tauri v2 shell with a web interface, the Python engine as a sidecar process; SwiftUI and the
  existing Qt shell were rejected. Migration finished 2026-09-12 with the Qt lane removed.
- **Evidence**: `docs/tauri-migration-plan.md`; commits `90327db` (Tauri shell), `0fe6895` (Qt/Nuitka lane retired).
- **Reversal**: would need a new shell; a new entry here.

## 2026-08-27 · Source-available under PolyForm Noncommercial 1.0.0
- **Context**: the privacy promise should be checkable by anyone, while commercial reuse stays reserved.
- **Decision**: publish the source under PolyForm Noncommercial 1.0.0; free for personal and other noncommercial use.
- **Evidence**: commit `efc6ae5` (initial release), `94595bf`; `LICENSE`; `CONTRIBUTING.md`.
- **Reversal**: relicensing requires a new entry and contributor review (see `CONTRIBUTING.md`).
