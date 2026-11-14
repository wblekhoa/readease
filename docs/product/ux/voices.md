---
id: readease-ux-voices
type: ux
product: readease
title: "ReadEase — Voices and models (UX)"
status: active
updated: 2026-11-15
summary: "How a reader chooses what ReadEase reads with: first-run choices, Voices & models downloads and builds, a language-first voice list with previews and favourites, and paid API voices with key, cost and budget."
tags: [area/voice, stack/react, stack/tauri, surface/macos]
relations:
  specifies: [readease:app/src/screens/Setup.tsx, readease:app/src/ui/ModelPanel.tsx, readease:app/src/ui/VoiceLibrary.tsx, readease:app/src/ui/SourcesHub.tsx, readease:app/src/ui/VoicesPanel.tsx, readease:app/src/ui/ProviderKeys.tsx]
  dependsOn: [readease-logic-voices]
---
# ReadEase — Voices and models (UX)

> Feature master: read this file first to understand how a reader chooses what ReadEase reads with. Deeper rules live in
> `logic/voices.md`.

## Purpose
- Problem: good voices are large downloads or paid services; a reader must choose what to fetch, what to pay for, and
  must never be surprised by a download or a bill.
- Audience: every reader, on first launch and whenever they switch language or voice.
- Success signal: a new reader is reading within one download they chose, and a paid voice never bills more than the
  figure shown before pressing Read.

## Scope
- Included: the first-run screen "Choose how to read, to begin", **Voices & models** (the voice library, API voices
  and keys), the voice list (filters, preview, favourites), Cost and scope for paid
  voices.
- Excluded: speech pacing and chimes (`ux/reading.md`).

## Current truth
- **Three ways to read**: Vietnamese on-device (VieNeu-TTS; *Standard* ~330 MB or *Highest* ~625 MB, or the VoxCPM2
  voices), English on-device (Kokoro-82M, ~330 MB, six American voices), or paid API voices (OpenAI, ElevenLabs) on the
  reader's own key. None is required.
- **First run** lists what this Mac can read with, the same four library rows as Voices & models, each with its size and
  **Download**. **Start reading** is always available and opens the Read home. The screen shows on launch only while
  nothing at all can read.
- **Voices & models** (home screen button and the gear in the control bar) opens with **Thư viện giọng · 4,0 GB trên
  máy** (English: "4.0 GB on this Mac"): one list, four rows (VieNeu Highest, VieNeu Standard, Kokoro, VoxCPM2), the
  total on disk in the heading. Under each name one line: voices and size. A library whole on this Mac has a green dot
  before its name (the dot of the translation row; decorative, the words carry the state) and reads "20 giọng · 626 MB
  trên máy" ("20 voices · 626 MB on this Mac"); one not on this Mac has a dimmer name, no dot, and reads "20 giọng · tải
  330 MB" ("20 voices · 330 MB to download"). Partial, downloading, unsupported, no-runtime and removing rows keep
  their own words and no dot; only a library that is not on this Mac (not downloaded, or unsupported) has the dimmer
  name, the rest keep the normal name colour. A VieNeu build counts as whole, and so gets the dot and "trên máy",
  only when the engine says it is (`whole` in the status); anything else on disk is partial ("Tải chưa xong · 40 MB đã về máy", **Tải tiếp**),
  also when it is the build in use. A row is not downloaded (**Tải**),
  downloading (progress and **Hủy tải** on that row), partial (**Tải tiếp**), ready (**Xóa**; the build not in use
  also **Dùng bản này**; the one in use says "Đang dùng" when the other is on disk), or without a button and with the
  reason when this Mac cannot run it. VoxCPM2 whose weights are whole but whose runtime is still to be downloaded reads as
  partial (**Tải tiếp**), with only what is left to fetch ("Còn 85,7 MB" / "85.7 MB left"). A VieNeu build download that is
  cancelled or fails while the app runs puts the build used before back, with no action from the person, when that
  build is whole on disk; otherwise the engine stays on the partial build and the note asks the person to choose a build in the library
  when another is whole or when the status cannot be read, or says no VieNeu build is ready yet when none is. The sizes shown are the ones the engine reports. Every row button is neutral: the accent stays for one action per screen
  (**Bắt đầu đọc** on the first run). On a Mac with 8 GB of memory or less the Standard row reads "330 MB · Hợp máy
  8 GB" ("330 MB · Suits 8 GB Macs"). Buttons are disabled, with the reason as their title, while a download, a
  removal, a reading or an export runs.
