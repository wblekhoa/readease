---
id: readease-logic-voices
type: logic
product: readease
title: "ReadEase — Voices and models (logic)"
status: active
updated: 2026-11-14
summary: "Voice/model eligibility, explicit download lifecycle, key verification, pricing/session-budget guards and language preference ownership."
tags: [area/voice, area/security, area/performance, stack/python, surface/macos]
reqPrefix: RE-VOICE
relations:
  specifiedBy: [readease-ux-voices]
  implements: [readease:src/vieneu_reader/speech/vieneu.py, readease:src/vieneu_reader/speech/kokoro.py, readease:src/vieneu_reader/speech/external/route.py, readease:src/vieneu_reader/speech/external/spend.py, readease:src/vieneu_reader/speech/external/secrets.py, readease:app/src/ui/readingSources.ts, readease:app/src/ui/ModelPanel.tsx, readease:app/src/ui/voiceLibrary.ts, readease:app/src/ui/VoiceLibrary.tsx, readease:app/src/ui/voiceShortlist.ts, readease:src/vieneu_reader/speech/voxcpm/engine.py, readease:src/vieneu_reader/speech/voxcpm/numbers.py]
---
# ReadEase — Voices and models

## Purpose

Make model downloads and paid speech explicit choices. Resolve one local/paid/blocked route, without silent substitution or key disclosure.

## Inputs and outputs

| Input | Output / scope |
|---|---|
| model/key status | first-run readiness and available catalogue |
| chosen voice/rate/language, shortlist/favorites | persistent preferences; language tabs may choose a remembered fitting voice, book-open only suggests |
| source text + voice/model/scope | estimate or named refusal before paid action |
| provider key | verification result and set/unset status; never key readback |

