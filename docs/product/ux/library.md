---
id: readease-ux-library
type: ux
product: readease
title: "ReadEase — Library (UX)"
status: active
updated: 2026-11-15
summary: "How the ReadEase Library shelf works: importing PDF and EPUB by button, drag-and-drop or Apple Books, refusal feedback, removing a book while keeping the original, and per-book reading progress."
tags: [area/data-import, area/book, stack/react, stack/tauri, surface/macos]
relations:
  specifies: [readease:app/src/screens/Library.tsx, readease:app/src/screens/AppleBooksPanel.tsx]
  dependsOn: [readease-logic-library]
---
# ReadEase — Library (UX)

> Feature master: read this file first to understand the current behaviour of the library. Deeper rules live in
> `logic/library.md`.

## Purpose
- Problem: a reader needs their own EPUB/PDF files in one place, with their place in each remembered.
- Audience: anyone who reads books or documents in ReadEase.
- Success signal: a file goes from Finder (or Apple Books) to a readable book in one step, and opens where it was left.

## Scope
- Included: the Library shelf, importing by button or drag-and-drop, importing from Apple Books, removing a
  book, per-book reading progress and per-book reading language.
- Excluded: the reader itself (`ux/reading.md`), Move notes between Apple Books copies (Transfer screen), Read a
  selection (External screen).

## Current truth
- The main window starts at 1280×820 logical pixels when no saved frame exists, capped to the display work area.
  Subsequent launches restore the reader's chosen size and position; the 960×600 minimum remains unchanged.
- Read is the default tab; Library remains the dedicated shelf in the side column, alongside Paste text and Read a selection, with Move notes under Tools. It shows
  covers, titles and reading progress; the books being read also appear in the side column.
- **Open PDF or EPUB** (or dragging files onto the window) imports text-based PDFs and reflowable EPUBs. The app copies
  each file into its own library folder; the original is left untouched. Importing the same file again focuses the
  existing book instead of adding a second one. Feedback says how many documents were added, or why a file was refused
  (not a PDF/EPUB, too large, no text layer, encrypted, damaged).
- **Paper covers** (23/10, owner: "hướng A · Trang giấy, font không chân, random màu thông minh"): a document with no
  cover of its own (Markdown, Word, RTF, ODT, HTML, text - not EPUB/PDF) is drawn as a sheet of tinted paper: its format
  in small caps at the head, its title in the app's sans, its first four chapter names numbered (or a few ruled lines
  when it has none), the chapter count at the foot and a folded top-right corner. The tint is one of eight DS paper hues
  (`--fill-{hue}-matte` with `--text-color-{hue}-stress` ink): the same document always gets the same one (a hash of its
  id), and two documents side by side on the shelf never share one.
- **From Apple Books** opens a sheet listing the Apple Books shelf; books that cannot come in (too large, DRM) are dimmed
  with the reason first on the line. While macOS has not granted Full Disk Access the sheet hides "Sync all" and shows
  one row: a lock, one short line and one button (**Mở Cài đặt** / Open Settings) that opens that System Settings
  pane and, in the installed app, a small floating panel beside System Settings with the app icon to drag into the list
  (**Kéo ReadEase vào danh sách** / Drag ReadEase into the list; it follows the window and closes with it); a dev build
  shows ReadEase in Finder instead. The sheet notices the grant by itself (on focus and every
  1.5 s) and shows the normal sheet with the note **Đã cấp quyền.** / Access granted. If it is still refused after the
  person has been to Settings and come back, the row adds one quiet **Khởi động lại** / Relaunch button (some Macs apply
  the grant only after a restart); with a reading playing, the first press says so and the second goes ahead. After a
  restart the sheet opens once (RE-LIB-012, RE-LIB-013). "Not found" appears only when Apple Books data is really absent.
- Removing a book deletes its library entry and the app's own copy, never the file the reader imported from.
- Library data lives in `~/Library/Application Support/VieNeu Reader/` (the folder name predates the ReadEase name and is
  kept so upgrades keep the library).

## Screens and states
| Screen | State ID | States | Entry | Exit / next |
|---|---|---|---|---|
| Library (shelf) | state:library/empty · state:library/ready · state:library/error | empty · books listed · importing · import feedback (added N / refused with reason) · the list could not be opened ("Không mở được thư viện"; files on the Mac are untouched) | side column "Library" | open a book → Reader |
| Open PDF or EPUB (system file dialog) | — | open · cancelled | button on the shelf | shelf with feedback |
| Drag and drop | — | hover with count of readable files · drop | files dragged over the window | shelf with feedback |
| Apple Books sheet | — | loading · list · searching · item not importable (dimmed + reason) · importing · summary · not permitted (message + System Settings button) | "From Apple Books" | sheet closes → shelf |
| Remove book | — | confirm · removed | book's menu on the shelf | shelf without the book |

## Flow
```mermaid
flowchart LR
  %% node A state:library/ready
  %% node F state:library/ready
  %% node I state:reader/ready
  A[Library shelf] -->|Open PDF or EPUB / drop file| B{Supported and readable?}
  B -->|no: wrong type, too large, no text layer, encrypted| C[Feedback with reason]
  B -->|yes, already in library| D[Focus existing book]
  B -->|yes, new| E[Copy into library folder]
  E --> F[Book on shelf]
  D --> F
  A -->|From Apple Books| G[Apple Books sheet]
  G -->|importable| E
  G -->|DRM or too large| H[Dimmed with reason]
  F -->|open| I[Reader at saved place]
  F -->|remove| J[Entry and app copy removed; original kept]
```

## Reading order
| File | Role |
|---|---|
| this file | current truth |
| `logic/library.md` | rules + REQ-IDs |
| `README.md` § What it does, § Current limitations | public description |

## Change log
- 2026-11-15: Apple Books sheet - a floating drag helper beside System Settings (RE-LIB-014); evidence: `app/src-tauri/src/access_helper.rs` placement tests; the drag itself needs a real Mac.
- 2026-11-15: Apple Books sheet - a grant shows the normal sheet with a short note; Relaunch only after a trip to Settings; evidence: dev mock `?apple=denied` (`window.grantAppleBooks()` or a relaunch stands in for the switch; `&reading=busy` for the question), `app/tests/appleBooksAccess.test.ts`.
- 2026-11-15: Apple Books sheet - the not-permitted state carries a button to the Full Disk Access pane; evidence: dev mock `?apple=denied` (throws the shell's real wording), `app/tests/i18n.test.ts`, `app/tests/engineRefusal.test.ts`.
- 2026-11-09: rows cite the state IDs from the registry ([app-states contract](../contracts/app-states.md)).
- 2026-10-21: RE-LIB-011 - Open / drop / Finder accept EPUB, PDF, Word (.docx, .doc), RTF, ODT, Markdown, HTML and TXT; the picker is named "Books and documents"; the badge shows the format (DOCX, MD…). ReadEase registers as an alternate viewer for .docx/.doc/.rtf/.odt/.md only - not for .txt or .html, which every Mac has many apps for.
- 2026-10-10: created from code and CHANGELOG as of v0.1.21.
