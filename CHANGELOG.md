# Changelog

Notable changes to ReadEase — Thư Âm. Versions follow the app's own version;
each Release names the exact commit it was built from in `CFBundleVersion`
(`<version>+<git sha>`).

## 0.1.30

- Fourteen more Vietnamese voices, optional: VoxCPM2, made for
  storytelling, with older, younger, northern and southern voices. One
  download of about 3.3 GB under Voices & models brings all of them, and
  they run on your Mac. They need Apple silicon and 16 GB of memory. The
  first sentence after installing can take up to a minute, and the app
  says so.
- One voice library: every voice pack is listed with its size. A download
  that was cut off can be resumed, and removing a pack asks first.
- The voice list has a search field and no longer runs the height of the
  window.
- Apple Books: without Full Disk Access, ReadEase now says so and opens the
  right page of System Settings, instead of saying Apple Books has no data.
- The speech runtime's own usage reporting is switched off.
- The menu bar icon is one colour, like the other menu bar icons.
- Installing by dragging ReadEase to Applications works again. On macOS 27
  a copy of 0.1.29 made that way could be refused as "damaged": Finder
  rewrote the accented names of sample files the app did not need. Those
  files are gone.

## 0.1.29

- Menus no longer get cut off at the bottom of the window. The import
  and sync menu beside "Đồng bộ" in the Apple Books window opened
  downward past the window's edge; every menu now opens on the side
  that has room, and stays inside the window. The same rule places the
  voice list.

## 0.1.28

- A voice on this Mac reads on into the next chapter again, instead of
  stopping at the end of each one. Only a paid voice stops where the
  scope you chose ends.
- Paid voices: ElevenLabs v4, their audiobook model with Vietnamese, is
  offered and is the default ElevenLabs model. A voice saved with v4
  Turbo or Flash keeps its model and its price. The app's default voice
  is still the one on this Mac.
- OpenAI voices are gone. OpenAI switches the speech models ReadEase used
  off on 6 January 2027, with no replacement that reads a page. A saved
  OpenAI voice no longer reads and sends nothing; the reader asks you to
  pick an ElevenLabs voice or a voice on this Mac. A saved key can still
  be deleted.
- Clearer reading of structure and symbols, in both languages: step
  arrows and breadcrumbs ("Khám phá > Xác định", "A → B") read as "tới" /
  "to" instead of "lớn hơn"; list separators (| • ·) are a short pause;
  figure numbers read as numbers ("Hình 2.8", "Bảng 1.10"); times and
  ranges ("9:00–17:00"), star ratings, ⌘/Ctrl, minus signs, "2x",
  "1920×1080", "~30" and hashtags read naturally; the English voice reads
  units, degrees, email addresses and comparisons as words and drops
  stray symbols and emoji instead of inventing a word for them.
- A quote box's capitalised title is read apart from its text, and a
  quote of several paragraphs becomes several quote blocks. **Books
  already in the Library need to be imported again** to get the split.
  The text on the page does not change.
- Dependencies with published security fixes are updated (Pillow 13,
  certifi, brotli, msgpack, filelock, rustls, cookie, vite).

## 0.1.27

- The window no longer opens bigger than the screen. On a desk with a
  Retina panel next to a regular monitor, its saved size could come back
  doubled and keep growing; it now reopens inside a screen, and a size as
  big as the screen resets to a comfortable default, centred.

## 0.1.26

- Clicking a paragraph no longer starts reading, so a click to select or
  place the caret never sets the voice off. Hover a paragraph (or a part
  in Read a selection) and press the ▶ in its left margin to read from
  there.
- A panel opened while the highlight bar is up now sits on top of it.
- Documents without a cover of their own (Markdown, Word and other text
  files) get a paper cover: their format, title and first chapter names on
  a sheet of tinted paper with a folded corner. Each document keeps its own
  colour, and two side by side never share one.

## 0.1.25

- Settings have pages of their own: Voice, Translate before reading,
  Pronunciations and Voices & models open in the main window from the side
  column, like SpeakEase, instead of a sheet over a dimmed window. The
  buttons in the bottom bar still open them as popovers while reading.
- Each group of settings is a light grey card without an edge, with dotted
  lines between its rows; a model download shows at the top of Voices &
  models, where it stays in view.
- The dimming behind a sheet is a neutral dark instead of a blue one.
- The switch-mode button left of a screen's title is gone: the side column
  lists every screen and setting, and keeps its own button when folded.

## 0.1.24

- Highlights and notes in the Reader. Select words in a book and a small bar
  appears over them: pick one of five colours to keep the highlight, or
  Note to keep it and write a note on it. Press a highlight to edit its
  note, remove it or change its colour. Highlights made in ReadEase stay on
  this Mac and an Apple Books sync never removes them; Books' own keep
  Books' colour. The Notes tab can copy a book's highlights and notes as
  Markdown.

- Paste text is easier to see and use: the words go on a sheet of their own
  colour, the count and Clear sit under it, and Export audio moved to the
  bottom bar beside Read text. The "Reading…" capsule no longer covers the
  page's buttons, and the recents list no longer scrolls sideways.

- Quieter History dialog, Translation options laid out like the rest of
  the panel, and the side column's groups set apart by space instead of
  lines.

- Faster: a book starts speaking at once when you press Read (its words are
  prepared while the page opens), a translated book starts after its first
  few paragraphs instead of the whole chapter, and ReadEase's own translator
  is started as soon as you open a screen that translates.

- Translate before reading now works for books in the Library too. Switch
  on "Library" in Translation settings: a book is translated a chapter at a
  time as you listen, read with the translation voice, and each paragraph
  shows its translation underneath. Translations are kept on this Mac per
  book, so a chapter is never translated twice, and go when you remove the
  book.

- Search results are easier to read on light paper: the highlight on each
  match is a paler yellow, with the text clear on it.
- Deleting all history, or clearing the Read a selection list, now asks
  first.

- More files can be read: besides EPUB and PDF, the library now takes Word
  (.docx, .doc), RTF, OpenDocument (.odt), Markdown, HTML and plain text.
  Headings become chapters; a typed-up file with lines like "Chương 3"
  gets its chapters too. Text files must be UTF-8 or UTF-16.
  `.markdown`, `.htm` and `.text` are accepted too, and a numbered chapter
  line may carry its title after a space ("Chương 1 Hà Nội").