- **Remove always asks.** The dialog names the library, what it frees, how many voices go, and which of them are in use
  (the chosen voice, the translation voice, books last read by it, favourites) - the first three by name, the rest
  counted. Removing the VieNeu build in use switches to the other build first and says nothing is lost; the last way
  to read says nothing can read until a download. **Hủy** is focused and Escape cancels, and either puts the focus back
  on the **Xóa** that opened the dialog; **Xóa** is the danger button. When the switch to the other build fails, one line says nothing was removed; when the engine cannot finish removing, one
  line says it could not finish. **Xóa** in the dialog is locked while a reading, export, download or removal runs. After a
  removal the focus moves to the section heading.
  After a removal the voice in use falls back to another local voice of the language, then of the other language, and
  never to a paid one; with none, Read is disabled and every row offers a download.
- **Featured voices**: a library that arrives adds its featured pair to the quick picker once (VoxCPM2 Bảo Lâm and Thu
  Hà, VieNeu Đức Trí and Ngọc Linh, Kokoro Heart and Michael). Removing a library takes nothing off the stored list:
  its voices are hidden and come back with a download.
- **ReadEase translator** (Translation group): **Tải** while not downloaded, **Xóa** once here; Xóa opens the same
  confirm ("Xóa Bộ dịch ReadEase?", the space it frees, **Hủy** / **Xóa**).
- The settings panel's empty language tab shows the library rows for that language only: the English tab has no
  VoxCPM2 group and no empty heading while its voices declare Vietnamese only.
- **Language first, then voice**: the voice panel asks which language you read in, then shows that language's voices.
  No voice is blocked for the text's language - when the open text is in the other language the app shows one sentence
  and one button suggesting a fitting voice.
- **Translated selections**: The single footer Translate opener includes its chevron and opens an enable switch, target-language settings and matching local voices through the shared picker with preview/favorites; the adjacent Voice settings opens the effective voice and shared speed. A compact scoped translation status/link is also visible in Voice settings and Voices & models. The original voice picker and paid-provider controls are hidden for translated selections; book/Paste settings retain their own voice. Translation setup is in a collapsed Translation options section (see `ux/reading.md`).
- **Voice picker**: the layer is at most 28 rem tall and the list scrolls inside it. With more than 8 voices a search field ("Tìm giọng") is pinned at its top with the focus in it when it opens; Arrow Down goes into the first row and Arrow Up from the first row comes back to the field, Escape empties the query first and closes on an empty one (opened with the mouse, it leaves the focus off the button, so the next Space still pauses the reading; opened with the keys, it returns it there), the field stays where it is while typing, also when the layer opens above the button, and with no match one muted line says "Không có giọng nào khớp" (RE-VOICE-024).
- **Voice list**: filter by language and gender, preview a sample, star favourites (favourites are listed first). A
  sample never starts while something is being read.
- **API voices**: Add key → the provider is asked once; a key it refuses is not saved. The interface can ask whether a
  key is set but never reads it back. The read button shows the cost before it is pressed; the reader can cap how much
  one press reads (scope) and what a session may spend (budget).
- A local voice unused for five minutes gives its memory back; the next reading loads it again.