[Selection translation](translation.md#eligibility-and-bounds) separately owns target-voice eligibility; it does not replace the book/Paste choice. [Speech preparation](reading.md#speech-preparation) owns pronunciation changes shared by reading, cache and estimates.

## Rules

| REQ-ID | Rule | Status | Evidence |
|---|---|---|---|
| RE-VOICE-001 | Show first-run setup only while no model (VieNeu, Kokoro or VoxCPM2) or configured key can read; a key counts before its catalogue arrives. A language counts as readable on this Mac when its model is ready or a listed VoxCPM2 voice declares that language. | live | [001](#evidence) |
| RE-VOICE-002 | Download only the chosen Vietnamese model build. | live | [002](#evidence) |
| RE-VOICE-003 | A downloaded VieNeu build may be removed, the one in use included, after the reader confirms in the dialog (RE-VOICE-020); the loaded model is released first, a removal during a reading waits for it, and the voice list is re-sent afterwards. | live | [003](#evidence) |
| RE-VOICE-004 | Allow model-download cancellation. | live | [004](#evidence) |
| RE-VOICE-005 | Release a local model after 300 seconds idle; reload on the next sentence. The saved voice's model stays warm, except the VoxCPM2 runtime (about 7 GB), which is released too and restarts on its next sentence (about 2 s). | live | [005](#evidence) |
| RE-VOICE-006 | Suggest Standard on Macs with about 8 GB RAM or less. | live | [006](#evidence) |
| RE-VOICE-007 | Suggest a language-fitting voice/download instead of refusing ordinary text for voice-language mismatch. | live | [007](#evidence) |
| RE-VOICE-008 | Refuse a keyless paid voice by name; never silently substitute local speech. | live | [008](#evidence) |
| RE-VOICE-009 | Default to Đức Trí within the initial five-voice shortlist; preserve existing and per-book choices. | live | [009](#evidence) |
| RE-VOICE-010 | Never return a stored provider key through engine replies. | live | [010](#evidence) |
| RE-VOICE-011 | Stop before sending billable text that would exceed the session ceiling. | live | [011](#evidence) |
| RE-VOICE-012 | Lock paid reading when this build cannot price the model. | live | [012](#evidence) |
| RE-VOICE-013 | Scrub provider-key content from displayed provider errors. | live | [013](#evidence) |
| RE-VOICE-014 | Do not save a key rejected by its provider. | live | [014](#evidence) |
| RE-VOICE-015 | Every listed voice names its engine (VieNeu, Kokoro, VoxCPM2, OpenAI, ElevenLabs); the voice list, its filter chips and the Voice picker group by engine, each group headed "{engine} · Trên máy" or "{engine} · API trả phí", favourites first. | live | [015](#evidence) |
| RE-VOICE-016 | The VoxCPM2 voices (14, each listed with its declared languages: all Vietnamese only today) are listed only once both their separately built runtime and their weights are on this Mac; a `voxcpm:` voice whose weights are gone is refused by name, never read by another engine. | live | [016](#evidence) |
| RE-VOICE-017 | The VoxCPM2 library (a row of RE-VOICE-019): Download only on a Mac that can run it (Apple silicon, 16 GB) and already has the runtime; Remove deletes the weights (3.2 GB) and keeps the runtime, which has no download yet; a runtime still starting is stopped at once, a sentence being read finishes first. Size counts the weights only (no links, no cut-off download files); the status says whether the weights are whole apart from the runtime (`weights_ready`). The row follows six ordered checks (ready; this Mac cannot run it; no runtime and none to fetch; weights whole; weights partial; nothing), and less than 1 MB on disk counts as nothing. Sizes round to one decimal before the unit is chosen, so 999,960,000 bytes reads 1 GB. | live | [017](#evidence) |
| RE-VOICE-018 | A VoxCPM2 voice is sent numbers as words in the sentence's own language (Vietnamese or English; a sentence under 20 letters takes the reading's language): only the number span changes - digits, separators, "%", a date's or clock's separator, the currency sign, a unit glued to it in Vietnamese ("Chương 04" → "Chương bốn", "Chapter 04 of 12" → "Chapter four of twelve", "3/4" → "ba phần tư", "0912345678" digit by digit). Digits of any script count ("Chương ０４" → "Chương bốn"); a run of groups of 2-4 digits joined by one space, dot or hyphen whose first group starts with "0" and that holds 9-11 digits in all is a phone number, read digit by digit with the zero ("0912 345 678", "090 123 4567", "0912.345.678"); a number of 1-3 digits followed by two or more spaced groups of three, with no "+" in front, is an amount ("1 000 000 đồng" → "một triệu đồng"; "1.000.000" vi and "1,000,000" en unchanged); an ISO date "2026-11-14" is read as a date (vi "ngày mười bốn tháng mười một năm …", en "November fourteenth twenty twenty-six"); a hyphen, or an en dash with or without spaces, between two numbers or clocks is said "đến" / "to" ("7:30-9:00", "10-12", "trang 10–12"), except after a letter ("Q1-2025", a code) or in a falling pair of plain numbers ("2-1", a score), which keep it; any digit still left (glued between letters as in "h2o2", a superscript) is read digit by digit. No digit of any script reaches the runtime: text without a digit reaches it byte-identical, and a speller error is logged on stderr (its type only) and the sentence is sent with every digit read digit by digit in its language. The audio cache keys on the text sent. VieNeu, Kokoro and paid voices are unchanged. Whether the spelled text removes the Chinese reading is for the owner to hear. | live | [018](#evidence) |
| RE-VOICE-019 | Voices & models has one section, "Thư viện giọng" (Voice library), with four rows in a fixed order: VieNeu Standard, VieNeu Highest, Kokoro, VoxCPM2. The heading carries the total on disk ("· 4,0 GB"), hidden at zero. A row says one of: not downloaded (Download, with the download size), downloading (progress, message and Cancel on its own row), partial (Resume, and how much is already here), ready (installed size, Remove), unsupported Mac or missing runtime (the reason, no Download, Remove only for what is on disk), removing. The sentence under a name is the voice count and size ("14 giọng · 3,2 GB"); VieNeu's count is the live catalogue's and is left out while unknown. Of two VieNeu builds on disk the configured one says "Đang dùng" and the other offers "Dùng bản này". Every button is disabled, with the reason as its title, while a download, a removal, a reading or an export runs. The settings panel's empty language tab shows the same rows for that language only (a language the catalogue declares for no VoxCPM2 voice shows no VoxCPM2 row, and never an empty heading). One place says what is readable: the first-run screen, the hub and that tab draw the same rows. | live | [019](#evidence) |
| RE-VOICE-020 | Remove always asks first: every Remove opens a confirm dialog that names the library, says how much space it frees, how many voices go, which voices in use would fall silent and why (the voice in use, the translation voice, books last read by it, favourites; the first three by name, the rest counted), and, when nothing else could read afterwards, that nothing can read until a download. Cancel is focused and Escape cancels; the destructive Xóa is a separate danger button. Removing the VieNeu build in use goes through the other build only when it is whole on disk (set precision, restart, then remove), says the other build takes over and loses no voice, and removes nothing when the switch does not come back ready. The dialog is the only way to Remove, and no panel behind it closes while it is open. | live | [020](#evidence) |
| RE-VOICE-021 | The featured voices of a library join the quick picker when it first arrives: VoxCPM2 Bảo Lâm and Thu Hà, VieNeu Đức Trí and Ngọc Linh, Kokoro Heart and Michael, appended after what is there, never duplicated and never for an id the catalogue does not list. A Mac that never chose a list starts with the starting five plus the featured pair of every engine the catalogue lists, in catalogue order; a stored list is left alone until a new engine appears. The person can take them off again. | live | [021](#evidence) |
| RE-VOICE-022 | After a library is removed the voice in use stays while it is still listed; otherwise the language's remembered local voice or its first local voice offered, then the same for the other language; never a paid voice (nobody chose to spend money); when nothing local can read, no voice is in use and Read is disabled, with a download offered on every row. | live | [022](#evidence) |

## States and recovery

| State / action | Result / boundary |
|---|---|
| setup with no model/key | user may enter Read without downloading; engine-status failure still leaves a recoverable app |
| catalogue arrives | retain saved/user-touched voice choice |
| Download chosen build | app-wide job shared by setup/hub/settings; another Vietnamese precision restarts the engine |
| close panel | job continues; no second download owner |
| cancel/failure/completion | expose outcome, refresh actual installed status/catalogue; percentage alone is not successful load |
| unused model | release memory after idle interval, not downloaded weights |
| verify new key | save only on provider acceptance; empty value removes it; network failure does not wipe an existing working key |
| paid request | require known price and check ceiling before more text leaves |

A model restart respects the [export lock](export.md#states-and-recovery). Download failure never chooses paid speech automatically.

## Pricing and identity limits

- Counted characters/credits differ from time/token estimates; an estimate is not a provider receipt. Auditions spend against the ceiling; cached app-authored sample audio does not charge again. Superseding playback never subtracts money already spent.
- The native [chapter-scope gap](reading.md#known-limits) affects the UI's chapter quote/bound; session-budget refusal is independent.
- Default voice keeps the established code. The rejected-key rule was previously mislabeled with that same code; its repaired identity below preserves the old test assertions. Historical decision/release records remain intact.
- Compatibility/installed status does not establish real-model speed or translation quality.

## Evidence

- **001**: `app/tests/readingSources.test.ts` ("the first-run screen is due only while nothing at all can read", "the first-run screen is not due once VoxCPM2 is ready", "VoxCPM2 counts as a local reader by each voice's own languages")
- **002**: `tests/speech/test_precision.py` (`test_preparing_downloads_only_the_chosen_build`)
- **003**: `tests/speech/test_precision.py` (`test_the_build_in_use_can_be_removed_and_is_released`); `tests/headless/test_server_voxcpm.py` (`test_removing_a_vieneu_build_relists_the_voices`)
- **004**: `tests/headless/test_server.py` (`test_a_download_can_be_abandoned_from_the_shell`)
- **005**: `src/vieneu_reader/headless/server.py` (`IDLE_RELEASE_SECONDS`); `tests/speech/test_vieneu_contract.py`, `tests/speech/test_kokoro.py` (`test_an_idle_model_is_released…`); `tests/headless/test_server_voxcpm.py` (`test_a_saved_voxcpm_voice_is_released_when_idle`, `test_a_saved_english_voice_is_still_kept_beside_voxcpm`)
- **006**: `app/src/ui/voiceLibrary.ts` (`LOW_MEMORY_BYTES`); `app/tests/voiceLibrary.test.ts` ("VieNeu Standard on an 8 GB Mac that is not downloaded is suggested")
- **007**: `app/tests/readingSources.test.ts` ("the hint: a voice on text it was not made for…")
- **008**: `tests/speech/test_external_route.py` (`test_no_key_is_a_named_refusal_not_a_silent_fallback`)
- **009**: `tests/playback/test_preferences.py` (`test_the_default_voice_is_one_the_switcher_starts_with`, `test_nothing_stored_yet_reads_as_the_shipped_default`)
- **010**: `tests/speech/test_external_reading.py` (`test_the_key_never_comes_back_out`)
- **011**: `tests/speech/test_external_reading.py` (`test_the_budget_stops_it_before_the_characters_leave`)
- **012**: `tests/speech/test_external_reading.py` (`test_a_model_this_build_cannot_price_locks_the_button_rather_than_reading_free`)
- **013**: `src/vieneu_reader/speech/external/secrets.py`; `tests/speech/test_external_secrets.py` (`test_a_provider_error_that_quotes_the_key_is_scrubbed`)
- **014**: `tests/speech/test_external_reading.py` (`test_a_key_the_service_refuses_is_NOT_saved`)
- **015**: `tests/headless/test_server.py` (`test_voices_come_back_with_ids_and_labels`), `tests/headless/test_server_english.py`, `tests/speech/test_external_reading.py` (`engine` on each voice); `app/tests/voiceShortlist.test.ts` ("ô chọn giọng: …từng engine…", "mỗi giọng thuộc một engine…")
- **016**: `tests/headless/test_server_voxcpm.py` (`test_listed_only_once_on_this_mac_under_their_engine`, `test_a_voxcpm_voice_whose_model_is_gone_is_refused_as_missing`); `tests/speech/test_voxcpm_engine.py`; `tests/speech/test_voxcpm_voices.py` (`test_all_fourteen_voices_speak_vietnamese_only`, `test_a_voice_can_declare_english`); `tests/headless/test_server_voxcpm.py` (`test_a_voice_declared_english_lists_english`, `test_status_counts_the_catalogue_voices`)
- **017**: `app/tests/readingSources.test.ts` ("VoxCPM2 row 1" to "VoxCPM2 row 6"); `app/tests/voiceLibrary.test.ts` ("row: VoxCPM2 follows the six checks of voxcpmRow", "row: an unsupported Mac gets the reason, and Remove only for what is on disk", "row: a missing runtime says so after the meta, and Remove only for what is on disk"); `app/tests/format.test.ts` ("a size that rounds up to 1,000 MB reads 1 GB, never 1.000 MB"); `tests/speech/test_voxcpm_engine.py` (`test_remove_takes_the_weights_and_keeps_the_runtime`, `test_installed_size_counts_the_weights_not_the_runtime`); `tests/headless/test_server_voxcpm.py` (`test_prepare_and_remove_by_name`, `test_status_says_whether_the_weights_are_whole_apart_from_the_runtime`); `tests/speech/test_voxcpm_engine.py` (`test_installed_size_skips_links_and_unfinished_downloads`, `test_remove_waits_for_a_runtime_that_is_starting`)
- **018**: `tests/speech/test_voxcpm_numbers.py` (`test_RE_VOICE_018_every_row_of_the_table`, `…_forms_a_book_really_hands_the_voice`, `…_no_digit_reaches_the_runtime`, `…_text_without_digits_is_byte_identical`, `…_language_is_read_per_sentence_with_the_session_as_fallback`, `…_a_speller_failure_is_logged_and_spells_digit_by_digit`, `…_without_sea_g2p_digits_are_still_spelled`, `…_unicode_digits_are_read_as_numbers`, `…_digits_glued_between_letters_are_spelled`, `…_grouped_phone_numbers_are_read_digit_by_digit`, `…_thousands_groups_stay_amounts`, `…_a_dash_between_numbers_is_spoken`, `…_audio_made_from_digits_is_not_replayed`); `tests/headless/test_server_voxcpm.py` (`test_the_reading_language_reaches_the_voxcpm_engine`, `test_the_cache_keys_voxcpm_audio_on_the_text_it_is_sent`)
- **019**: `app/tests/voiceLibrary.test.ts` ("four libraries in a fixed order, nothing while the status is unknown", "row: not downloaded offers Download, with the download size", "row: the voice count is the live catalogue, Kokoro's six otherwise, VieNeu's left out when unknown", "row: downloaded shows the installed size, Remove, and no Download", "row: with both builds on disk the configured one says In use and the other can be used", "row: a build on disk that is not the configured one can be used even when it stands alone", "row: Kokoro partial resumes or is removed, and says how much is on this Mac", "row: the library being removed says so and offers nothing", "row: a download shows on its own row with Cancel, whatever the others say", "which row a download belongs to: the build it carries, else the configured one", "every button is locked while a reading or an export runs", "the heading names the total on disk and hides it at zero", "the rows' names", "a tab lists the libraries that have a voice for its language"); `app/tests/voiceShortlist.test.ts` ("the English tab has no VoxCPM2 group and no empty heading"); `app/tests/readingSources.test.ts` ("sourcesLine on a Mac with only VoxCPM2 names VoxCPM2 and its voices", "sourcesLine lists the engines in their own order and counts all their voices", "sourcesLine adds the paid voices, and says how to read when nothing does", "librariesJustReady: no earlier status means nothing just arrived", "librariesJustReady reports a library that went from not ready to ready", "librariesJustReady reports the build a precision switch brought in"); `app/tests/engineMessage.test.ts` ("the method name and 'failed' prefix of an engine error is dropped"). Mock cells: see `ux/voices.md`. The component wiring (rows, disabled reason, pages) has no test; it is read from the mock cells.
- **020**: `app/tests/voiceLibrary.test.ts` ("voicesInUse: selected, translation, books (most first), then favourites; unrelated voices left out", "voicesInUse: a voice that is selected and starred carries both reasons, in order", "dialog: the title, the size freed, voices lost and the voices in use, with reasons", "dialog: the plural follows the count in English, a single voice and a single book", "dialog: the first three voices in use by name, the rest collapse into 'and N more'", "dialog: removing the VieNeu build in use with the other on disk loses nothing and names the spare", "dialog: the last library says nothing can read until you download again", "dialog: the last library line holds for VieNeu too, and a paid key or another library cancels it", "dialog: a partial download frees what is on disk, loses nothing, and never claims the last library", "when a remove may switch the build first: only with the other build on disk and the one in use named"); the switch order and the "nothing removed when the switch fails" branch are in `app/src/ui/useModels.ts` (`removeLibrary`) and are read from the `?vieneu=both` mock cell, not tested.
- **021**: `app/tests/voiceShortlist.test.ts` ("the featured pairs are the ones the owner chose", "addFeatured appends the pair in order and never duplicates", "a Mac that never chose starts with the two featured voices of VoxCPM2 alone", "the never-chosen list adds every engine's featured pair to the starting five, in catalogue order"); the effect that adds a pair when an engine first appears is in `app/src/App.tsx` and is read from the mock (`?voxcpm=1` after a VoxCPM2 download).
- **022**: `app/tests/voiceLibrary.test.ts` ("voiceAfterRemoval keeps the voice when it is still listed", "voiceAfterRemoval: the language's remembered voice, else a local one that fits it", "voiceAfterRemoval: the other language when this one has nothing left", "voiceAfterRemoval never picks a paid voice, and is null when nothing can read", "voiceAfterRemoval with no voice in use takes the first fitting one (a first download)").

Catalogue/language/startup policy: `app/tests/readingSources.test.ts`, `app/tests/voiceShortlist.test.ts`; downloads use `app/src/ui/useModels.ts`. Real-model memory/quality targets need separate measured acceptance.

## Change log

- 2026-11-14: RE-VOICE-019/020/021/022 - one "Thư viện giọng" section with the total, a confirm before every Remove (owner: removing must ask), featured voices on the quick picker, and a voice fallback after a removal; RE-VOICE-001/003/017 point to them.
- 2026-11-14: RE-VOICE-018 - no digit of any script reaches VoxCPM2 even when the speller fails (logged, then digit by digit); full-width digits, letter-glued digits, grouped phone numbers, spaced thousands, ISO dates and number/clock ranges are spelled (lane D verification findings 1-5); before, a speller error sent raw digits and "7:30-9:00" was read "seven thirty-nine o'clock".
- 2026-11-14: RE-VOICE-001/017 - VoxCPM2 counts toward first-run and per-language readability by its voices' own languages; its row follows six ordered checks and treats under 1 MB as not on disk; sizes round before choosing MB or GB.
- 2026-11-14: RE-VOICE-003/016 - the build in use can be removed (engine side; the confirm dialog follows), each VoxCPM2 voice declares its languages (all `vi` today, so the English tab lists none), `library.list` rows carry the book's last voice (`voice_id`), `model.status.voxcpm.voices` counts the catalogue.
- 2026-11-14: RE-VOICE-017 - Remove stops a VoxCPM2 runtime that is still starting instead of waiting out the start (up to 3 minutes, past the shell's 30 s); a finished download sweeps cut-off files beside whole weights.
- 2026-11-14: RE-VOICE-018 - VoxCPM2 hears numbers as words in the sentence's language (owner: "tới \"04\" thì Vox đã đọc thành tiếng trung"); before, digits reached its runtime as written. Engine identity `voxcpm2-mlx-2`.
- 2026-11-14: RE-VOICE-005 - the VoxCPM2 runtime is released when idle even for the saved voice (about 7 GB held otherwise); RE-VOICE-017 - `weights_ready` in the status, size skips links and cut-off downloads.
- 2026-11-14: RE-VOICE-016/017 - the VoxCPM2 voices and their row in Voices & models (owner: "nếu user muốn xoá đi thì sao?"); Remove frees the weights, the runtime stays until it has a download.
- 2026-11-13: RE-VOICE-015 - voices grouped and named by engine (owner: "phân chia rõ/minh bạch voice của các engine khác nhau"); before, one "Trên máy" group mixed VieNeu and Kokoro.

- 2026-10-21: audit 21/10: no rule change; the voice panel is titled "Giọng đọc" like its side-column item.
- 2026-10-20: condensed voice/model states and linked translation/export owners; identities unchanged.
- 2026-10-19: repaired the duplicate default/rejected-key identifier.
- 2026-10-15: measured default Adam → Đức Trí; see `../decisions.md`.
- 2026-10-10: introduced requirement evidence annotations.