- ReadEase has its own translator. In Voices & models → Translation,
  download the ReadEase translator (about 1.1 GB, once) and English ↔
  Vietnamese translation runs on this Mac with no Apple language packs or
  other apps. The new Automatic setting uses it once downloaded and Apple
  Translation until then.

- Voices & models now has a Translation section: it says whether
  translation can work right now, and for Apple Translation, Ollama and
  LM Studio what is on this Mac (language packs, models, server running)
  and how to fix what is missing.

- Translate before reading now works for pasted text too. In Translation
  settings, switch it on for Read a selection, Pasted text, or both. A
  translated paste is translated whole, then read with the translation voice;
  the box keeps what you pasted and the translation shows underneath. Export
  audio saves what you heard: the translation, in the translation voice.

- Read home is simpler: three ways to start, then one list of what you
  read recently, one line each; voice and translation settings stay at the
  bottom.

- New app icon: two flat wave strands on the ReadEase blue, simpler and
  clearer at small sizes, matching the family style of SpeakEase.
- Pasted text and scanned selections (with their translation) are now kept
  in a history on this Mac, so you can reopen and read them again after
  quitting. Open History on the Paste or Read a selection screen to delete
  one, delete everything, choose how long to keep them (7, 30, 90 or 365
  days, or until deleted) or switch history off. Audio is never kept, and
  nothing is sent anywhere.

- The Vietnamese voice says "100m²" as "một trăm mét vuông" (it dropped
  "vuông"), "8h-17h30" as "tám giờ đến mười bảy giờ ba mươi phút", "T2-T6"
  as "thứ hai đến thứ sáu" (it spelled "tê hai tê sáu"), and "$20" or
  "3,5 tỷ USD" in đô la instead of letters. The page keeps what is written.
- Add Read as the default home, with file/text/selection entry points, recent content from History and the library, and shortcuts to existing reading settings.

- Prepare software updates in the background with a sidebar notice and non-modal details. Continue using ReadEase during download; install only when quitting or explicitly restarting, with export guards and visible retry paths.

- A side column (⌥⌘S) holds navigation and settings: Voice, Translate before reading, Pronunciations, Voices & models.

## 0.1.23

- Build the native translation bridge with the macOS 26 SDK in CI and protect
  async replies with a lock across supported Swift compiler versions.

- Translate a scanned selection before reading it, with Apple on-device translation
  (macOS 26+) or local Ollama/LM Studio. Choose Vietnamese or English and a matching
  local voice. Translation is opt-in; Stop/new playback cancels pending work.
- Group selection history into separate capture blocks with timestamps, translated
  speech first and an expandable original. Improve spacing, soft card shadows,
  header hover targets and gradient masks at scrolling edges.
- Use a solid reading underline and a small blue Pause/Resume button in the margin,
  consistently in selection captures and document detail. Sentence height and text
  width stay unchanged. Balance page margins and keep both page-turn buttons clickable.
- Put Translate beside Voice in the selection footer. Matching local voices use
  the shared picker, while source/provider/model settings stay in Translation options.
  Voice settings and Voices & models show the current translation status.
- Add a native floating Pause/Resume, sentence-progress and Stop controller for
  selection or hidden-window reading. Repeating the shortcut toggles the same live
  selection; a new selection replaces it. Refine capsule size, hover and transparent
  corners without an extra webview.
- The reading menu-bar icon now opens localized status and controls: current
  sentence, Pause/Resume, Stop and Open ReadEase, including voice preparation.
- Default new windows to 1280×820 within the display work area; retain saved frames.

## 0.1.22

- Patch urllib3 and source-map-js to their security-fixed versions.

- The Reader shares the Library’s collapsible sidebar. Hover Contents, Notes or
  Search in the folded rail to use the matching floating panel without moving
  the page; it stays while the pointer or keyboard focus is inside. Expand
  preserves a search query and selected result. Consistent panel spacing,
  scrolling and mutually exclusive Reader settings keep the workspace clear.

- Export a chapter range or a whole book as an M4B audiobook with chapter marks,
  available cover and AI-speech metadata, using an on-device voice. Browse or
  minimise while it runs; the app-wide receipt shows voice generation, loudness
  normalisation, file encoding, elapsed time and Cancel. Playback waits. Closing
  the window minimises during export; Quit offers to keep exporting or cancel
  first. Completion/error requests Dock attention when the window is in the
  background. Audio is staged on disk and processed in bounded batches; failed
  or cancelled exports leave an existing destination unchanged.

- In footnotes and references the Vietnamese voice says "Nxb." as "nhà
  xuất bản", "Sđd" as "sách đã dẫn", "Tlđd" as "tài liệu đã dẫn" and
  an imprint's "H.:" as "Hà Nội" - before, they were spelled out.
- The Vietnamese voice says "OK" as "ô kê" instead of spelling it "ô ca".
- Help › Report a Problem or Suggest… opens the bug form with the app's
  build and the Mac's macOS version and chip already filled in, so a
  report no longer starts with looking them up. Nothing from your
  documents goes into it.
- A new install reads with Đức Trí instead of Adam, and Đức Trí replaces
  Thái Sơn among the five voices the switcher starts with. Listened back
  by a speech recogniser, Đức Trí was heard exactly on 96 % of short
  headings (Adam 64 %, Thái Sơn 31 %) and made the fewest word errors on
  longer passages. A voice you already chose, and each book's voice, stay.
- The Vietnamese voice reads "ThS." as "thạc sĩ", "TP. Đà Nẵng" as
  "thành phố Đà Nẵng", "tr. 45" as "trang 45" and "Q1/2025" as "quý 1
  năm 2025" - before, the first two left a full stop in mid-sentence,
  the third was read as letters and the quarter as "quý một hai không hai
  lăm". The page and subtitles keep what is written.
- Short sentences of one to three words - a heading such as "Mở đầu.",
  "Kết luận." or "Hình 3.", a reply such as "Vâng." - are read more
  steadily in the on-device Vietnamese voice: fewer wrong tones, repeats
  and slipped first sounds. Listened back by a speech recogniser over
  180 renders, the share heard exactly rose from 61 % to 71 %.
