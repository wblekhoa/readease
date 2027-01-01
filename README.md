<p align="center"><img src="assets/readme/cover.en.png" width="100%" alt="ReadEase: Your books, read aloud on your Mac. The reader with the line being read highlighted"></p>

# ReadEase — Thư Âm

**English** · [Tiếng Việt](README.vi.md) · [Installation guide](INSTALL.en.md) · [Website](https://wblekhoa.github.io/readease/en/)

**Free and source-available, for noncommercial use** ([PolyForm Noncommercial 1.0.0](LICENSE)).

ReadEase reads your books and documents aloud on your Mac: EPUB, PDF, Word, Markdown and more, or any text you paste or select. The voices run **on your Mac**, in English and Vietnamese. No API key, no account, and it works offline once a voice is downloaded.

<p align="center">
  <img src="assets/readme/en-library.png" width="400" alt="Library: book covers with reading progress">
  <img src="assets/readme/en-highlight.png" width="400" alt="Reader: a selected sentence with five highlight colours and a note button">
</p>
<p align="center">
  <img src="assets/readme/en-translate.png" width="400" alt="Translate before reading: settings for on-device translation">
  <img src="assets/readme/en-voices.png" width="400" alt="Voices and models: what this Mac can read, with download buttons">
</p>
<p align="center"><sub>Library · Highlights and notes · Translate before reading · Voices. Demo content.</sub></p>

## Download ReadEase

### [Download ReadEase 0.1.30 for Apple Silicon Macs - 131 MB](https://github.com/wblekhoa/readease/releases/download/v0.1.30/ReadEase-0.1.30-arm64.dmg)

Open the `.dmg` and drag **ReadEase** into **Applications**. The app is signed and notarized by Apple, so it opens like any other. There is also a [.zip](https://github.com/wblekhoa/readease/releases/download/v0.1.30/ReadEase-0.1.30-arm64.zip) (122 MB). When a new version is out, the app tells you. Other versions: [Releases](https://github.com/wblekhoa/readease/releases).

### Pick a voice

The first screen, **Choose how to read, to begin**, lists the voices. Only what you pick is downloaded, and you can add or remove voices later in **Voices & models**.

| You want to read | Voice | Download |
| --- | --- | --- |
| English | Kokoro, 6 American voices | 330 MB |
| Vietnamese | VieNeu *Standard*, 20 voices | 330 MB |
| Vietnamese, best quality | VieNeu *Highest*, about 11 % slower | 625 MB |
| Vietnamese, storytelling voices | VoxCPM2, 14 voices. Needs 16 GB of memory; the first sentence can take a minute | 3.3 GB |
| Either, with a paid voice | ElevenLabs, with your own API key | none |

### System requirements

| Requirement | Details |
| --- | --- |
| Mac | Apple Silicon (M1 or newer). Intel Macs are not supported |
| macOS | macOS 15 or newer |
| Memory | 8 GB works; 16 GB is smoother with both languages |
| Disk | About 290 MB for the app, plus the voices you pick |
| Internet | To download the app and voices, and to check for updates |

Permissions and troubleshooting: [INSTALL.en.md](INSTALL.en.md).

## What it does

- **Library.** Open EPUB, PDF, Word, RTF, ODT, Markdown, HTML and TXT files, or bring books from Apple Books. Your place is saved.
- **Read from any paragraph.** Press ▶ beside a paragraph and ReadEase reads on, into the next chapter too. Or select a passage and hear only that.
- **Highlights and notes.** Five colours, a note on any passage, and all of it copied out as Markdown.
- **Read a book in translation.** ReadEase translates chapter by chapter, with the translation under each paragraph. The translator runs on your Mac.
- **Read a selection in any app.** Select text in a browser, PDF or email and press **Option-Command-R**. Press it again to stop.
- **Paste text.** Up to 100,000 characters. Save the result as a WAV file with subtitles.
- **Audiobook export.** Turn chapters or a whole book into an M4B file with chapter marks and the cover.
- **Natural pauses.** Headings, lists and chapters get their own rhythm. Citations and long footnotes are skipped or shortened, as you prefer.
- **Pronunciations.** Tell it how to say a name or an abbreviation.
- **Figures in EPUBs.** Pictures appear in reading order, and the voice tells you when to look.
- **History.** Replay text you pasted or selected. Kept for 30 days by default, and you can switch it off.
- **English and Vietnamese interface.**

## Using ReadEase

**Read a book.** Open **Library**, choose **Open a book or document** or drag a file in, then press ▶ beside a paragraph. Voice and speed are in the bar at the bottom.

**Read a selection in any app.** The first time, allow ReadEase in **System Settings > Privacy & Security > Accessibility**. ReadEase copies the text you selected, then puts your clipboard back. It reads only when you press the shortcut, and refuses text that a password manager marks as secret.

**Move notes between copies of a book.** **Move notes** copies your Apple Books highlights and notes to another copy of the same book. You see a preview first. It only adds notes, and only in chapters that are identical in both copies. Close Apple Books before copying. A backup goes to `~/Library/Application Support/VieNeu Reader/AppleBooksBackups/`. If Apple Books syncs with iCloud, the notes appear on your other devices too.

## Privacy

- With the on-device voices, **your documents never leave your Mac**. No account, no ads, no tracking.
- Paid ElevenLabs voices are off until you add your own key. The passage being read then goes straight to ElevenLabs. The price is shown before you press Read, and you can set a spending limit.
- Documents, progress, notes and voices live in `~/Library/Application Support/VieNeu Reader/`. Updating the app keeps them.

Details: [PRIVACY.md](PRIVACY.md).

## Current limitations

- Scanned PDFs need OCR first. Password-protected PDFs and EPUBs with DRM do not open.
- The EPUB reader does not reproduce fixed layouts, complex tables or interactive pictures.
- The on-device voices speak English and Vietnamese only.

## Local development

Contributors should use the project’s locked `uv` environment and Python 3.13:

```bash
git clone https://github.com/wblekhoa/readease.git
cd readease
uv sync --locked --managed-python --python 3.13
./scripts/verify.sh
```

`uv.lock` is the dependency source of truth. Do not commit model weights, copyrighted documents, generated audio, databases, caches or user data. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Troubleshooting

1. If voice setup fails, check the internet connection and click **Try again**.
2. If an import was interrupted, open the same file again. ReadEase never deletes the original.
3. Still stuck? Open [an issue](https://github.com/wblekhoa/readease/issues). For a crash, keep the newest report from `~/Library/Logs/DiagnosticReports/`.

## License

First-party source, documentation and application framework are available under [PolyForm Noncommercial 1.0.0](LICENSE) for permitted noncommercial use. ReadEase, modified versions or products based on this first-party framework may not be commercialized without a separate written license from the applicable copyright owner. This is source-available software, not an OSI-approved open-source license.

VieNeu, MOSS and other dependencies retain their own licenses. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), [`legal/`](legal/) and [PRIVACY.md](PRIVACY.md). Every source/app build carries the static provenance ID `READEASE-THU-AM-NC-2026-01`; it contains no user information, makes no network connection and performs no tracking.