## Screens and states
| Screen | States | Entry | Exit / next |
|---|---|---|---|
| First run: Choose how to read | nothing installed · downloading (progress + Cancel) · ready | launch while nothing can read | Start reading → Read home (always enabled) |
| Voices & models | library rows: not downloaded · downloading · partial · ready · in use · unsupported Mac / no runtime · removing; low-memory hint; every button disabled while busy | home screen button; gear in control bar | close back |
| Remove dialog | one library: frees · voices lost · voices in use · other build takes over · last way to read | Xóa on a ready or partial row | Hủy (default) / Xóa |
| Voices & models → Translation | checking · can translate / cannot translate yet; Apple Translation always: packs present · packs missing (where to get them) · needs macOS 26; Ollama / LM Studio only when chosen or open: N models · open with none · not open (no port numbers on screen) | below the languages, above API voices | the summary button opens Translation settings |
| Voice list | filtered · previewing · preview blocked while reading · starred | Voice settings → voice row; Change voice | pick a voice (list closes) |
| API voices / keys | no key · verifying · saved · refused (reason + what to do) · offline | Voices & models → API voices → Add key | close back |
| Cost and scope | price shown · scope (chapters) · budget reached · unpriceable model (Read locked) | paid voice selected | Read |
| Language hint | none · "switch voice" · "download the model" | open text language ≠ voice language | reader picks or ignores |

## Flow
```mermaid
flowchart TD
  A[Launch] --> B{Anything can read?}
  B -->|no| C[First run: choose how to read]
  C -->|Download and use| D[Download with progress / Cancel]
  C -->|Add API key| K[Provider verifies key]
  C -->|Start reading| L[Read home]
  D --> L
  K -->|accepted| L
  K -->|refused| C
  B -->|yes| L
  L --> R[Read with chosen voice]
  R -->|paid voice| P[Cost shown on Read button]
  P -->|within budget| R2[Reading]
  P -->|budget reached| X[Stopped before text is sent]
  R -->|local voice| R2
  R2 -->|5 min unused| M[Model memory released]
```

## Reading order
| File | Role |
|---|---|
| this file | current truth |
| `logic/voices.md` | rules + REQ-IDs |
| `PRIVACY.md` | what leaves the Mac with a paid voice |
| `docs/local-voice-model-survey-2026-09.md`, `docs/english-voice-research-2026-09-15.md` | model choice research |

## Change log

- 2026-11-15: RE-VOICE-024 - the Voice picker has a search field for a long list and a maximum height.
- 2026-11-14: RE-VOICE-020 - **Xóa** in the confirm locks while something runs, the message for an unfinished removal says "could not finish", removing the translator locks the rows, and the focus goes to the section heading afterwards.
- 2026-11-14: RE-VOICE-019/021 - the VoxCPM2 row with whole weights says "Còn {size}" instead of an unfinished 3,2 GB download; a cancelled VieNeu build download puts the earlier build back.
- 2026-11-14: RE-VOICE-017/023 - the VoxCPM2 row offers **Tải** or **Tải tiếp** when the runtime is still to be downloaded, and shows ready only when the voices can speak.
- 2026-11-14: RE-VOICE-019 - a VieNeu build cut off partway is partial (no dot, **Tải tiếp**) even when it is the build in use; the dimmer name is only for a library not on this Mac.
- 2026-11-14: RE-VOICE-019/020/021, RE-PLAY-031 - row buttons neutral (one accent per screen), **Tải** for the translator, "330 MB · Hợp máy 8 GB" on the 8 GB row, "{size} trên máy" in the heading, a confirm before the translator goes, focus back on Xóa after Hủy, the mock lists all 14 VoxCPM2 voices.
- 2026-11-14: RE-VOICE-019/020/021/022 - one voice library list with the total, a confirm dialog before every Remove, featured voices on the quick picker, a voice fallback after a removal.
- 2026-11-14: RE-VOICE-017 - a VoxCPM2 row in Voices & models (Download / Remove; the runtime stays).
- 2026-10-20: RE-PLAY-031 - Translation group leads with "ReadEase translator · 1.1 GB" (Download / In use / Remove, progress in the shared download bar); the summary says "Automatic · using ReadEase/Apple Translation".
- 2026-10-20: Translation group: no port numbers; Ollama/LM Studio listed only when chosen or open.
- 2026-10-20: RE-PLAY-030 - Voices & models gains a Translation group that asks each translator and says what it found; ReadEase still downloads none.
- 2026-10-10: created from code and CHANGELOG as of v0.1.21.