- Review sentences: after an export, listen to each sentence as it is in
  the file and say again the ones that came out wrong - a short title, a
  name - with the Vietnamese voice; Save file writes the WAV and subtitles
  anew, later subtitles moving with the new takes. The takes wait in a
  nameless temporary file until Done, a change to the text, another
  export or quitting.

- Pronunciations: in Voice settings, write a word as it appears and how it
  should be said ("ReadEase" → "rít ít", "AI" → "ây ai"). Every reading -
  books, pasted text, a selection, an export - says it that way from the
  next press of Read; whole words only, any case, the longest phrase first.
  The page and subtitles keep the word as written.
- While an export runs, every read button waits for it, and a paragraph
  click does nothing; with a paid voice whose price could not be fetched,
  Export says so instead of only greying out.

- Paste text can be exported as audio: Export audio, beside the character
  count, saves a WAV where you choose, with subtitles (`.srt`) beside it -
  the same voice, rests and speed as reading aloud, set to -14 LUFS for
  video with a gentle limiter keeping peaks under -1 dBFS. Subtitles show
  the words as written, one per sentence, long sentences split into even
  lines. The WAV's metadata says the speech is AI-generated and which voice
  made it. Nothing else of the text is kept; Cancel leaves no file.

## 0.1.21

The folded side column names its icons on hover and opens from the top;
dragging its edge eases between the rail and the column; the open column
carries the ReadEase mark; the interface starts in the Mac's language.
Installs over 0.1.20, or lets 0.1.20 install it.

- In the folded side column every icon and cover names itself on hover,
  beside it, with the app's own help tag (the browser's `title` never
  showed in the window).
- The interface starts in English, or in Vietnamese when Vietnamese is
  the Mac's first preferred language (System Settings › General ›
  Language & Region), until a language is picked in the app. A language
  already picked stays.
- The open side column leads with the app's name - its icon beside
  "ReadEase", "Ease" in the brand blue - the same mark SpeakEase carries.
- In the folded column the switch that opens it sits at the top, under
  the window's buttons, instead of at the foot.
- Dragging the column's edge across the line eases it to its new state -
  the rail opening out to your hand, the column settling back to the rail
  - and the content cross-fades, instead of jumping.

## 0.1.20

The side column folds to a rail of icons and its edge folds and unfolds
it; the reading status floats above the control bar; pasted Markdown reads
as meant; voices can be previewed and starred from the Voice list; a local
voice gives its memory back after five quiet minutes, so an 8 GB Mac has
room; ElevenLabs reads with eleven_v4_turbo. The app has a new bundle id:
installs over 0.1.19, or lets 0.1.19 install it, and asks once for
Accessibility again.

- The app's bundle id is now `com.wblekhoa.readease` (it named a company
  the app has nothing to do with). The library, notes, voices, models and
  settings stay where they were; the window's size and place and the
  interface's own storage are copied over on the first launch. macOS ties
  the Accessibility permission to the id, so Read a selection asks for it
  once more after this update.
- On the home screens the folded side column becomes a rail of icons -
  Library, Paste text, Read a selection, Move notes, the books being read,
  Voices & models and the theme - instead of leaving the page. Inside a
  book it still folds away entirely. Folded at home, the toolbar keeps
  only the language.
- The column's edge folds and unfolds it: pull the rail's edge out and the
  column opens at the width you let go at; push an open column's edge in
  past its narrowest and it folds. It snaps at the halfway line while you
  drag, so you see where it will land. Double-click the folded edge to
  open it.
- A local voice (Vietnamese or English) nobody has used for five minutes
  gives its memory back; the next reading loads it again. On a Mac with
  8 GB or less, Voices & models suggests the Standard build of the
  Vietnamese voice.
- ElevenLabs voices read with `eleven_v4_turbo` by default (it got
  Vietnamese tones right where `eleven_flash_v2_5` did not), at its own
  price.

- Reading status now floats in a capsule just above the shared control
  bar in Reader, Paste text and Read a selection. Preparing, reading and
  paused states use the same capsule, with return-to-source and
  return-to-reading actions inside it; it steps aside while a panel is
  open over the bar, and stopping removes it. The selection callout and floating
  Reader follow button no longer compete with the content.
- Paired Markdown bold markers (`**words**` or `__words__`) are omitted
  from speech in Vietnamese and English, including selections split into
  several reading parts. The captured text and resume positions stay as
  written; estimates count the same cleaned text sent to the voice.
  Code spans, escaped markers, incomplete bold and powers such as
  `2**10` remain literal.
- Pasted and scanned text now reads its Markdown as meant: italic,
  bold-italic, nested emphasis and strikethrough read their words; links
  and images read their text, not the address; headings, quotes, bullets,
  task boxes and table rows lose their markers (a row reads "An, 7");
  rules, table separators and link definitions are silent; code loses its
  backticks and keeps its content. Books keep only the bold rule.
- Pasted text no longer folds a lowercase line into a Markdown heading,
  code fence or rule above it, so those lines stay their own parts in
  Paste text as well as in speech.
- The Voice choice in Voice settings can play a sample and star a voice
  from the list itself: each row is the voice (pick it, and the list
  closes), a Preview button and a star - the voice list's own two
  buttons. Grouped as before (Favorites, On this Mac, API); a star changes
  the star and the rows regroup the next time the list opens. Closing the
  list stops a sample, and no sample starts while something is being read,
  which the list says. In a short window it opens over its own button,
  the voice in use level with it, instead of scrolling in a sliver. The
  keyboard: arrows up and down keep the column, Tab stays inside, Escape
  closes the list and not the panel.
- Motion that feels like the Mac's and costs nothing: a segmented row's
  pill - appearance, reading language, the side column's tabs - slides and
  resizes to the option chosen on a spring (there in about 170 ms,
  settling a touch past) - a side-column tab's name fading in as the pill
  arrives - and a switch's knob moves on the same spring.
  The Voice list grows out of its button like the other popovers, and a
  star bounces when it is set - never when a list opens with it on. All
  CSS on the compositor, no animation library, and nothing new moves
  while the voice reads. Reduce Motion turns the springs and the bounce
  off.
- Icon buttons show the colour they were given. Their own resting grey
  had been winning over every colour set on them, so a button whose
  panel is open never looked pressed, the pause button in the reading
  bar was as grey as the buttons around it, and a playing sample's Stop
  never turned blue. All of those now show.
- In the English interface a voice is described in English everywhere:
  the Voice row in Voice settings, and the footer chip when two voices
  share a name, said the voice engine's own Vietnamese words ("Nữ · Mỹ").
- The update sheet in the English interface gives the release date in
  English and shows the English half of the release notes - it showed the
  Vietnamese half, dated in Vietnamese. In either language the notes no
  longer show markdown's backticks, they can be scrolled from the
  keyboard, and a failed check's long web address wraps inside the sheet
  instead of running past its edge.
- Clicking an icon button puts its tooltip away until the pointer leaves,
  as the Mac's help tags do: it could come back over the sheet the button
  had just opened (the gear for Voices & models). Voice settings,
  Voices & models and a paid voice's Cost and scope also let go of the
  focus after a click, like the other buttons that open panels.
- In the Apple Books sheet, a book that cannot come in (too large, DRM)
  stands back by its cover and title only: dimmed as a whole, its reason
  was too faint to read comfortably. The reason now comes first on its
  line, so a long one is no longer the part the ellipsis cuts.
- A paid voice's cost reads the way the interface's language writes it.
  In English the panel and the read button said "$0,04", "11.800
  characters" and "1 chapters"; they now say $0.04, 11,800 characters
  and 1 chapter. In either language the day the price was quoted is
  written out (10 September 2026) instead of 2026-09-10.
- The English interface agrees with its numbers wherever a count can be
  one: 1 highlight, 1 result, 1 chapter, 1 voice, "Added 1 document",
  "The other 1 is not copied" - it said "1 highlights" and the like.
- Move notes reports a copy that worked, or a book with nothing to copy,
  as news in the plain text colour. Every outcome was shown in red and
  announced as an alert, the same as a failure. In the preview, a note
  already in the other copy stays readable: its whole row had been
  dimmed below comfortable contrast.
- When a reading cannot start - no credit, no connection, a blocked
  account - the line saying why is no longer covered by the preview of
  where the reading would start. The preview reopened on its own the
  moment the reading was refused; it now closes when you press read and
  opens again when the pointer comes back.
- Opening a note to edit it puts the cursor at its end, so what you type
  is added to the note. It went in front of the words already there.
- A key the provider turns down says what to do in the form itself: a
  wrong key asked you to check it "in the voice settings" - where you
  already were - and a lost connection to "press read again". They now
  say to paste the key again, or to press Save again.
- In the search list the words that match are dark on their yellow, in
  both themes. They took the row's grey and were hard to read on it.
- Pasted text past the limit: the character count and the line saying
  to trim it no longer run together - they read "charactersLonger than
  the limit".
- After an import or sync from Apple Books, the sheet's summary of what
  happened is shown whole on up to two lines. In a small window it was
  cut off mid-word.
- Searching the voice list or the Apple Books sheet no longer moves the
  search box while you type: each shrank with its matches and the box
  slid with it. It stays where it was until the search is cleared.
- In the dark theme the blue button (Continue, Save, Copy across…) goes a
  shade deeper under the pointer instead of lighter, so its label stays
  easy to read: on the lighter blue it had dropped to 3.3:1.
- A model download shows its progress and its Cancel where you can see
  them - at the foot of Voices & models, and on the first-run screen
  with the way into the library. In a small window they sat below the
  rows, out of view, while every other button was locked. The download's
  progress line is also in English in the English interface; it showed
  the voice engine's Vietnamese.

## 0.1.19

Hear where a chapter starts and where a section does; search results and
notes no longer pull the page back; favourite voices come first. Installs
over 0.1.18, or lets 0.1.18 install it.

- A search result, a highlight or a note stays on the page while the
  voice reads on. Picked mid-listen, it took the page there and the next
  sentence pulled the page back to the voice; now the page stays where
  the reader went, and "Về chỗ đang đọc" brings it back.
- Change voice in the reading bar, and Manage voices in Voice settings,
  show a person with a turning arrow instead of a speaker: in a player's
  bar a speaker reads as volume.
- A voice can be starred in the voice list, and a starred voice stands
  first wherever voices are listed: in a Favorites group at the top of the
  voice list (regrouped the next time the list opens, so no row jumps
  under the pointer), first in the Voice select and in Change voice. The
  switch beside it still decides which voices those two offer. Stars are
  kept across launches.
- A new chapter opens with the long sound only a part had until now, and
  a first-level section (1.1, 1.2 ...) with a short, soft sound of its
  own: the first moment of the chosen chime, quieter. A part and a chapter
  now sound the same; deeper sections keep the rest a title gets, and a
  section whose title stands right under its chapter's rings once, with
  the chapter.
- In a scroll, a jump far down the document - a search result, a note,
  a line of the contents - lands where it was aimed. Pictures above it
  loaded on the way and pushed the page down, so the first jump through
  them could stop short with the result out of sight; each picture now
  keeps its room before it arrives.

## 0.1.18

Two things that were in the way while listening: the Speaker row now
names the device the voice is on, and the Change voice menu in the
reading bar opens where it can be seen. Installs over 0.1.17, or lets
0.1.17 install it.

- The Speaker row in Voice settings names the device the voice is on.
  When the Mac's output changed while ReadEase was open - headphones
  connected, another speaker chosen - the voice moved with it, but the
  row kept naming the old device until the app was restarted.
- The Change voice menu in the reading bar opens upward. The bar sits at
  the bottom of the window and the menu opened down, out of the window,
  so nothing could be seen or chosen.

## 0.1.17

Clearer seams for the ear: a breath around the chapter chime, a sound
of its own for a part, one sound for one arrival, and no printed
contents read aloud; pictures that show on the dark page and open from
the keyboard. Installs over 0.1.16, or lets 0.1.16 install it.

- A chapter settles before its chime. The silence before the chime is
  now about 0.8 s and the breath after it 0.7 s - they were 0.3 and 0.5,
  so the chime came in on the heels of the last word. With the chime
  off, a new chapter or part rests 2 s instead of 1.2, clearly longer
  than the rest before a heading. A chapter's number and its title, two
  headings in a row, are half a second apart instead of a full second:
  one name read in two breaths.
- Line drawings can be seen in the dark theme and when a picture is
  opened large. A sketch or a diagram on a transparent ground was drawn
  for white paper, and on the dark page - or the black behind a picture
  opened large, in either theme - its lines all but disappeared. A
  picture now sits on a white sheet there, exactly its own size; a
  photo covers the sheet and looks the same as before.
- A table of contents printed as a page is shown, not read aloud. The
  voice used to read it line by line - a list of chapter titles with
  nothing to follow, a minute or two in a long document. The page stays,
  and its links still work; "read from here" on one of its lines starts
  at the first passage after it. A sentence that points to another
  chapter, or a page of links out of the document, is read as before.
- One arrival, one sound. When two lines of the contents point at two
  headings in a row - a chapter's number and its name, or a part inside
  a part - the chime now rings once, and the second title follows like a
  heading. A short chapter with words of its own still gets its chime.
- A picture opens large from the keyboard too. It could only be clicked:
  Tab never reached it. It is now a button named after the picture;
  Enter opens it, the picture opened large takes the focus, and Escape
  gives it back to the picture on the page. Nothing changes for the
  mouse.
- A picture's label speaks the document's language. Under an English
  document the page said "Hình 1" while the voice said "figure 1"; it
  now says "Figure 1", and VoiceOver reads the caption in the
  document's voice. A label the document gives its picture is kept.
- A part opens with a sound of its own. With the marimba chime, a new
  part now opens with a warm marimba chord that blooms and fades,
  longer than a chapter's two notes, so the ear can tell a new part
  from a new chapter. The harp and piano chimes open a part with their
  chapter sound, as before.

## 0.1.16

The voice follows the text: it breathes where the text does, chimes where
the contents open a chapter or a part, and falls silent at a change of
scene; the contents show the document's own numbered tree. Installs over
0.1.15, or lets 0.1.15 install it.

- VoiceOver hears the reading controls as one group - "Reading controls" -
  before it reads the buttons in it.
- The rows of a scanned selection say whether they are open, not only by
  turning an arrow.
- The document you listened to last comes first, in the library and under
  Reading now. Documents being read used to be ordered by when they were
  imported, so one you listened to yesterday could sit below one you left
  a week ago.
- The contents follow the document's own tree - parts, chapters, sections
  and the sections inside them - and number it: a chapter keeps the number
  it carries, a part gets a Roman numeral, a section counts as 3.1 or
  3.1.2. Each line takes you to its exact passage, and the one you are in
  is lit. Documents already in the library get it too; nothing is imported
  again. Before, the contents were one flat line per file, and the sections
  inside a file were missing.
- In the dark theme, controls stand out from the panel they sit on. The
  chosen option of a segmented control was darker than its own track and
  almost the colour of the panel; now the track is a step above the panel
  and the chosen option a clear step above the track. Switches, sliders
  and progress bars follow, wherever they appear.
- A slider's knob can be seen in both themes. It was the panel's own
  colour, white on white and dark on dark, and only its shadow showed
  where it was; it now takes the colour of the filled part of the line.
- VoiceOver names every choice in Voice settings - voice, speed, chapter
  chime, footnotes - and, under a paid voice, how far to read and where to
  stop. They were pop-up buttons with no name; each now takes the words of
  its row.
- The English voice reads clock times, number ranges and page references.
  "10:30", "1990–2000", "12–15" and "3:16" used to come out as nonsense
  sounds, and "pp." as "pip"; they are now "ten thirty", "nineteen ninety
  to two thousand", "twelve to fifteen", "three sixteen" and "pages". A
  date like "Jan. 5, 2024" is no longer cut in two after "Jan.".
- Numbered lists keep their numbers. When an EPUB numbers a list by its
  structure rather than in the words, the numbers were lost - the page
  drew a dot and the voice said nothing, so steps 1, 2, 3 lost their
  order. The page now shows the number, the voice says it ("one, …"), and
  VoiceOver reads it. Documents already in the library get this too;
  nothing is imported again.
- The voice breathes where the text does. A full stop now pauses longer
  than a comma - about half a second; before, the two were the same
  length, so sentences ran into each other. A colon or a dash no longer
  breaks a sentence in two with a falling voice: it pauses like a comma
  and the voice carries on. The English voice no longer stops for almost
  a second between sentences; it keeps the same rhythm as the Vietnamese
  one.
- The chapter chime follows the contents, not the files a document happens
  to be cut into. It rang between the title and copyright pages, in the
  middle of a chapter a converter had split in two, never in a document
  kept in one file, and at every page of a PDF without bookmarks - in the
  middle of sentences. It now rings where the contents show a chapter or
  a part; a part and the chapter right after its title share one chime,
  followed by a longer rest. A PDF without bookmarks reads on across its
  pages, and a sentence that runs over a page break is no longer cut.
- A change of scene is a silence. "* * *", "-o0o-" and the like were read
  out as words ("star star star", "O zero O"), and a horizontal rule was
  not heard at all. Each is now a pause of about a second and a half.

## 0.1.15

For the ear and the keyboard: VoiceOver hears what ReadEase is doing,
panels and menus work without a mouse, and the interface speaks its own
language. Installs over 0.1.14, or lets 0.1.14 install it.

- ReadEase says what it is doing, for VoiceOver: preparing the voice,
  reading, paused, resumed, stopped - once each, when it happens. A
  failure now interrupts, as a failure should.
- The delete button on a highlight can be reached with the keyboard: the
  row and the button were nested, and a screen reader could only present
  the row.
- "Choose a document…" in Move notes is readable: it was set in the
  disabled grey, at 2.1:1 against the page.
- Panels and menus work from the keyboard: opened with Enter, they take
  the focus, and Escape gives it back to the button that opened them -
  before, the focus fell to the top of the window. Menus move with the
  arrow keys, and Tab stays inside a sheet while it is up. Nothing
  changes for the mouse.
- VoiceOver hears which paragraph the voice is reading, and the reading
  page is named after the chapter in front of you.
- VoiceOver reads the interface in its own language: the page declared
  English whatever it showed, so Vietnamese labels came out in an English
  voice. A document's paragraphs carry the document's language.

## 0.1.14

The new face: the soundwave-ring icon, a disk image that shows you where
to drag it, and a website to point people at. Installs over 0.1.13, or
lets 0.1.13 install it.

- A new app icon: the soundwave ring. The disk image it arrives in has a
  backdrop now - the app on the left, Applications on the right, and one
  line saying to drag.
- There is a website: [wblekhoa.github.io/readease](https://wblekhoa.github.io/readease/),
  in Vietnamese and English.

## 0.1.13

The listening release: the voice picks the thread back up after a
break, the bar says how long is left, Now Playing shows the cover - and
the brand is blue. Installs over 0.1.12, or lets 0.1.12 install it.

- Resuming after a break of 30 seconds or more starts again from the
  beginning of the sentence the voice was in - and from the sentence
  before it when the pause fell mid-sentence - so the ear picks the
  thread back up. A short pause resumes exactly where it stopped.
- How long is left: while a document is read, the corner of the bar
  says "Chương này · còn ~52 phút" (or the hours and minutes to the end
  of the document, when that is how far the reading goes), and the ⓘ
  tooltip says it before the reading starts. The engine forecasts it
  from what it still has to say and the pace it has actually been heard
  at, so the number settles as the reading goes on.
- Now Playing shows the document's cover: Control Center and the menu
  bar's Now Playing carry the cover beside the title and chapter, as
  Music shows an album. A document without a cover shows the app's icon,
  as before.
- The brand colour is blue: the Read button, the bullets, the line under
  the passage being read and the app's icon, in the design system's own
  blue that follows light and dark. Red now means only "stop" and
  "danger".

## 0.1.12

Updates with a Mac's manners - skip this version, later, install when
quitting, automatic download if you want it - and release notes that read
as paragraphs. Installs over 0.1.11, or lets 0.1.11 install it.

- The update sheet shows the release notes as paragraphs, not as the
  CHANGELOG's wrapped lines; the manifest is written that way too.
- Updates behave the way a Mac expects of Sparkle: **Skip This
  Version**, **Later** (quiet until the next launch), **Install When
  Quitting** (downloaded now, installed as the app quits - nothing
  interrupts a reading), **Install and Relaunch**, and an optional
  **automatic download** (off unless you turn it on) that leaves the
  update ready to install. The menu item under About says what is known
  - "ReadEase 0.1.12 is available · Update…", "…is ready · Install…" -
  and the floating notice is gone. The sheet shows the release date.

## 0.1.11

The first release the app fetches by itself: a log file for bug reports,
and the bundle's own category and copyright. Installs over 0.1.10 - or
lets 0.1.10 install it (ReadEase › Kiểm tra bản mới…).

- A log file: with the app opened from Finder, what the host and the
  engine report goes to `~/Library/Logs/ReadEase/readease.log` (kept to
  one previous generation) instead of nowhere. Help › Show Log File
  reveals it, and the bug-report form asks for its last lines. The app
  writes no document names or text there.
- The bundle names its category (Education), its copyright and a short
  description, the way the Finder's Get Info and the App Store's tools
  expect.

## 0.1.10

A Mac app of its own: a menu bar with every command, documents that open
from Finder and the Dock, a window that remembers itself, a reading that
Control Center and the media keys know about, and an updater that will
bring the next release by itself. Ships as a disk image beside the zip.
Installs over 0.1.9.

- A menu bar of the app's own, in the app's language: File (Add to
  Library ⇧⌘O, From Apple Books, Close Document ⌘W), Edit (the system's
  seven, then Find in Document ⌘F), View (Show/Hide Side Column ⌥⌘S, the
  four places ⌘1-⌘4 - the document's three lists inside one - text size
  ⌘= ⌘− ⌘0, Appearance, Full Screen), Reading (Resume/Pause, Stop ⌘.,
  Read Selection, Voice Settings, Voices & Models ⌘,), Window and Help
  (guide, feedback, latest release on GitHub). Every shortcut the app
  had is now found where a Mac shows them; items disable rather than
  disappear, and the words follow the language switch.
- ReadEase opens EPUB and PDF files from the Mac: double-click a file
  and choose it under "Open With", drop one on its Dock icon, or launch
  the app with a file - it is added to the library (a file already there
  is recognised, not duplicated) and opened. The app does not take the
  place of Books or Preview as the default; that stays your choice.
- The window opens where you left it, at the size you left it.
- A reading is a Now Playing item of the Mac: Control Center and the
  menu bar's Now Playing show the document and chapter, and F8, an
  AirPod's stem and Control Center's play/pause/stop control the reading
  - even with the window behind others. It withdraws when the reading
  ends.
- **Check for Updates…** under the ReadEase menu: the app asks GitHub for
  a newer release, shows its notes, downloads and installs it, and offers
  the relaunch. It also looks once, quietly, a few seconds after launch,
  and only speaks up when there is something new. Updates are signed;
  the public key ships in the app. (This release is the first with the
  updater, so the first update it performs will be to the release after
  it.)
- Releases now ship a disk image (`.dmg`, drag to Applications) beside
  the zip, both notarized.
- Tooltips wait a beat before appearing, like the Mac's own help tags,
  and then follow the pointer along a row at once; sweeping the toolbar
  no longer flashes a name under every button.
- The voice plays through the Mac's default output, opened by name; if
  that device will not open, the app says so instead of quietly picking
  another. Voice settings now shows which output the voice goes to, and
  whether it is the system's default - the line that makes a
  Multi-Output setup diagnosable.

## 0.1.9

The side column's states become alphas of the ink on the Mac's sidebar
material, and the whole app moves on one scale, in Apple's manner - layers
that grow out of their control and fade away instead of popping. Installs
over 0.1.8.

- The side column paints its states as alphas of the ink, the way the
  Mac's own sidebar does, so its material shows through them: the open
  list's tab, the chapter you are at, the chosen search hit and the
  navigation entry on show are a light tint in the dark theme and a grey
  one in the light theme instead of opaque blocks; the tab track and the
  search box are recessed wells; the column's hairlines are alpha too;
  the chosen tab no longer carries a drop shadow and runs to the edge of
  its track. Hover stays one step under "chosen", so the open entry and a
  hovered neighbour are no longer the same colour.
- Motion, on one scale and in Apple's manner: a popover grows out of the
  control that opened it (200 ms) and shrinks back faster than it came
  (150 ms); a sheet and the dimmed window under it fade in together and
  out together; a menu appears at once and fades on the way out; tooltips,
  peeks and callouts fade in; the side column, the text-size fold and a
  page turn share one 240 ms move; a hover changes colour in 120 ms. A
  jump the reader asks for - a chapter, a search hit, a note, "Back to
  reading position" - scrolls instead of cutting. With the Mac's Reduce
  Motion on, movement goes and only the fades stay; nothing waits on a
  window that is off screen.

## 0.1.8

Voice samples that play without a stutter, a reading of a selection that
says so only while it reads and offers the way back, and a permission
card that goes the moment the grant is seen. Installs over 0.1.7.

- Read a selection: "Reading your selection…" now ends when the reading
  ends - it used to stay on the screen after the voice fell silent - and
  carries a **Back to reading position** button that opens the passage
  being read and brings the part the voice is at to the middle. The page
  follows the voice until you scroll by hand; the button starts the
  following again.
- The voice samples no longer stutter: a reading's first sound waits
  until 0.6 s of it is in the speakers (the model's first chunks arrive
  about as fast as they play, and a device that started on the first one
  ran dry between them), a short sample plays the moment it is whole,
  and the player keeps twice as much audio ahead of the ear.
- Accessibility: the permission card disappears the moment the grant is
  seen - the app asks again whenever its window comes back and every
  1.5 s while the card is up - instead of staying until you left the
  screen. No relaunch is needed.

## 0.1.7

The side column on the Mac's own sidebar material, glass panels, search
that marks the page, and a day of small corrections to the reading page,
the lists and the keys. Installs over 0.1.6.

- The side column shows the Mac's own sidebar material behind it - the
  desktop and windows behind ReadEase, blurred - dark when the app is,
  and stays paper-solid nowhere else.
- "Đang đọc" in the column: each document carries its cover with a
  progress strip, two lines of its name and "42% · Chương 3", in two
  ranks; the group's label is set in small caps.
- Panels over the page (voice settings, reading settings, the cost panel,
  menus, the chapter tooltip) are glass: the page shows through, blurred.
  A sheet in the middle of the window (Voices & models, the Apple Books
  list) stands on a strongly blurred, dimmed window and is centred on the
  window rather than on the page.
- Search marks its matches on the page while the Tìm tab holds a query,
  the hit just chosen stronger; the search box is the taller one with
  the lens inside.
- Keys: ⌥⌘S folds and unfolds the column (was ⌃⌘S - the ⌃⌘ layer is the
  system's); ⌘1-⌘4 go to the four screens, and inside a document to
  Contents, Notes and Search; ⌘F puts the cursor in the search and keeps
  it there.
- The window's buttons, the column's switch and the toolbar sit on one
  line, 16 px of air after the zoom button; the toolbar row is 4 px
  higher. The line under the paragraph being read is a step darker; the
  hairline darkens while the pointer is on the column's resize grip; the
  delete control in the notes list is a button-sized chip; a chapter's
  name over its notes is written as its author wrote it; menus are as
  round as their rows; hints that say something are no longer faint.

## 0.1.6

A side column that folds like Codex's, headings and chapters you can hear,
footnotes that stop being long-winded, and an app that calls your files
what they are. Installs over 0.1.5.

- ReadEase describes itself as what it is: a reader of your EPUB and PDF
  files. Every sentence the app shows - in both languages, from the shell
  and from the engine - now says document, file or copy where it used to
  say book; the sample shelf in the developer preview names invented
  documents rather than real titles. Apple Books keeps its name, being
  a product, and the feature that moves notes between two copies of the
  same document is unchanged.
- A side column, the way Codex has one: a real column of the layout on the
  left, from the window's own buttons down, with the content beside it -
  not a layer over the page. It carries the navigation (Library, Paste,
  Read a selection, Move notes) and the documents being read; inside a
  document it turns into its contents, notes and search, which were
  floating sidebars in 0.1.5 and are tabs of the column now. Fold and unfold it with
  the switch at its top or ⌃⌘S; it remembers your choice, folds itself
  when the window is narrower than 1100 px until you say otherwise, and
  opens on the right tab when you ask for a list (▤, the notes button, ⌘F).
  The appearance switch, the language and Voices & models live at its
  foot, and move to the toolbar while it is folded.
- The app opens on the Library. An empty shelf still offers the paste
  screen with one button.
- A heading sounds like one: read 8 % slower and 2 dB louder than the
  paragraphs around it, with a longer breath before (1.0 s) and after
  (0.85 s). The text on the page does not change.
- A short chime opens each chapter after the first - marimba by default,
  harp or piano instead, or off - under Voice settings › Chapter chime.
  The chime is a sound the app carries, never fetched and never billed to
  an API voice.
- Footnotes are read short by default: a bibliographic note ("Sđd., tr.
  45", "Trần, Nhịp của thị trường, 2019") is not read at all, a remark
  keeps its first two sentences, and an in-text citation - "(Trần,
  2019)", "[12]" - is skipped. Voice settings › Footnotes switches to
  reading them whole, or to none. The cost estimate under a paid voice
  counts what is actually read.

## 0.1.5

The contents, notes and search in a book stand beside the page on glass.
Installs over 0.1.4.

- The contents, the notes and the search in a book are sidebars now: one
  layer each, the whole height between the two bars, on glass the page shows
  through - where each was a card capped to a fraction of the window (at a
  600 px window the contents showed fourteen rows). Contents and notes on
  the left, search on the right; Escape, a click outside or the close button
  leaves; the button that opened one closes it again.

## 0.1.4

Two fixes: the voice no longer goes silent until a relaunch, and long voice
names stay inside the settings panel. Installs over 0.1.3.

- The voice no longer goes silent until a relaunch after a model download
  or two quick presses. A reading asked for while a model was downloading
  (or while another reading ran) and then stopped - Dừng, or Đọc pressed
  again - used to start anyway, after the download, for a player that had
  already let it go; the engine then waited for room that never came, with
  every later reading queued behind it. A stop now covers every reading
  asked for before it, queued or playing. Cancelling a download is its own
  action: Dừng stops the voice and leaves the download running.
- The voice settings panel no longer grows scrollbars when the chosen
  voice has a long name. The name is clipped inside its control, with an
  ellipsis; the panel scrolls down when the window is shorter than it, and
  never sideways.

## 0.1.3

English books read by a voice on this Mac, and the choice of what to
download is yours. Installs over 0.1.2.

- A second local model, for English: Kokoro-82M (Apache-2.0), six American
  voices, no API key and no network once downloaded. One model per
  language, each optional: the first-run screen and **Voices & models**
  (the gear on the home screen) show what this Mac can read, with which
  model or key, and let either model be fetched or removed - nobody is made
  to download any one of them, and the library opens either way. A model's
  voices are listed only while it is on the Mac.
- No voice is refused for the language it is handed any more. The voice
  settings ask which language you read in first, then show that language's
  voices and models; switching the language brings back the voice you last
  used for it. When the text in front of you is in the other language, the
  panel and the footer chip carry a suggestion - one sentence, one button -
  and nothing changes until you press it.
- Pronunciation comes from the same lexicon the model was trained with
  (misaki, ported without torch), a part-of-speech tagger for the words
  that change with their role (*read*, *lead*, *used to*), and a small
  network for names and terms the lexicon lacks, so nothing is skipped.
  Numbers, years, ordinals, decimals and prices are read as words.
- The voice last used for Vietnamese and the one last used for English are
  remembered separately, so moving between languages does not mean picking
  a voice again.
- Cancelling a model download is reported as a cancellation, not as a
  network failure; what had landed whole stays for the next attempt, and
  the model's row says so, with a way to resume and a way to remove it.
- The frozen engine grows by about 45 MB (spaCy and its small English
  pipeline); the app bundle grows accordingly.
- Only the model of the voice you use is loaded when the app starts; the
  other one loads the moment you choose a voice of it. With both models on
  the Mac, the engine sits at about 1.1 GB for a Vietnamese reader and
  0.6 GB for an English one, instead of 1.7 GB for both. The first sentence
  after switching models may wait up to about three seconds, once - less
  when the play button comes a few seconds after the choice.
- An EPUB whose chapters open with a document type declaration - the plain
  `<!DOCTYPE html>` of every EPUB 3 chapter, or the XHTML public doctype
  of an EPUB 2 one - imports again. The importer refused every doctype as
  "unsafe XML declarations", where only a doctype with an internal subset
  (the one place a chapter can declare entities) is; that one is still
  refused, before anything inside it is read.

## 0.1.2

Signed and notarized: the app opens like any other. Installs over 0.1.1.

- Releases are signed with an Apple Developer ID certificate (hardened
  runtime, trusted timestamp on every binary) and notarized by Apple, and
  the build refuses to package anything Gatekeeper would not accept. No
  more right-click → Open; upgrading from 0.1.1 asks for the Accessibility
  permission once more, then it survives updates.
- Import by dropping PDF or EPUB files from Finder onto the window: the
  whole window becomes the target, says how many books are in hand, and
  turns red when nothing dragged is a book. The open panel takes several
  files at once. A dropped batch reports what was added, what was already
  there, and what failed.
- Books are imported by path: the file no longer travels through the
  interface (a 46 MB EPUB froze it for about a second), and the engine's
  200 MiB limit is reachable.
- The window opens in about a tenth of a second instead of three: the
  voice list no longer loads the model, the model warms in the background,
  and paid-voice catalogues are fetched off the request path and cached.
- Two glyphs from the design system's AI set: the voice-settings button
  and the read button.

## 0.1.1

Installs over 0.1.0; the library is carried forward on first launch.

- A book removed from the library no longer takes the reader's decisions
  about its highlights with it: a highlight deleted for good stays deleted
  and a rewritten note keeps the reader's words when the same file is
  imported again and notes are synced. This is the library's first schema
  migration (v1 → v2); it runs once, in a single transaction, and a library
  upgraded this way is not opened by 0.1.0 again.
- A book whose stored data the app can no longer decode stays on the shelf,
  marked, instead of taking the whole library down with it. It cannot be
  opened; it can be removed, or healed by importing the original file again.
- Every error the app can show names the next step; voice regions read as
  places in the interface language; a book's language can no longer be
  forced to English when its own words are Vietnamese.
- Public repository: security audit over every tracked file, macOS floor
  gated at build time, screenshots in the READMEs, a render audit any
  contributor can run. Two modules nothing shipped were retired.

## 0.1.0 — first public release

The first build shared outside the author's Mac.

- Reads text-based PDFs, reflowable EPUBs and pasted text aloud in Vietnamese
  with VieNeu-TTS running on the Mac. No account, no key, no server; reading
  works offline once the voice is prepared.
- Library with reading progress, chapters, highlights and notes; figures in
  EPUBs announced in reading order; pauses that follow the text's structure.
- Read a selection from any app with a global shortcut (needs Accessibility);
  pick up notes and highlights from Apple Books.
- Optional paid AI voices (OpenAI, ElevenLabs) on the reader's own key, with
  the price shown in the read button before pressing it and a spending
  ceiling the reader sets. Off by default; nothing leaves the Mac otherwise.
- Bilingual interface (Vietnamese, English). A book's language is read off its
  own text; a reader may say a scanned book is Vietnamese when the scan lost
  its diacritics.
- macOS bundle: Tauri shell with the Python engine frozen as a sidecar, Apple
  Silicon, macOS 15+, ad-hoc signed (one Control-click → Open on first
  launch). Licence payload generated from what the bundle contains.
- Licence: PolyForm Noncommercial 1.0.0 - free for personal and other
  noncommercial use; the source is public so anyone can verify the privacy
  claims.
