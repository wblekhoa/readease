import { useTranslation } from "./ui/useTranslation";
import { translationError, translationVoice, selectionVoice, translates, pasteExport, type TranslationResult } from "./ui/translation";
import { useCallback, useEffect, useMemo, useReducer, useRef, useState, type CSSProperties } from "react";
import { createPortal } from "react-dom";
import { invoke } from "@tauri-apps/api/core";
import { listen } from "@tauri-apps/api/event";
import { readingFault, faultKey } from "./ui/voiceFault";
import { GradientBlur, MenuButton, RailGroup,
  RailIcon, RAIL_WIDTH,
  RailItem, SideColumn, Toolbar, focusAnchor, pressedByPointer } from "./ui/patterns";
import { useSideColumn } from "./ui/useSideColumn";
import type { SidebarTab } from "./ui/sidebarState";
import { useShelf } from "./ui/useShelf";
import { IN_WINDOW } from "./ui/host";
import { HELP_URLS, installAppMenu, type MenuCommand } from "./ui/appMenu";
import { useUpdater } from "./ui/updates";
import { Home } from "./screens/Home";
import { Paste } from "./screens/Paste";
import { summarise } from "./ui/scanHistory";
import { UpdateNotice } from "./ui/UpdateNotice";
import { UpdatePanel } from "./ui/UpdatePanel";
import { getVersion } from "@tauri-apps/api/app";
import { openUrl, revealItemInDir } from "@tauri-apps/plugin-opener";
import { feedbackUrl, type FeedbackFacts } from "./ui/feedback";
import { BookExportPanel } from "./ui/BookExportPanel";
import { ExportQuitPanel } from "./ui/ExportQuitPanel";
import { ExportStatus } from "./ui/ExportStatus";
import { ExportAudio } from "./ui/ExportAudio";
import { ExportReviewPanel } from "./ui/ExportReviewPanel";
import { useExport } from "./ui/useExport";
import { getCurrentWindow } from "@tauri-apps/api/window";
import { External, type ExternalEntry } from "./screens/External";
import { LAYER_GAP, Button, IconButton, Notice, SegmentedControl, Select, SuggestionDot, Surface } from "./ui/controls";
import { Presence, useHiddenGuard } from "./ui/motion";
import {
  CHIMES, DEFAULT_CHIME, DEFAULT_NOTE_READING, NOTE_READINGS, languageName, SettingsPanel,
  type Chime, type NoteReading,
} from "./ui/SettingsPanel";
import { VoicesPanel } from "./ui/VoicesPanel";
import { VoiceLibraryRemoveDialog } from "./ui/VoiceLibrary.tsx";
import { featuredAfterArrival, libraryLocked, removeDialogCopy, translationInUse, translatorRemoveCopy, vieneuReady, voiceAfterRemoval } from "./ui/voiceLibrary";
import type { RemovalTarget } from "./ui/modelRemoval";
import { PronunciationsPanel } from "./ui/PronunciationsPanel";
import { readPronunciations } from "./ui/pronunciations";
import {
  canSpeak,
  favoritesFirst,
  initialFavorites,
  initialShortlist,
  offeredVoices,
  serializeShortlist,
  sampleLanguage,
  toggleShortlist,
  voiceName,
  type Voice, chipName } from "./ui/voiceShortlist";
import {
  firstRunNeeded,
  initialReadingLanguage,
  isLanguage,
  languageHint,
  languageOfVoice,
  offeredFor,
  voiceForTab,
  type Language as ReadingLanguage,
  type ModelStatus,
} from "./ui/readingSources";
import { useModels } from "./ui/useModels";
import { SourcesHub } from "./ui/SourcesHub";
import { useShortcut } from "./ui/useShortcut";
import {
  ArrowLeftIcon,
  ChevronDownIcon,
  NextIcon,
  PauseIcon,
  AiSpeakerIcon,
  PlayIcon,
  TextLargerIcon,
  PreviousIcon,
  BookClosedIcon,
  StopIcon,
  ReadingSettingsIcon,
  SearchIcon,
  InfoIcon,
  VoiceIcon,
  CoinIcon,
  SunIcon,
  MoonIcon,
  BookIcon,
  ClipboardIcon,
  NoteIcon,
  CursorTextIcon,
  TransferIcon,
  VoiceSwitchIcon,
  StarIcon,
  ArrowSwapIcon,
  SidebarIcon,
  CloseIcon,
} from "./ui/icons";
import { IDLE, playback, warmingKey } from "./ui/playback";
import {
  DEFAULT_READING_SIZE,
  READING_SIZES,
  rememberReadingSize,
  storedReadingSize,
} from "./ui/readingSize";
import { rememberReadingMode, storedReadingMode, type ReadingMode } from "./ui/readingMode";
import { rememberReadingPrefs, storedReadingPrefs, type ReadingPrefs } from "./ui/readingPrefs";
import { ReadingSettingsPanel } from "./ui/ReadingSettingsPanel";
import { CostPanel } from "./ui/CostPanel";
import {
  buttonCost,
  costPhrase,
  isPaidVoice,
  readingScope,
  PROVIDERS,
  rememberScope,
  storedScope,
  type Estimate,
} from "./ui/readingCost";
import { keyVerdict, type KeyReply } from "./ui/keyVerdict";
import { remainingParts, scopeKey } from "./ui/remaining";
import { useNowPlaying, type ReadingOrigin } from "./ui/useNowPlaying";
import { announcement } from "./ui/announce";
import { nextTheme, rememberThemePreference, resolveTheme, storedThemePreference, type Theme, type ThemePreference } from "./ui/theme";
import { Library, type LibraryBook } from "./screens/Library";
import { Reader, type PageInfo } from "./screens/Reader";
import { FirstRun } from "./screens/Setup";
import { Transfer } from "./screens/Transfer";
import { HistoryPanel } from "./ui/HistoryPanel";
import { clearHistory, deleteHistory, loadHistory, mergeCaptures, saveHistory, setHistorySetting, withEntry, DEFAULT_HISTORY_DAYS, type HistoryKind, type HistoryState } from "./ui/readingHistory";
import { currentLanguage, engineMessage, setLanguage, systemLanguage, text, type Language } from "./i18n";

const PASTE_LIMIT = 100_000;
const RATES = [0.5, 0.75, 1.0, 1.15, 1.2, 1.25, 1.5, 2.0];

type ModelGate = "checking" | "setup" | "ready";

/** Light or dark onto the DS token switch: the reader's own choice when
 * they have made one (the toolbar switch, owner 02/09), the macOS
 * appearance otherwise - followed live. */
function useAppearance(): [Theme, () => void, ThemePreference, (preference: ThemePreference) => void] {
  const [preference, setPreference] = useState<ThemePreference>(storedThemePreference);
  const [systemDark, setSystemDark] = useState(
    () => window.matchMedia("(prefers-color-scheme: dark)").matches,
  );
  useEffect(() => {
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const follow = () => setSystemDark(media.matches);
    media.addEventListener("change", follow);
    return () => media.removeEventListener("change", follow);
  }, []);
  const theme = resolveTheme(preference, systemDark);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);
  // The window's own appearance follows the choice too: the sidebar
  // material behind the column is the Mac's, and painted for the window's
  // appearance, not the page's - an app in dark over a light desktop would
  // otherwise get a light frosted column. "System" hands the choice back.
  useEffect(() => {
    if (!IN_WINDOW) return;
    void getCurrentWindow().setTheme(preference === "system" ? null : preference).catch(() => undefined);
  }, [preference]);
  const toggle = useCallback(() => {
    const next = nextTheme(theme);
    rememberThemePreference(next);
    setPreference(next);
  }, [theme]);
  const choose = useCallback((next: ThemePreference) => {
    rememberThemePreference(next);
    setPreference(next);
  }, []);
  return [theme, toggle, preference, choose];
}

/** Where a layer hung from a control gets pinned: the control's centre and
 * its top edge, in viewport coordinates. Read once when the layer opens - a
 * hover panel that outlived a scroll would be pointing at nothing anyway, and
 * it closes when the pointer leaves. */
function anchor(element: HTMLElement) {
  const rect = element.getBoundingClientRect();
  return { centre: rect.left + rect.width / 2, top: rect.top };
}


export default function App() {
  const exportBusy = useRef(false);
  useHiddenGuard();
  const [theme, toggleTheme, appearance, chooseAppearance] = useAppearance();
  // RE-HOME-001: ordinary launch starts at Read; Finder still opens its document.
  const [tab, setTab] = useState("home");
  const [voices, setVoices] = useState<Voice[]>([]);
  const translation = useTranslation();
  const translationContext = useRef({ settings: translation.settings, ready: translation.ready, voices });
  translationContext.current = { settings: translation.settings, ready: translation.ready, voices };
  const translationPending = useRef<number | null>(null);
  const translationWorking = useRef(false);
  const [translating, setTranslating] = useState(false);
  const [scanVoice, setScanVoice] = useState<string | null>(null);
  /** RE-PLAY-029: the translation of the paste being read, shown beside the
   * box - the box itself keeps what the reader pasted. */
  const [pasteTranslation, setPasteTranslation] = useState<{ text: string; target: string } | null>(null);
  /** RE-PLAY-032: a library book read in translation - which book, in what,
   * with which voice, where the next chapter starts and how many chapters
   * the press may still reach (null: to the end). Read in the "done"
   * listener, so a ref. */
  const bookTranslation = useRef<{ bookId: string; target: string; voiceId: string; next: string | null; left: number | null } | null>(null);
  const continueBook = useRef<(segmentId: string) => void>(() => undefined);
  const [bookTranslations, setBookTranslations] = useState<{ bookId: string; target: string; items: Record<string, string> } | null>(null);
  const [bookTranslating, setBookTranslating] = useState<{ done: number; total: number } | null>(null);
  /** Why there are no voices to offer. An empty catalogue is a claim - "this
   * Mac has no voices" - and a failed request is not that claim. */
  const [voicesError, setVoicesError] = useState<string | null>(null);
  const [voiceId, setVoiceId] = useState<string>("");
  /** The saved voice the first listing could not honour because its
   * provider had not answered yet: id, and what was chosen instead. */
  const stillWanted = useRef<{ id: string; fallback: string } | null>(null);
  /** The stored shortlist as read at start-up, and whether the person has
   * edited it since. A paid entry keeps its place while its provider is
   * still being asked (the list only filters at display time), but its
   * MODEL can only be brought up to date against the full catalogue. */
  const storedShortlist = useRef<{ value: string | null; touched: boolean }>({ value: null, touched: false });
  /** The same, for the starred voices (HIG 3.13). */
  const storedFavorites = useRef<{ value: string | null; touched: boolean }>({ value: null, touched: false });
  const [rate, setRate] = useState(1.0);
  /** The sound between chapters and how much of a footnote is read - the
   * engine's own settings, mirrored here for the panel (owner, 16/09). */
  const [chime, setChime] = useState<Chime>(DEFAULT_CHIME);
  const [noteReading, setNoteReading] = useState<NoteReading>(DEFAULT_NOTE_READING);
  /** The voices worth offering mid-reading, in the person's own words:
   * twenty is a catalogue, this is the handful they switch between. */
  const [shortlist, setShortlist] = useState<string[]>([]);
  /** The voices starred ★ (owner, 25/09): listed first wherever voices are
   * listed. A second mark beside the shortlist, not a part of it - the
   * shortlist decides what is offered, the star decides the order. */
  const [favorites, setFavorites] = useState<string[]>([]);
  const [voicesOpen, setVoicesOpen] = useState(false);
  // The reader's pronunciations: the panel owns the list; the app keeps the
  // count for the settings row and a version so a price re-counts the words.
  const [pronounceOpen, setPronounceOpen] = useState(false);
  const [pronunciations, setPronunciations] = useState(0);
  const [pronounceVersion, setPronounceVersion] = useState(0);
  useEffect(() => {
    invoke<{ result: { value: unknown } }>("engine_request", {
      method: "config.get",
      params: { key: "pronunciations" },
    })
      .then((reply) => setPronunciations(readPronunciations(reply.result.value).length))
      .catch(() => undefined);
  }, [pronounceVersion]);
  /** What the menu asked the shelf to do (HIG 4.1): the picker or the Apple
   * Books sheet live in `Library`, which may not even be on screen when the
   * command arrives - so the command waits here until the shelf mounts. */
  const [shelfRequest, setShelfRequest] = useState<"add" | "apple-books" | null>(null);
  /** The running version, for "you are on the latest" (HIG 3.20). */
  const [appVersion, setAppVersion] = useState("");
  useEffect(() => {
    // Any host that answers: the mock too, which `IN_WINDOW` leaves out -
    // or "you are on the latest (…)" could not be seen outside the window.
    if (!("__TAURI_INTERNALS__" in window)) return;
    getVersion().then(setAppVersion).catch(() => undefined);
  }, []);
  const updater = useUpdater(appVersion, () => !exportBusy.current);
  /** Where the voice goes (HIG 3.21): asked once the page is up, then
   * followed by the host's `audio:device` whenever it changes. Any host
   * that answers is asked - the mock in a browser too, which `IN_WINDOW`
   * leaves out, so the named row can be seen outside the window. */
  const [audioOutput, setAudioOutput] = useState<{ name: string; default: boolean } | null>(null);
  useEffect(() => {
    if (!("__TAURI_INTERNALS__" in window)) return;
    invoke<{ name: string; default: boolean }>("audio_output").then(setAudioOutput).catch(() => undefined);
    const heard = listen<{ name: string; default: boolean }>("audio:device", (event) => setAudioOutput(event.payload));
    return () => { heard.then((unlisten) => unlisten()).catch(() => undefined); };
  }, []);
  /** The voice whose sample is speaking, so the row can offer Stop. */
  const [previewing, setPreviewing] = useState<string | null>(null);
  // One reducer owns every transition of the transport. Five hand-written
  // setReading calls used to; two of them forgot the warming notice.
  const [player, onPlayer] = useReducer(playback, IDLE);
  /* What a screen reader is told about the reading (HIG 4.2). Derived from
     the state machine's transitions, not from each place that calls it, so
     the sentence cannot drift from what the transport shows. Position
     markers deliberately say nothing: one announcement per paragraph is a
     live region people switch off. */
  const [spoken, setSpoken] = useState<string | null>(null);
  const previousPlayer = useRef(player);
  useEffect(() => {
    const key = announcement(previousPlayer.current, player);
    previousPlayer.current = player;
    // Read at the moment of the transition, in whatever language the
    // interface is in then; a later language change does not rewrite what
    // was already said, which is what a person would expect of speech.
    if (key) setSpoken(text(translating ? "translation.translating" : key));
  }, [player, translating]);

  /* The named insets are MEASURED, not declared twice: whatever the bars
     actually occupy (an error line wrapping in the footer, a taller row in
     another language) is what the screens pad by - the guideline's rule
     against a padding written in two places. The inline values above are
     only the first paint, before the observer has run. */
  const shell = useRef<HTMLDivElement>(null);
  const headerBar = useRef<HTMLDivElement>(null);
  const footerBar = useRef<HTMLElement>(null);
  /* The rows the CONTROLS sit in, inside each bar. A floating layer belongs
     12px from the button that opened it, and the bar's box stops 24px past
     that button - so a panel measured from the box is a panel measured from
     the wrong edge (owner, 04/09). */
  const headerRow = useRef<HTMLDivElement>(null);
  const footerRow = useRef<HTMLDivElement>(null);
  const reading = player.reading;
  const [content, setContent] = useState("");
  const [pasteAt, setPasteAt] = useState(0);
  const [homeCapture, setHomeCapture] = useState<number | null>(null);
  const [openBook, setOpenBook] = useState<LibraryBook | null>(null);
  const [segments, setSegments] = useState<string[]>([]);
  const [position, setPosition] = useState<string | null>(null);
  /* What is being read RIGHT NOW, and how to ask for it again.
   *
   * Not `origin`: that answers "where do I go back to" and deliberately says
   * "book" for a selection read inside a book. Changing the voice has to
   * re-issue the actual request, so it needs the actual request. A preview
   * records nothing - switching voices mid-preview would be a loop. */
  const current = useRef<
    | { kind: "book"; bookId: string }
    | { kind: "text"; text: string }
    | { kind: "preview" }
    | null
  >(null);
  /* Where the voice is, readable from a callback without making every
   * callback depend on it - the same reason `speech` is a ref. */
  const where = useRef<string | null>(null);
  const [figureCue, setFigureCue] = useState<string | null>(null);
  /* How long the rest of this reading takes to hear, as the engine last
     said at a position the ear reached (HIG 3.24). Null until the first
     position, and again when the reading is over. */
  const [remaining, setRemaining] = useState<number | null>(null);
  const [externalHistory, setExternalHistory] = useState<ExternalEntry[]>([]);
  // Paste and scan history kept on this Mac (RE-HIST-001…004): loaded once,
  // then kept in step with every save, delete and setting change.
  const [history, setHistory] = useState<HistoryState>({ enabled: true, days: DEFAULT_HISTORY_DAYS, entries: [] });
  const [historyPanel, setHistoryPanel] = useState<HistoryKind | null>(null);
  useEffect(() => {
    let live = true;
    loadHistory().then(state => {
      if (!live) return;
      setHistory(state);
      setExternalHistory(session => mergeCaptures(session, state.entries));
    }).catch(() => undefined);
    return () => { live = false; };
  }, []);
  const keepInHistory = useCallback((kind: HistoryKind, saved: string, extra: { original?: string; target?: string } = {}) => {
    void saveHistory(kind, saved, extra).then(entry => {
      if (entry) setHistory(state => ({ ...state, entries: withEntry(state.entries, entry) }));
    });
  }, []);
  /* WHICH captured passage the voice is in. `position` alone cannot say:
   * every passage in the history has a `part-2`, so without this the marker
   * would land in all of them at once. */
  const [readingAt, setReadingAt] = useState<number | null>(null);
  const [externalStatus, setExternalStatus] = useState<string | null>(null);
  /* The two models on this Mac and any download in flight - one owner, so
     the first-run screen, the hub and the settings panel never disagree
     about what is installed or what is being fetched. */
  const models = useModels();
  /* The library (or the translator) a person asked to remove, and the
     button that asked: nothing goes before the confirm, and Hủy or Escape
     puts the focus back on that button. */
  const [removeAsk, setRemoveAsk] = useState<{ id: RemovalTarget; opener: HTMLElement | null } | null>(null);
  const askRemove = useCallback((id: RemovalTarget, opener?: HTMLElement) => {
    setRemoveAsk({ id, opener: opener ?? null });
  }, []);
  /* A removal ran: the voice in use is looked at again once the catalogue
     comes back, even when it came back empty. */
  const removalPending = useRef(false);
  /* The model status the last time it was looked at: a library that goes
     from not ready to ready brings its featured pair onto the quick picker. */
  const previousStatus = useRef<ModelStatus | null>(null);
  /* The last status in which a VieNeu build was ready: a Standard download
     that is cancelled or fails leaves VieNeu "not ready" for a while, and the
     build coming back is not an arrival (the person may have taken its pair
     off the quick picker). */
  const lastVieneuStatus = useRef<ModelStatus | null>(null);
  // One chrome popover at a time, including openers exempted by useDismiss.
  // Closing an outgoing Presence must not dismiss the panel replacing it.
  type ReaderPanel = "voice" | "translation" | "reading" | "cost" | "export";
  const [readerPanel, setReaderPanel] = useState<ReaderPanel | null>(null);
  const settingsOpen = readerPanel === "voice";
  const translationOpen = readerPanel === "translation";
  const readingSettingsOpen = readerPanel === "reading";
  const costOpen = readerPanel === "cost";
  const bookExportOpen = readerPanel === "export";
  const closeReaderPanel = useCallback((panel: ReaderPanel) => {
    setReaderPanel(current => current === panel ? null : current);
  }, []);
  /** The hub: what this Mac reads, by language, and how to add to it. */
  const [hubOpen, setHubOpen] = useState(false);
  /** The language the reader chose to read in (owner, 15/09: choose the
   * language first, then see its voices). Kept in step with the voice: a
   * voice made for one language moves this to it. */
  const [readingLanguage, setReadingLanguage] = useState<ReadingLanguage>("vi");
  const [pageInfo, setPageInfo] = useState<PageInfo | null>(null);
  const [selection, setSelection] = useState("");
  const readSelection = useCallback(() => {
    if (!selection || exportBusy.current) return;
    translationPending.current = null; translationWorking.current = false;
    setTranslating(false);
    onPlayer({ type: "start" });
    if (openBook) setOrigin({ kind: "book", book: openBook });
    current.current = { kind: "text", text: selection };
    setPosition(null);
    void invoke("read_selection_text", { text: selection, segmentId: null, voiceId, rate })
      .catch((error) => onPlayer({ type: "failed", error: String(error) }));
    window.getSelection()?.removeAllRanges();
    setSelection("");
  }, [selection, openBook, voiceId, rate]);
  /* Where the voice was started from, so a reader who walks off to another
     screen mid-reading can be shown the way back (owner, 02/09). null once
     nothing is playing. */
  const [origin, setOrigin] = useState<ReadingOrigin>(null);
  const [gate, setGate] = useState<ModelGate>("checking");
  const [language, setLanguageState] = useState<Language>(currentLanguage());
  /* The page's language is the interface's (HIG 4.2, WCAG 3.1.1). VoiceOver
     picks its voice from <html lang>, and the page used to say "en" whatever
     it showed - a Vietnamese interface spelled out in an English voice. */
  useEffect(() => {
    document.documentElement.lang = language;
  }, [language]);
  /* The side column (HIG 3.16): whether it shows, which of a document's
     lists it shows, its width and the note to land on - all in
     `useSideColumn`, under the rules in ui/sidebarState.ts. */
  const inBook = tab === "library" && openBook !== null;
  const { side, dispatchSide, sideOpen, sideWidth, resizeSide, sideTab, notesFocus, setNotesFocus,
    previewSide, holdPreview, leavePreview, dismissPreview } = useSideColumn(inBook, openBook?.id);
  /* Where the column's body is, for the reader to render a book's lists
     into (a portal). A callback ref, so the reader re-renders when the
     column comes and goes. */
  const [sideSlot, setSideSlot] = useState<HTMLElement | null>(null);
  const [previewSlot, setPreviewSlot] = useState<HTMLElement | null>(null);
  const previewRoot = useRef<HTMLDivElement>(null);
  const previewTab = inBook && !sideOpen ? side.preview : null;

  useEffect(() => {
    if (!previewTab) return;
    const outside = (event: PointerEvent) => {
      const target = event.target as HTMLElement;
      if (previewRoot.current?.contains(target) || target.closest("[data-reader-list]")) return;
      dismissPreview();
    };
    const escape = (event: KeyboardEvent) => {
      if (event.key !== "Escape" || event.defaultPrevented) return;
      event.preventDefault();
      if (previewRoot.current?.contains(document.activeElement)) {
        document.querySelector<HTMLButtonElement>(`[data-reader-list="${previewTab}"] button`)?.focus();
      }
      dismissPreview();
    };
    window.addEventListener("pointerdown", outside);
    window.addEventListener("keydown", escape);
    return () => {
      window.removeEventListener("pointerdown", outside);
      window.removeEventListener("keydown", escape);
    };
  }, [previewTab, dismissPreview]);
  useEffect(() => {
    if (readerPanel || hubOpen || voicesOpen || pronounceOpen) dismissPreview();
  }, [readerPanel, hubOpen, voicesOpen, pronounceOpen, dismissPreview]);
  useEffect(() => {
    if (readerPanel || hubOpen || voicesOpen || pronounceOpen) updater.dismiss();
  }, [readerPanel, hubOpen, voicesOpen, pronounceOpen, updater.dismiss]);
  /* And where a home screen's actions stand: the toolbar's trailing
     cluster, the way a book's stand beside its title. */
  const [actionsSlot, setActionsSlot] = useState<HTMLElement | null>(null);
  const [readingActionSlot, setReadingActionSlot] = useState<HTMLElement | null>(null);
  /** "Take me to where reading would resume" - the stamp lets the same place
   * be asked for twice. */
  const [reveal, setReveal] = useState<{ segmentId: string; at: number } | null>(null);
  /* Not a boolean: the panel is drawn in a PORTAL now (see the read button),
     so it carries the anchor it was opened from. */
  const [resumeTip, setResumeTip] = useState<{ centre: number; top: number } | null>(null);
  /* The preview belongs to the button at rest. Starting a reading takes the
     button away without a mouseleave, so the open state outlived the press:
     a refused reading came back to idle with the preview open over the line
     saying why (27/09). Closed when a reading starts, it stays closed until
     the pointer comes back - the press rule of every tooltip (HIG 3.13). */
  useEffect(() => {
    if (reading !== "idle") setResumeTip(null);
  }, [reading, translating]);
  /* What a paid voice would cost this press of the button, and how far the
     press reaches. `null` estimate means "still counting", and the button
     stays disabled until it is not - the owner's rule (04/09): nobody spends
     money by pressing a button that had not yet told them the price. */
  const [scope, setScope] = useState<number | null>(storedScope);
  const [budget, setBudget] = useState<number | null>(null);
  const [estimate, setEstimate] = useState<Estimate | null>(null);
  // An export holds the engine the way a reading does; every read button
  // waits for it rather than queueing a reading behind a file. Owned here,
  // not by the Paste screen, so leaving the screen does not lose it.
  const exportJob = useExport();
  const exporting = exportJob.job.kind === "running";
  exportBusy.current = exporting;
  useEffect(() => {
    if (exporting) { translationPending.current = null; translationWorking.current = false; setTranslating(false); }
  }, [exporting]);
  const [quitExportOpen, setQuitExportOpen] = useState(false);
  const quitAfterExport = useRef(false);
  useEffect(() => {
    const off = listen("export:quit-requested", () => setQuitExportOpen(true));
    return () => { void off.then(unlisten => unlisten()); };
  }, []);
  useEffect(() => {
    if (!exporting) setQuitExportOpen(false);
    if (!exporting && quitAfterExport.current) {
      quitAfterExport.current = false;
      void invoke("exit_now");
    }
  }, [exporting]);
  // The text the review's sentences came from: edit it and they no longer
  // exist, so the review ends and the engine lets the takes go.
  const [reviewOpen, setReviewOpen] = useState(false);
  const exportedText = useRef<string | null>(null);
  const [estimateFailed, setEstimateFailed] = useState(false);
  /** Provider id → whether a key is stored. Never the key: the engine
   *  answers `config.get` for these with the fact and nothing else. */
  const [keysSet, setKeysSet] = useState<Record<string, boolean>>({});
  const [spent, setSpent] = useState(0);
  const [readingSize, setReadingSize] = useState(storedReadingSize);
  const [readingMode, setReadingMode] = useState<ReadingMode>(storedReadingMode);
  const chooseReadingMode = useCallback((next: ReadingMode) => {
    rememberReadingMode(next);
    setReadingMode(next);
  }, []);
  /* The finer setting of the page (ui/readingPrefs), and the two panels the
     book's toolbar opens: reading settings and search in the book (owner,
     06/09: "học hỏi theo Apple Books"). One floating layer at a time. */
  const [prefs, setPrefs] = useState<ReadingPrefs>(storedReadingPrefs);
  const choosePrefs = useCallback((next: ReadingPrefs) => {
    rememberReadingPrefs(next);
    setPrefs(next);
  }, []);
  /* The quick voice menu opens upward over the floating reading status. */
  const [voiceMenuOpen, setVoiceMenuOpen] = useState(false);

  const paidVoice = isPaidVoice(voiceId);
  /* Whether there is anything to put a price ON. An empty paste box is not
     a reading that is still being counted - it is no reading at all, and a
     button claiming "Đang tính…" over an empty box counts for ever. */
  // RE-PLAY-029: a translated paste is read by a local voice - nothing to price.
  const pasteTranslated = translates(translation.settings, "paste");
  const libraryTranslated = translates(translation.settings, "library");
  const pricing = paidVoice && !(tab === "paste" && pasteTranslated) && !(tab === "library" && openBook !== null && libraryTranslated)
    && (openBook !== null || content.trim().length > 0);

  /* Re-price whenever anything the price depends on moves: the book, where
     the voice would resume, which voice, how far. Every one of those changes
     the number in the button, so every one of them must invalidate it first
     - a stale price on a button that spends money is worse than no price. */
  useEffect(() => {
    // Priced on BOTH screens. A paste can be 100,000 characters, which is one
    // press of a button and ten dollars on the dearer voices - it was the
    // case that needed the number most and the one screen that never had it.
    const params = openBook
      ? {
        book_id: openBook.id,
        segment_id: position ?? openBook.segment_id ?? null,
        voice_id: voiceId,
        chapters: readingScope(voiceId, scope),
        rate,
      }
      : content.trim()
        ? { text: content, voice_id: voiceId, rate }
        : null;
    if (!params || !voiceId) {
      setEstimate(null);
      return;
    }
    let live = true;
    setEstimate(null);
    setEstimateFailed(false);
    void invoke<{ result: Estimate & { spent_usd?: number } }>("engine_request", {
      method: "estimate",
      params,
    })
      .then((reply) => {
        if (!live) return;
        setEstimate(reply.result);
        setSpent(reply.result.spent_usd ?? 0);
      })
      .catch((error) => {
        // The button stays LOCKED - guessing a price would be the one thing
        // worse than waiting - but it says so rather than sitting there
        // claiming to still be counting.
        console.error(error);
        if (live) setEstimateFailed(true);
      });
    return () => {
      live = false;
    };
    // `noteReading` is in the list because the engine prices what it would
    // actually say: switching footnotes from short to full adds their words
    // to the bill. The setting is written before this runs (`remember` is
    // synchronous with the choice, the effect follows the render), and the
    // engine answers requests in the order they arrive. `rate` only moves
    // the time forecast that rides along (HIG 3.24), never the price.
  }, [openBook, position, voiceId, scope, content, noteReading, rate, pronounceVersion]);

  const changeScope = useCallback((chapters: number | null) => {
    setScope(chapters);
    rememberScope(chapters);
  }, []);

  const changeReadingSize = useCallback((step: number) => {
    setReadingSize((current) => {
      const index = READING_SIZES.indexOf(current) + step;
      const next = READING_SIZES[Math.min(READING_SIZES.length - 1, Math.max(0, index))];
      rememberReadingSize(next);
      return next;
    });
  }, []);

  const applyLanguage = useCallback((next: Language) => {
    setLanguage(next);
    setLanguageState(next);
    void invoke("engine_request", {
      method: "config.set",
      params: { key: "ui_language", value: next },
    }).catch(() => undefined);
  }, []);

  /** Speech choices outlive the window, exactly as they did in the Qt shell. */
  const remember = useCallback((key: string, value: string | number) => {
    void invoke("engine_request", {
      method: "config.set",
      params: { key, value },
    }).catch(() => undefined);
  }, []);
  /** The voice last chosen under each language, so switching back to a
   * language brings its voice back. Read once at start-up, written when a
   * voice is picked. */
  const voiceByLanguage = useRef<Record<string, string>>({});
  /* Whether start-up has finished reading the saved voice. Until it has,
     the catalogue arrives with no voice chosen yet, and the one automatic
     voice change below would take that for "nothing fits" and write the
     first voice over the saved one before the saved one was even read -
     every launch, on every Mac (seen 15/09: the owner's choice replaced by
     the first Vietnamese voice). */
  const startupSettled = useRef(false);
  /* A mirror of `readingLanguage` for callbacks that must not be rebuilt
     on every change of it: the shortcut's reading closure, the voice
     memory. */
  const readingLanguageRef = useRef<ReadingLanguage>("vi");
  const chooseReadingLanguage = useCallback((language: ReadingLanguage) => {
    readingLanguageRef.current = language;
    setReadingLanguage(language);
    remember("reading_language", language);
  }, [remember]);
  const rememberVoice = useCallback((id: string) => {
    setVoiceId(id);
    remember("voice", id);
    // A voice made for one language moves the reading language to it - the
    // mid-reading switcher lists every marked voice, and picking Heart there
    // is choosing English. A voice that names none (OpenAI) is filed under
    // the language whose tab it was picked from.
    const language = languageOfVoice(voices.find((voice) => voice.id === id))
      ?? readingLanguageRef.current;
    voiceByLanguage.current[language] = id;
    remember(`voice_${language}`, id);
    if (language !== readingLanguageRef.current) chooseReadingLanguage(language);
  }, [remember, voices, chooseReadingLanguage]);
  const rememberRate = useCallback((value: number) => {
    setRate(value);
    remember("rate", value);
  }, [remember]);
  const rememberChime = useCallback((value: Chime) => {
    setChime(value);
    remember("chapter_chime", value);
  }, [remember]);
  const rememberNoteReading = useCallback((value: NoteReading) => {
    setNoteReading(value);
    remember("note_reading", value);
  }, [remember]);
  const refreshKeys = useCallback(() => {
    for (const provider of PROVIDERS) {
      void invoke<{ result: { set?: boolean } }>("engine_request", {
        method: "config.get",
        params: { key: provider.settingsKey },
      })
        .then((reply) =>
          setKeysSet((current) => ({ ...current, [provider.id]: reply.result.set === true })),
        )
        .catch(() => undefined);
    }
  }, []);

  useEffect(refreshKeys, [refreshKeys]);

  /** Save a key, then CHECK it by asking for the catalogue again.
   *
   * A provider that answers with no voices has not been set up, whatever the
   * key looked like - and being told that while typing beats being told
   * mid-chapter, when a reading somebody was waiting for stops instead. */
  /* The engine asks the PROVIDER whether this key works, and only saves it
     if the answer is yes.

     What this replaced: save it, re-list the catalogue, and take "a paid
     voice appeared" as proof. That is proof for a provider whose catalogue
     is a live authenticated call - and none at all for OpenAI, whose nine
     voices are a constant that never leaves this Mac. Any non-empty string
     was accepted and the panel said it had been checked; the first thing
     that actually knew was a chapter half read (owner, 04/09). */
  const saveKey = useCallback(async (provider: string, key: string) => {
    const reply = await invoke<KeyReply>(
      "engine_request",
      { method: "config.verify_key", params: { provider, value: key } },
    ).catch(() => null);
    // Which `ok` counts is decided in keyVerdict, which has tests on it.
    const { ok, code } = keyVerdict(reply);
    if (ok) {
      const list = await invoke<Voice[]>("engine_voices").catch(() => [] as Voice[]);
      setVoices(list);
    }
    setKeysSet((current) => ({ ...current, [provider]: ok }));
    return { ok, code };
  }, []);

  const changeBudget = useCallback((usd: number | null) => {
    setBudget(usd);
    remember("external_voice_budget", usd === null ? "" : String(usd));
  }, [remember]);
    const rememberShortlist = useCallback((ids: string[]) => {
    storedShortlist.current.touched = true;
    setShortlist(ids);
    // config.* is answered between audio chunks, so this saves even while a
    // chapter is being read - which is exactly when the list gets edited.
    remember("voice_shortlist", serializeShortlist(ids));
  }, [remember]);
  const rememberFavorites = useCallback((ids: string[]) => {
    storedFavorites.current.touched = true;
    setFavorites(ids);
    remember("voice_favorites", serializeShortlist(ids));
  }, [remember]);

  /* Nothing here moves the voice when a book opens. It did, for a day: a
     book opened in a voice made for its language, and the effect re-ran on
     every voice change and put the old one back - the loudest way of
     forcing "the right voice" the app ever had. The owner's decision
     (15/09): the voice is the reader's, and the app SUGGESTS - see `hint`
     below, the settings panel and the chip. */

  /** A reader's word about which language the open book is in.
   *
   * The engine answers with what the book is in NOW - the language it chose
   * when the decision was withdrawn, not the one that was just cleared - so
   * the panel shows the real answer rather than an optimistic one. Anything
   * else and withdrawing a decision would leave the row on the language that
   * had just been removed.
   */
  const setBookLanguage = useCallback((language: string | null) => {
    setOpenBook((book) => {
      if (!book) return book;
      void invoke<{
        result: {
          language?: string;
          language_set?: boolean;
          language_detected?: string;
        };
      }>(
        "engine_request",
        {
          method: "book.set_language",
          params: { book_id: book.id, language },
        },
      )
        .then((answer) => {
          const settled = answer?.result;
          if (!settled?.language) return;
          setOpenBook((current) =>
            current && current.id === book.id
              ? {
                  ...current,
                  language: settled.language,
                  language_set: Boolean(settled.language_set),
                  language_detected: settled.language_detected,
                }
              : current,
          );
        })
        .catch(() => undefined);
      return book;
    });
  }, []);

  const { accelerator, change: changeShortcut } = useShortcut();
  const speech = useRef({ voiceId: "", rate: 1.0 });
  speech.current = { voiceId, rate };
  where.current = position;

  useEffect(() => {
    // FIRST, because the engine answers one request at a time and this is
    // the one that decides which screen to show: until it lands the window
    // is blank. It used to queue behind the voice listing, which loaded
    // the model - 1.5-2 s of nothing on screen at every launch (measured
    // 14/09), more with a paid provider to ask over the network.
    //
    // The first-run screen shows only while NOTHING on this Mac can read:
    // no model of either language and no provider key. A key counts before
    // its voices are listed - they arrive by event, and an API-only reader
    // must not see the setup screen flash on every launch.
    const keys = Promise.all(PROVIDERS.map((provider) =>
      invoke<{ result: { set?: boolean } }>("engine_request", {
        method: "config.get", params: { key: provider.settingsKey },
      })
        .then((reply) => [provider.id, reply.result.set === true] as const)
        .catch(() => [provider.id, false] as const)));
    Promise.all([
      invoke<{ result: ModelStatus }>("engine_request", { method: "model.status", params: {} }),
      keys,
    ])
      .then(([reply, found]) => {
        models.setStatus(reply.result);
        const keysSet = Object.fromEntries(found);
        setKeysSet((current) => ({ ...current, ...keysSet }));
        setGate(firstRunNeeded(reply.result, keysSet) ? "setup" : "ready");
      })
      // A dead engine still deserves a visible app: errors surface on use,
      // a blank window surfaces nothing.
      .catch(() => setGate("ready"));
    // The Qt shell remembered the voice and the speed; losing that in the
    // rewrite would be a downgrade nobody asked for. Same settings file, same
    // two keys, so an existing choice carries over.
    invoke<Voice[]>("engine_voices")
      .then(async (list) => {
        setVoices(list);
        setVoicesError(null);
        // The language tab opens where it was left; failing that, on the
        // saved voice's language; failing that, on the interface's. Read
        // before the voices are looked at: a Mac with no voice yet still
        // opens its panel on the language the reader last chose.
        const storedLanguage = await invoke<{ result: { value: string | null } }>(
          "engine_request",
          { method: "config.get", params: { key: "reading_language" } },
        ).catch(() => null);
        const saved = await invoke<{ result: { value: string | null } }>(
          "engine_request",
          { method: "config.get", params: { key: "voice" } },
        ).catch(() => null);
        const before = saved?.result.value;
        const known = before ? list.find((voice) => voice.id === before) : undefined;
        const opening = initialReadingLanguage(storedLanguage?.result.value, known, currentLanguage());
        readingLanguageRef.current = opening;
        setReadingLanguage(opening);
        if (!list.length) {
          startupSettled.current = true;
          return;
        }
        for (const language of ["vi", "en"]) {
          const chosen = await invoke<{ result: { value: string | null } }>(
            "engine_request",
            { method: "config.get", params: { key: `voice_${language}` } },
          ).catch(() => null);
          if (chosen?.result.value) voiceByLanguage.current[language] = chosen.result.value;
        }
        // The voice saved before there was a memory per language is filed
        // under the language it was made for, so switching languages and
        // back finds it again.
        const madeFor = languageOfVoice(known);
        if (madeFor && !voiceByLanguage.current[madeFor] && known) {
          voiceByLanguage.current[madeFor] = known.id;
          remember(`voice_${madeFor}`, known.id);
        }
        // Inside this chain because the starting five have to be filtered
        // against the catalogue this build actually ships.
        const kept = await invoke<{ result: { value: string | null } }>(
          "engine_request",
          { method: "config.get", params: { key: "voice_shortlist" } },
        ).catch(() => null);
        storedShortlist.current = { value: kept?.result.value ?? null, touched: false };
        setShortlist(initialShortlist(kept?.result.value, list));
        const starred = await invoke<{ result: { value: string | null } }>(
          "engine_request",
          { method: "config.get", params: { key: "voice_favorites" } },
        ).catch(() => null);
        storedFavorites.current = { value: starred?.result.value ?? null, touched: false };
        setFavorites(initialFavorites(starred?.result.value, list));
        const wanted = saved?.result.value;
        // A remembered voice that this build no longer ships must not leave
        // the picker empty - fall back to the first one, as the Qt shell did.
        // A remembered PAID voice may simply not be listed yet - its
        // provider is still being asked in the background - so the wish is
        // kept until the catalogue event says whether it can be honoured.
        const present = Boolean(wanted && list.some((voice) => voice.id === wanted));
        if (wanted && !present) stillWanted.current = { id: wanted, fallback: list[0].id };
        // Failing the saved voice: the first that fits the language the
        // tab opens on, so an English-only Mac does not start on nothing
        // while its six voices sit further down the list.
        const fallback = list.find((voice) => voice.id === voiceForTab(null, offeredFor(list, [], "", opening))) ?? list[0];
        const starting = present ? (wanted as string) : fallback.id;
        setVoiceId(starting);
        // The tab follows the voice in use: a Mac with the English model
        // alone starts on Heart, and its panel must open on English, not on
        // an empty Vietnamese tab beside a speaking English voice.
        const spoken = languageOfVoice(list.find((voice) => voice.id === starting));
        if (spoken && spoken !== opening) {
          readingLanguageRef.current = spoken;
          setReadingLanguage(spoken);
        }
        startupSettled.current = true;
      })
      .catch((error) => {
        console.error(error);
        setVoicesError(engineMessage(error));
        // Settled all the same: a Mac whose first listing failed must
        // still get its first voice when a download brings one.
        startupSettled.current = true;
      });
    invoke<{ result: { value: string | null } }>("engine_request", {
      method: "config.get",
      params: { key: "external_voice_budget" },
    })
      .then((reply) => {
        const saved = Number(reply.result.value);
        if (Number.isFinite(saved) && saved > 0) setBudget(saved);
      })
      .catch(() => undefined);
    invoke<{ result: { value: string | null } }>("engine_request", {
      method: "config.get",
      params: { key: "rate" },
    })
      .then((reply) => {
        const saved = Number(reply.result.value);
        if (RATES.includes(saved)) setRate(saved);
      })
      .catch(() => undefined);
    // The engine treats an unwritten setting as the default, never as
    // "off"; the panel shows the same: an unknown value leaves the default.
    invoke<{ result: { value: string | null } }>("engine_request", {
      method: "config.get",
      params: { key: "chapter_chime" },
    })
      .then((reply) => {
        const saved = reply.result.value;
        if (CHIMES.includes(saved as Chime)) setChime(saved as Chime);
      })
      .catch(() => undefined);
    invoke<{ result: { value: string | null } }>("engine_request", {
      method: "config.get",
      params: { key: "note_reading" },
    })
      .then((reply) => {
        const saved = reply.result.value;
        if (NOTE_READINGS.includes(saved as NoteReading)) setNoteReading(saved as NoteReading);
      })
      .catch(() => undefined);
    invoke<{ result: { value: string | null } }>("engine_request", {
      method: "config.get",
      params: { key: "ui_language" },
    })
      .then((reply) => {
        if (reply.result.value === "en" || reply.result.value === "vi") {
          setLanguage(reply.result.value);
          setLanguageState(reply.result.value);
          return;
        }
        // Never chosen: the Mac's language, remembered as the starting
        // point so the engine reads pasted text in it too.
        return invoke<string[]>("system_languages").then((preferred) => applyLanguage(systemLanguage(preferred)));
      })
      .catch(() => undefined);
  }, []);

  /* What the engine says on its own, after being asked nothing: a reading
     moved, finished or found its voice; a provider's catalogue arrived; a
     selection was captured somewhere else; money was spent. Registered once
     on mount, released on unmount - a second effect, not a second timing:
     it runs straight after the one above, as it did when the two were one
     block, and both are torn down together. */
  useEffect(() => {
    const done = listen<{ ok: boolean; error?: string }>(
      "reading:done",
      (event) => {
        if (translationWorking.current) return;
        // RE-PLAY-032: a translated book reads a chapter at a time; at a
        // chapter's end, carry on into the next while the press reaches it.
        const going = bookTranslation.current;
        if (going && event.payload.ok && going.next) {
          continueBook.current(going.next);
          return;
        }
        bookTranslation.current = null;
        // A reading that failed must say so; a silent stop reads as a bug.
        onPlayer({
          type: "done",
          error: event.payload.ok ? null : event.payload.error ?? null,
        });
        // Whatever it was, it is over: the preview row goes back to offering
        // Play, and nothing is left to restart in another voice.
        setPreviewing(null);
        current.current = null;
      },
    );
    const moved = listen<{ segment_id: string; figure_id?: string; remaining_s?: number }>(
      "reading:position",
      (event) => {
        setPosition(event.payload.segment_id);
        setRemaining(
          typeof event.payload.remaining_s === "number" ? event.payload.remaining_s : null,
        );
        // The cue for a picture rides the same playback-anchored event, so
        // the picture comes into view when the ear hears "Xem hình 3", not
        // when the model wrote it.
        setFigureCue(event.payload.figure_id ?? null);
      },
    );
    const started = listen("reading:started", () => onPlayer({ type: "voice" }));
    // A paid provider's catalogue arrives after the first listing, fetched
    // in the background so the launch never waits on the network. The
    // engine says when it is in; the list grows, the choice stays.
    const catalogue = listen("engine:voices", () => {
      invoke<Voice[]>("engine_voices")
        .then((list) => {
          // An empty list is a real answer now - the last model removed,
          // no key - not a listing to wait out.
          setVoices(list);
          if (!list.length) return;
          // Re-read the stored shortlist against the whole catalogue, so a
          // paid voice whose model moved is re-homed the way it would have
          // been had its provider answered in time - unless the person has
          // edited the list since, in which case their edit stands.
          if (!storedShortlist.current.touched) {
            setShortlist(initialShortlist(storedShortlist.current.value, list));
          }
          if (!storedFavorites.current.touched) {
            setFavorites(initialFavorites(storedFavorites.current.value, list));
          }
          const wish = stillWanted.current;
          if (wish && list.some((voice) => voice.id === wish.id)) {
            stillWanted.current = null;
            // Only if nobody chose something else in the meantime.
            setVoiceId((current) => (current === wish.fallback ? wish.id : current));
          }
        })
        .catch(() => undefined);
    });
    // The global shortcut hands the captured text to the webview, which owns
    // the voice and rate, and the webview asks the engine to speak it.
    const external = listen<{ text: string; capture_id?: number }>("reading:external", (event) => {
      if (exportBusy.current) return;
      const captured = event.payload.text;
      const at = Date.now();
      const { settings, ready, voices } = translationContext.current;
      const translated = translates(settings, "scan");
      const translatedVoice = translated ? translationVoice(settings, voices) : null;
      if (!ready || (translated && !translatedVoice)) {
        void invoke("stop_reading");
        onPlayer({ type: "failed", error: text(!ready ? "translation.save_failed" : "translation.voice_missing") });
        return;
      }
      translationPending.current = at;
      translationWorking.current = translated;
      setTranslating(translated);
      setScanVoice(translatedVoice);
      // Translation entries are added only once their spoken text is known,
      // so paragraph ids always belong to what the user hears.
      if (!translated) {
        setExternalHistory(history => [{ at, text: captured }, ...history].slice(0, 50));
        keepInHistory("scan", captured);
      }
      setReadingAt(at);
      onPlayer({ type: "start" });
      setOrigin({ kind: "external" });
      current.current = translated ? null : { kind: "text", text: captured };
      setPosition(null);
      invoke<TranslationResult | null>("read_selection_text", {
        text: captured,
        captureId: event.payload.capture_id,
        entryId: at,
        voiceId: speech.current.voiceId,
        rate: speech.current.rate,
        translation: translated ? { ...settings, voice_id: translatedVoice } : null,
      }).then(result => {
        if (translationPending.current !== at) return;
        translationPending.current = null; translationWorking.current = false;
        setTranslating(false);
        if (!result) { onPlayer({ type: "stop" }); current.current = null; return; }
        if (result.target) {
          setExternalHistory(history => [{ at, text: result.text, original: captured, target: result.target!, voiceId: result.voice_id }, ...history].slice(0, 50));
          keepInHistory("scan", result.text, { original: captured, target: result.target! });
          current.current = { kind: "text", text: result.text };
          setScanVoice(result.voice_id);
        }
      }).catch(error => {
        if (translationPending.current !== at) return;
        translationPending.current = null; translationWorking.current = false;
        setTranslating(false);
        onPlayer({ type: "failed", error: translated ? text(translationError(error)) : String(error) });
      });
    });
    const translationReady = listen<{ entry_id: number }>("reading:translation_ready", event => {
      if (translationPending.current !== event.payload.entry_id) return;
      translationWorking.current = false;
      setTranslating(false);
    });
    const externalState = listen<{ reason: string }>(
      "external:status",
      (event) => setExternalStatus(event.payload.reason),
    );
    /* The running total, as the engine counts it up.
     *
     * It also rides back on every `estimate` reply, and that was the ONLY
     * way it moved until 10/09 - so auditioning five paid voices left the
     * figure under "Phiên này đã tiêu" exactly where it started, while the
     * panel above it says previewing is charged to the ceiling. Estimates
     * re-run when the book, position, voice, scope or text changes; tapping
     * Preview changes none of those.
     *
     * The engine already emitted this and the Rust host already forwarded it
     * under `engine:<name>`; nothing was listening. Assignment, not
     * addition: `usd` is the session's whole total, from one counter that
     * only grows while the app is open. A superseded reading's spend is
     * deliberately NOT filtered out the way its audio is - money that went
     * out was still spent. */
    const spent = listen<{ usd: number }>(
      "engine:spend",
      (event) => setSpent(event.payload.usd),
    );
    return () => {
      done.then((unlisten) => unlisten());
      moved.then((unlisten) => unlisten());
      catalogue.then((unlisten) => unlisten());
      started.then((unlisten) => unlisten());
      external.then((unlisten) => unlisten());
      externalState.then((unlisten) => unlisten());
      translationReady.then(unlisten => unlisten());
      spent.then((unlisten) => unlisten());
    };
  }, []);

  const startReading = useCallback(async () => {
    if (!content.trim() || !voiceId || exporting) return;
    bookTranslation.current = null;
    const { settings, ready, voices } = translationContext.current;
    // RE-PLAY-029: Paste reads through translation when its own switch is on.
    const translated = translates(settings, "paste");
    const translatedVoice = translated ? translationVoice(settings, voices) : null;
    if (translated && (!ready || !translatedVoice)) {
      onPlayer({ type: "failed", error: text(!ready ? "translation.save_failed" : "translation.voice_missing") });
      return;
    }
    const at = Date.now();
    translationPending.current = translated ? at : null;
    translationWorking.current = translated;
    setTranslating(translated);
    setScanVoice(translatedVoice);
    setPasteTranslation(null);
    onPlayer({ type: "start" });
    setOrigin({ kind: "paste" });
    setPosition(null);
    if (!translated) {
      current.current = { kind: "text", text: content };
      keepInHistory("paste", content);
      try {
        await invoke("read_text", { text: content, segmentId: null, voiceId, rate });
      } catch (error) {
        console.error(error);
        onPlayer({ type: "failed", error: String(error) });
      }
      return;
    }
    // Nothing to switch voices on, or to keep in History, until the spoken
    // text is known - the same order as a translated selection.
    current.current = null;
    const original = content;
    try {
      const result = await invoke<TranslationResult | null>("read_text_translated", {
        text: original, rate, translation: { ...settings, voice_id: translatedVoice },
      });
      if (translationPending.current !== at) return;
      translationPending.current = null; translationWorking.current = false;
      setTranslating(false);
      if (!result) { onPlayer({ type: "stop" }); return; }
      current.current = { kind: "text", text: result.text };
      setScanVoice(result.voice_id);
      if (result.target) {
        setPasteTranslation({ text: result.text, target: result.target });
        keepInHistory("paste", result.text, { original, target: result.target });
      }
    } catch (error) {
      if (translationPending.current !== at) return;
      translationPending.current = null; translationWorking.current = false;
      setTranslating(false);
      onPlayer({ type: "failed", error: text(translationError(error)) });
    }
  }, [content, voiceId, rate, exporting, keepInHistory]);

  /** RE-PLAY-032: the kept translations of the open book, for the page. */
  const loadBookTranslations = useCallback((bookId: string, target: string) => {
    invoke<{ result: { items: Record<string, string> } }>("engine_request", { method: "translation.list", params: { book_id: bookId, target } })
      .then(reply => setBookTranslations({ bookId, target, items: reply.result.items ?? {} }))
      .catch(() => undefined);
  }, []);

  const readBookTranslated = useCallback(async (bookId: string, segmentId: string | null, left: number | null) => {
    const { settings, ready, voices } = translationContext.current;
    const translatedVoice = translationVoice(settings, voices);
    if (!ready || !translatedVoice) {
      onPlayer({ type: "failed", error: text(!ready ? "translation.save_failed" : "translation.voice_missing") });
      return;
    }
    const at = Date.now();
    translationPending.current = at;
    translationWorking.current = true;
    setTranslating(true);
    setScanVoice(translatedVoice);
    bookTranslation.current = { bookId, target: settings.target, voiceId: translatedVoice, next: null, left };
    try {
      const result = await invoke<{ target: string; voice_id: string; next_segment_id: string | null; new_chapter?: boolean } | null>("read_book_translated", {
        bookId, segmentId, rate, translation: { ...settings, voice_id: translatedVoice },
      });
      if (translationPending.current !== at) return;
      translationPending.current = null; translationWorking.current = false;
      setTranslating(false); setBookTranslating(null);
      if (!result) { bookTranslation.current = null; onPlayer({ type: "stop" }); return; }
      // Carrying on inside this chapter costs nothing of the press's scope;
      // a new chapter takes one (RE-PLAY-035).
      const newChapter = result.new_chapter !== false;
      const leftAfter = left === null || !newChapter ? left : left - 1;
      const next = newChapter && leftAfter === 0 ? null : result.next_segment_id;
      bookTranslation.current = { bookId, target: result.target, voiceId: result.voice_id, next, left: leftAfter };
      loadBookTranslations(bookId, result.target);
    } catch (error) {
      if (translationPending.current !== at) return;
      translationPending.current = null; translationWorking.current = false;
      setTranslating(false); setBookTranslating(null);
      bookTranslation.current = null;
      onPlayer({ type: "failed", error: text(translationError(error)) });
    }
  }, [rate, loadBookTranslations]);

  const readBookFrom = useCallback(async (segmentId: string | null) => {
    // A paragraph clicked while an export runs would queue behind it.
    if (!openBook || !voiceId || exporting) return;
    // A book already in the target language reads as it is.
    if (translates(translationContext.current.settings, "library") && openBook.language !== translationContext.current.settings.target) {
      onPlayer({ type: "start" });
      setRemaining(null);
      setOrigin({ kind: "book", book: openBook });
      current.current = null;
      void readBookTranslated(openBook.id, segmentId, readingScope(voiceId, scope));
      return;
    }
    bookTranslation.current = null;
    translationPending.current = null; translationWorking.current = false;
    setTranslating(false);
    onPlayer({ type: "start" });
    setRemaining(null);
    setOrigin({ kind: "book", book: openBook });
    current.current = { kind: "book", bookId: openBook.id };
    try {
      await invoke("read_book", {
        // How far this press may reach. Outside it, nothing is ever sent -
        // which for a paid voice is the difference between a chapter and a
        // book.
        bookId: openBook.id, segmentId, voiceId, rate, chapters: readingScope(voiceId, scope),
      });
    } catch (error) {
      console.error(error);
      onPlayer({ type: "failed", error: String(error) });
    }
  }, [openBook, voiceId, rate, scope, exporting, readBookTranslated]);
  continueBook.current = (segmentId: string) => {
    const going = bookTranslation.current;
    if (going) void readBookTranslated(going.bookId, segmentId, going.left);
  };
  // The page shows the kept translations of the open book while the Library
  // translates, and none otherwise (RE-PLAY-032).
  useEffect(() => {
    if (openBook && libraryTranslated && openBook.language !== translation.settings.target) loadBookTranslations(openBook.id, translation.settings.target);
    else setBookTranslations(null);
  }, [openBook, libraryTranslated, translation.settings.target, loadBookTranslations]);
  // RE-PLAY-035: ReadEase's own translator is started as a screen that
  // translates opens, so the first translation does not wait ~6 s for it.
  const translatesHere = (tab === "paste" && pasteTranslated)
    || (tab === "external" && translates(translation.settings, "scan"))
    || (tab === "library" && openBook !== null && libraryTranslated);
  const ownTranslator = translation.settings.provider === "readease" || translation.settings.provider === "auto";
  useEffect(() => {
    if (translatesHere && ownTranslator) void invoke("prewarm_translator").catch(() => undefined);
  }, [translatesHere, ownTranslator]);
  useEffect(() => {
    const progress = listen<{ done: number; total: number }>("reading:book_translating", event => {
      setBookTranslating(event.payload.done < event.payload.total ? event.payload : null);
    });
    return () => { progress.then(unlisten => unlisten()); };
  }, []);

  /** Change the voice, and carry on with it.
   *
   * The engine has no "swap the voice mid-sentence": a voice is chosen when a
   * reading starts. So this restarts the SAME reading at the part the ear had
   * reached - the paragraph in a book, the part of a pasted passage - which is
   * why plain reads were given addressable parts. The seam is the start of the
   * current paragraph, not the current word; anything finer would need the
   * engine to know where in the audio it is.
   *
   * The new id is passed as an argument rather than read back from state:
   * `setVoiceId` has not landed by the time this issues the request, and the
   * closure would send the old voice - the shell's oldest trap.
   */
  const switchVoice = useCallback((id: string) => {
    rememberVoice(id);
    const live = current.current;
    if (player.reading === "idle" || live === null || live.kind === "preview") return;
    const at = where.current;
    onPlayer({ type: "start" });
    const request = live.kind === "book"
      ? invoke("read_book", { bookId: live.bookId, segmentId: at, voiceId: id, rate, chapters: readingScope(id, scope) })
      : invoke("read_text", {
        text: live.text,
        // A book segment id left over from an earlier reading is not a part
        // of THIS text; the engine would refuse it, so start from the top.
        segmentId: at && at.startsWith("part-") ? at : null,
        voiceId: id,
        rate,
      });
    request.catch((error) => {
      console.error(error);
      onPlayer({ type: "failed", error: String(error) });
    });
  }, [player.reading, rate, rememberVoice, scope]);

  /** The reader picks a language: the tab moves, and the voice last used
   * under it comes back - failing that the first that fits, local before
   * paid. Nothing fits: the tab moves alone and shows how to get a voice. */
  const switchReadingLanguage = useCallback((language: ReadingLanguage) => {
    chooseReadingLanguage(language);
    const wanted = voiceForTab(
      voiceByLanguage.current[language],
      offeredFor(voices, shortlist, voiceId, language),
    );
    if (wanted && wanted !== voiceId) switchVoice(wanted);
  }, [chooseReadingLanguage, voices, shortlist, voiceId, switchVoice]);

  /* The one time the voice moves without a tap: a model was just fetched
     for the language the tab is on, and no voice in use fits that language.
     The reader chose the language and pressed its download - starting its
     first voice is the end of that action, not a choice made for them. A
     paid voice is never chosen this way (`voiceForTab` runs on the local
     ones only here): that would spend money nobody chose to spend. */
  useEffect(() => {
    // Not while start-up is still reading the saved voice: an empty
    // `voiceId` here is "not read yet", not "nothing fits". (Not `!voiceId`
    // either - a Mac that entered with nothing and downloads from the
    // panel has an empty one legitimately, and must get its first voice.)
    if (!startupSettled.current) return;
    if (!voices.length) {
      // Everything that could read is gone: no voice in use, so Read is off.
      if (removalPending.current && voiceId) setVoiceId("");
      removalPending.current = false;
      return;
    }
    const current = voices.find((voice) => voice.id === voiceId);
    if (voiceId && !current) {
      // The voice in use went with a library: the language's remembered or
      // first local voice takes over (never a paid one), else none.
      const next = voiceAfterRemoval(voices, shortlist, voiceId, readingLanguage, voiceByLanguage.current);
      removalPending.current = false;
      if (next) switchVoice(next); else setVoiceId("");
      return;
    }
    removalPending.current = false;
    if (current && canSpeak(current, readingLanguage)) return;
    const local = offeredFor(voices, shortlist, voiceId, readingLanguage)
      .filter((voice) => !isPaidVoice(voice.id));
    const wanted = voiceForTab(voiceByLanguage.current[readingLanguage], local);
    if (wanted && wanted !== voiceId) switchVoice(wanted);
    // Only when the catalogue changes: a tab switch has its own rule.
  }, [voices]);

  /* A library that was just downloaded brings its featured pair onto the
     quick picker (RE-VOICE-021), once: the person can take them off again.
     Stored ids of a library that went are kept, hidden until it is back. */
  useEffect(() => {
    const before = previousStatus.current;
    previousStatus.current = models.status;
    const stored = storedShortlist.current;
    const chosen = stored.touched || Boolean(stored.value);
    const lastVieneu = lastVieneuStatus.current;
    if (models.status && vieneuReady(models.status)) lastVieneuStatus.current = models.status;
    const next = featuredAfterArrival({ shortlist, before, after: models.status, chosen, lastVieneu });
    if (next) rememberShortlist(next);
    // `shortlist` and `rememberShortlist` are read here, so a change of either
    // runs this again: the status is then the one just seen, which is no arrival.
  }, [models.status, shortlist, rememberShortlist]);

  /** Speak one sentence in a voice, so a choice can be heard before it is made.
   *
   * Only when nothing is being read: the engine speaks one thing at a time, so
   * a sample would cancel the chapter it was meant to help you choose for. The
   * origin is cleared with it, or the footer would offer to take you "back" to
   * a book that a preview interrupted.
   */
  const previewVoice = useCallback((id: string) => {
    if (exportBusy.current) return;
    translationPending.current = null; translationWorking.current = false;
    setTranslating(false);
    onPlayer({ type: "start" });
    setOrigin(null);
    current.current = { kind: "preview" };
    setPreviewing(id);
    setPosition(null);
    // In a language this voice can actually speak. One Vietnamese sentence
    // for every voice meant an English-only voice auditioned by stumbling
    // through Vietnamese - which says nothing about the voice.
    const voice = voices.find((candidate) => candidate.id === id);
    const spoken = sampleLanguage(voice ?? {}, currentLanguage());
    invoke("read_text", {
      text: text(spoken === "en" ? "voices.sample_en" : "voices.sample"),
      segmentId: null,
      voiceId: id,
      rate,
      // This sentence is the app's, not the reader's, so the engine may keep
      // the clip - which is what stops a second audition of a paid voice
      // being a second charge.
      appText: true,
    }).catch((error) => {
      console.error(error);
      onPlayer({ type: "failed", error: String(error) });
      setPreviewing(null);
    });
  }, [rate, voices]);

  const readNeighbour = useCallback(async (step: number) => {
    const anchor = position ?? openBook?.segment_id ?? null;
    if (anchor === null) return;
    const here = segments.indexOf(anchor);
    // A plain read (a selection, a pasted passage) reports "part-2", which is
    // not in this book: indexOf gives -1, and -1 + 1 used to walk to the first
    // segment of the book - a skip button that jumped somewhere else entirely.
    if (here < 0) return;
    const index = here + step;
    if (index < 0 || index >= segments.length) return;
    // No stop first: starting a reading cancels the one in flight, in the
    // one place that can do it without a race (the Rust client).
    await readBookFrom(segments[index]);
  }, [segments, position, openBook, readBookFrom]);

  /** One sentence of the last export, as it is in the file - the sample
   * preview's road, so Stop and the player behave as they do for one. */
  const playTake = useCallback((index: number) => {
    const session = exportJob.review?.session;
    if (!session) return;
    onPlayer({ type: "start" });
    setOrigin(null);
    current.current = { kind: "preview" };
    setPreviewing(`take:${index}`);
    setPosition(null);
    invoke("play_take", { session, index }).catch((error) => {
      console.error(error);
      onPlayer({ type: "failed", error: String(error) });
      setPreviewing(null);
    });
  }, [exportJob.review?.session]);

  useEffect(() => {
    if (exportJob.review && exportedText.current !== null && content !== exportedText.current) {
      setReviewOpen(false);
      exportJob.close();
    }
  }, [content, exportJob]);

  const stopPreview = useCallback(() => {
    setPreviewing(null);
    onPlayer({ type: "stop" });
    current.current = null;
    void invoke("stop_reading").catch(() => undefined);
  }, []);

  const stopReading = useCallback(() => {
    // A stop ends a translated book reading too: no next chapter follows it.
    bookTranslation.current = null; setBookTranslating(null);
    translationPending.current = null; translationWorking.current = false;
    setTranslating(false);
    // The transport answers the finger, not the engine: stopping takes a
    // moment on the other side (the engine replies between utterances) and a
    // button that waits for it reads as a button that did nothing.
    onPlayer({ type: "stop" });
    invoke("stop_reading").catch(console.error);
  }, []);

  const togglePause = useCallback(() => {
    if (translating) return;
    if (reading === "reading") {
      onPlayer({ type: "toggle" });
      invoke("pause_audio").catch(console.error);
    } else if (reading === "paused") {
      onPlayer({ type: "toggle" });
      invoke("resume_audio").catch(console.error);
    }
  }, [reading]);

  useEffect(() => {
    if (reading === "idle") setRemaining(null);
  }, [reading]);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.code !== "Space") return;
      const target = event.target as HTMLElement | null;
      if (target && ("value" in target || target.isContentEditable)) return;
      if (reading === "idle") return;
      event.preventDefault();
      void togglePause();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [reading, togglePause]);

  /* The side column's keys (HIG §4). ⌥⌘S folds and unfolds it - Finder's,
     Notes' and Photos' own "Hide/Show Sidebar" chord, and off the ⌃⌘ layer
     the system keeps for itself (⌃⌘Space, ⌃⌘F, ⌃⌘Q, ⌃⌘D; owner, 17/09:
     "tránh các phím tắt thông dụng khác"). ⌘1-⌘4 go to the four screens
     outside a document and to the column's three lists inside one, the
     way Finder and Mail number their views; ⌘F in a document brings the
     search up and puts the cursor in it - and only that: with the search
     already showing it selects the query for typing over, where the
     switch semantics of `show` would have folded the column. Keys are
     read by `code`, not `key`: with ⌥ held the Mac reports "ß" for S. */
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (!event.metaKey || event.ctrlKey) return;
      if (event.altKey && !event.shiftKey && event.code === "KeyS") {
        event.preventDefault();
        dispatchSide({ type: "toggle" });
        return;
      }
      if (event.altKey || event.shiftKey) return;
      if (event.code === "KeyF" && inBook) {
        event.preventDefault();
        const field = sideSlot?.querySelector<HTMLInputElement>('input[type="search"]');
        if (sideOpen && side.tab === "search" && field) {
          field.focus();
          field.select();
        } else {
          dispatchSide({ type: "show", tab: "search" });
        }
        return;
      }
      const digit = /^Digit([1-4])$/.exec(event.code);
      if (!digit) return;
      const nth = Number(digit[1]);
      if (inBook) {
        const lists: SidebarTab[] = ["contents", "notes", "search"];
        if (nth <= lists.length) {
          event.preventDefault();
          dispatchSide({ type: "show", tab: lists[nth - 1] });
        }
      } else {
        // The four screens in the order the column and the mode menu
        // list them (`tabs` then `tools`, declared further down).
        const screens = ["library", "paste", "external", "transfer"];
        event.preventDefault();
        setTab(screens[nth - 1]);
      }
    };
    // In the window the menu bar owns these chords and issues the same
    // commands (HIG 4.1): WebKit hands the keydown to the page first, so a
    // page that also acted would act twice. The browser has no menu.
    if (IN_WINDOW) return;
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [inBook, sideOpen, side.tab, sideSlot]);

  /* One dispatcher for every command the menu bar can issue (HIG 4.1). The
     column's key handler above does the same things by hand in the
     browser; here each name maps to the state it moves. */
  const perform = useCallback((command: MenuCommand) => {
    const showList = (list: SidebarTab) => dispatchSide({ type: "show", tab: list });
    const leaveBook = () => { setOpenBook(null); setSegments([]); };
    switch (command) {
      case "add-to-library":
      case "apple-books":
        leaveBook();
        setTab("library");
        setShelfRequest(command === "add-to-library" ? "add" : "apple-books");
        return;
      case "close-document":
        if (inBook) leaveBook();
        return;
      case "find": {
        if (!inBook) return;
        const field = sideSlot?.querySelector<HTMLInputElement>('input[type="search"]');
        if (sideOpen && side.tab === "search" && field) { field.focus(); field.select(); }
        else showList("search");
        return;
      }
      case "toggle-sidebar":
        dispatchSide({ type: "toggle" });
        return;
      case "go-1": case "go-2": case "go-3": case "go-4": {
        const nth = Number(command.slice(3));
        if (inBook) {
          const lists: SidebarTab[] = ["contents", "notes", "search"];
          if (nth <= lists.length) showList(lists[nth - 1]);
        } else {
          setTab(["library", "paste", "external", "transfer"][nth - 1]);
        }
        return;
      }
      case "text-larger": changeReadingSize(1); return;
      case "text-smaller": changeReadingSize(-1); return;
      case "text-default":
        setReadingSize(DEFAULT_READING_SIZE);
        rememberReadingSize(DEFAULT_READING_SIZE);
        return;
      case "appearance-light": chooseAppearance("light"); return;
      case "appearance-dark": chooseAppearance("dark"); return;
      case "appearance-system": chooseAppearance("system"); return;
      case "play-pause": void togglePause(); return;
      case "stop": stopReading(); return;
      case "read-selection": readSelection(); return;
      case "voice-settings":
        setHubOpen(false); setVoicesOpen(false); setReaderPanel(current => current === "voice" ? null : "voice");
        return;
      case "hub":
        setReaderPanel(null); setVoicesOpen(false); setHubOpen((open) => !open);
        return;
      case "help-guide": case "help-releases":
        void openUrl(HELP_URLS[command]).catch(console.error);
        return;
      case "help-feedback": // RE-HELP-001
        void invoke<FeedbackFacts>("feedback_facts")
          .catch(() => null)
          .then((facts) => openUrl(feedbackUrl(facts)))
          .catch(console.error);
        return;
      case "check-updates":
        setReaderPanel(null); setHubOpen(false); setVoicesOpen(false); setPronounceOpen(false);
        void updater.checkNow();
        return;
      case "help-logs":
        invoke<string | null>("log_path")
          .then((path) => (path ? revealItemInDir(path) : undefined))
          .catch(console.error);
        return;
    }
  }, [inBook, sideOpen, side.tab, sideSlot, changeReadingSize, chooseAppearance, togglePause, stopReading, readSelection, updater.checkNow]);

  /* The menu bar itself, rebuilt when what it says or allows changes; a
     rebuild replaces the previous one. Window only - the browser has no
     bar, and the mock proves the dispatcher instead. */
  const performRef = useRef(perform);
  performRef.current = perform;
  /* The browser has no menu bar, so the dev build hands the dispatcher to
     the render audit - the update sheet (HIG 3.20) opens only from the
     menu, and no cell could render it. Gone from the build. */
  useEffect(() => {
    if (!import.meta.env.DEV || IN_WINDOW) return;
    window.__readeasePerform = (command) => performRef.current(command as MenuCommand);
    return () => { delete window.__readeasePerform; };
  }, []);
  useEffect(() => {
    if (!IN_WINDOW) return;
    let stale = false;
    let installed: Awaited<ReturnType<typeof installAppMenu>> | null = null;
    installAppMenu(
      { inBook, reading, sideOpen, appearance, hasSelection: selection.length > 0, update: updater.signal },
      (command) => performRef.current(command),
    ).then((menu) => {
      if (stale) { void menu.close().catch(() => undefined); return; }
      installed = menu;
    }).catch((error: unknown) => console.error("[menu]", error));
    return () => {
      stale = true;
      if (installed) void installed.close().catch(() => undefined);
    };
  }, [language, inBook, reading, sideOpen, appearance, selection.length > 0, updater.signal.kind, updater.signal.kind === "none" ? "" : updater.signal.version]);

  /* Now Playing (HIG 3.19) and the media keys, in `useNowPlaying`: what
     the system is shown about the reading, and what it sends back. Both
     answer through the same dispatcher as the menu (HIG 4.1). */
  useNowPlaying({
    reading,
    origin,
    chapterTitle: pageInfo?.chapterTitle,
    language,
    inWindow: IN_WINDOW,
    perform: (command) => performRef.current(command),
  });

  /* The shelf's frame-side life - "Đang đọc" for the column, and the
     documents the system asks the app to open (HIG 3.18) - in `useShelf`;
     a document it hands over opens the way a click on the shelf does. */
  const openFromSystem = useCallback((book: LibraryBook) => {
    setTab("library");
    setPosition(null);
    setOpenBook(book);
  }, []);
  const homeShelf = useShelf({ inBook, inWindow: IN_WINDOW, onOpen: openFromSystem, refreshKey: tab });
  const goTab = (next: string) => {
    if (next === "home") { setOpenBook(null); setSelection(""); }
    if (next === "external") setHomeCapture(null);
    setTab(next);
  };

  /* RE-HOME-001: Read is the common entry; reading workspaces follow it.
     Moving notes remains a separate utility. */
  const tabs = useMemo(() => ([
    { value: "home", label: text("nav.home"), icon: <AiSpeakerIcon /> },
    { value: "library", label: text("nav.library"), icon: <BookIcon /> },
    { value: "paste", label: text("nav.paste"), icon: <ClipboardIcon /> },
    { value: "external", label: text("nav.external"), icon: <CursorTextIcon /> },
  ]), [language]);
  const tools = useMemo(() => ([
    { value: "transfer", label: text("nav.transfer"), icon: <TransferIcon /> },
  ]), [language]);
  /* The side column holds the settings too, as SpeakEase's does (owner,
     20/10), and each opens a page of its own (owner, 22/10: "tạo trang
     riêng cho các menu này"). The footer's buttons still open the same
     panels as popovers, for a change made while reading. */
  const settingsItems = useMemo(() => ([
    { value: "set-voice", label: text("settings.voice_title"), icon: <VoiceIcon /> },
    { value: "set-translation", label: text("translation.title"), icon: <ArrowSwapIcon /> },
    { value: "set-pronounce", label: text("pronounce.title"), icon: <TextLargerIcon /> },
    { value: "set-hub", label: text("hub.title"), icon: <ReadingSettingsIcon /> },
  ]), [language]);
  const settingsPage = tab.startsWith("set-") ? tab.slice(4) as "voice" | "translation" | "pronounce" | "hub" : null;
  /* Opening a page puts away the floating copy of the same thing. */
  const openSettingsPage = (value: string) => {
    setReaderPanel(null); setPronounceOpen(false); setHubOpen(false); setVoicesOpen(false);
    goTab(value);
  };

  const overLimit = content.length > PASTE_LIMIT;
  const atOrigin =
    origin === null ||
    (origin.kind === "book"
      ? tab === "library" && openBook?.id === origin.book.id
      : tab === origin.kind);
  const locale = language === "vi" ? "vi-VN" : "en-US";
  /* "Chương này · còn ~52 phút" (HIG 3.24): the scope the reading stops at,
     in the cost panel's own words, then the forecast - or just the forecast
     when the scope is the whole document. */
  const remainingLabel = (seconds: number) => {
    const parts = remainingParts(seconds);
    const time = text(parts.key, parts.params);
    const reach = readingScope(voiceId, scope);
    const key = scopeKey(reach);
    return key
      ? text("remaining.scoped", { scope: text(key, { count: reach ?? 0 }), time })
      : text("remaining.left", { time });
  };

  // What the screen in front of the person can actually do - the footer
  // carries that and nothing else (HIG §3.5). "reader" is a book open inside
  // the library tab; the library LIST has nothing to start yet.
  const screen = tab === "library" && openBook ? "reader" : tab;
  /* What the text in front of the reader is in: the book's language, or the
     one the estimate found the pasted passage to be in. A captured
     selection has none - it is read the moment it lands. */
  const contentLanguage = screen === "reader"
    ? openBook?.language ?? null
    : screen === "paste" && content.trim()
      ? estimate?.language ?? null
      : null;
  /* The nudge, and never more than a nudge (owner, 15/09): the voice in use
     was not made for the language in front of the reader. */
  const hint = languageHint(
    contentLanguage,
    voices.find((voice) => voice.id === voiceId),
    isLanguage(contentLanguage) ? offeredFor(voices, shortlist, voiceId, contentLanguage) : [],
  );
  const canStart = screen === "reader" || screen === "paste";
  const startDisabled =
    screen === "paste"
      ? !content.trim() || overLimit || !voiceId || exporting
      : !openBook || !voiceId || exporting;
  // Voice and speed also drive the global shortcut, so they belong on the
  // selection screen too - just not on the notes utility.
  const speechSettings = canStart || screen === "external" || screen === "home";
  const selectionTranslation = (screen === "external" && translates(translation.settings, "scan"))
    || (screen === "paste" && pasteTranslated);
  // RE-PLAY-029: the chip reports the source in front of the reader; Home,
  // which reads neither, says whether any source translates.
  const translationOn = screen === "external" ? translates(translation.settings, "scan")
    : screen === "paste" ? pasteTranslated
    : translates(translation.settings, "scan") || pasteTranslated;
  const translationSummary = translationOn ? text("translation.active", { language: translation.settings.target.toUpperCase() }) : text("translation.off");
  const activeSelectionVoice = (origin?.kind === "external" || origin?.kind === "paste" || (origin?.kind === "book" && bookTranslation.current !== null)) && reading !== "idle" ? scanVoice : null;
  const settingsVoiceId = activeSelectionVoice ?? (screen === "external"
    ? selectionVoice(translation.settings, voices, voiceId)
    : screen === "paste" && pasteTranslated ? translationVoice(translation.settings, voices) : voiceId);
  const settingsHint = selectionTranslation || activeSelectionVoice ? null : hint;
  // A shortcut read can fail while any screen is open, and its error lands
  // here: never hide the bar out from under one.
  const showTransport = canStart || screen === "external" || reading !== "idle" || player.error !== null;
  const showFooter = showTransport || exportJob.job.kind !== "idle";

  useEffect(() => {
    const root = shell.current;
    if (!root) return;
    const apply = () => {
      const topHeight = headerBar.current?.offsetHeight ?? 0;
      const bottomHeight = footerBar.current?.offsetHeight ?? 0;
      // …and where the controls themselves stop, in the shell's own
      // coordinates, which is what an absolutely positioned layer uses.
      const box = root.getBoundingClientRect();
      /* Where the CONTROLS stop, measured off the controls themselves.
       *
       * Not the bar's box (24px of frost room past them) and not the row's
       * content box either (a 30px button centred in a 36px row leaves
       * slack). The row's own children hug the buttons, so their edge is the
       * one a person sees and the one a layer should sit 12px from. */
      const edge = (row: HTMLElement | null, side: "top" | "bottom") => {
        // The controls THEMSELVES, however deeply the bar nests them: a
        // wrapper is a couple of pixels taller than what it wraps, and those
        // pixels land in the gap a person is looking at.
        const controls = row
          ? [...row.querySelectorAll("button, select, input, a")]
          : [];
        if (!controls.length) return null;
        const rects = controls.map((control) => control.getBoundingClientRect());
        return side === "top"
          ? Math.max(...rects.map((rect) => rect.bottom))
          : Math.min(...rects.map((rect) => rect.top));
      };
      const top = edge(headerRow.current, "top");
      // Read home has no transport; its own settings bar is the footer the
      // voice and translation panels must clear (owner, 20/10).
      const homeFooter = footerRow.current ? null : root.querySelector<HTMLElement>("[data-shell-footer]");
      const bottom = edge(footerRow.current ?? homeFooter, "bottom");
      const inset = (name: string, value: string) => {
        if (root.style.getPropertyValue(name) !== value) root.style.setProperty(name, value);
      };
      inset("--shell-top-h", `${topHeight}px`);
      inset("--shell-bottom-h", `${bottomHeight}px`);
      inset(
        "--shell-top-inner",
        `${top === null ? headerBar.current?.offsetHeight ?? 0 : Math.round(top - box.top)}px`,
      );
      inset(
        "--shell-bottom-inner",
        `${bottom === null ? footerBar.current?.offsetHeight ?? 0 : Math.round(box.bottom - bottom)}px`,
      );
    };
    apply();
    // Sidebar dragging can deliver several resizes in a frame. Coalesce them;
    // playback position and panel state never recreate this observer.
    let frame = 0;
    const observer = new ResizeObserver(() => {
      if (!frame) frame = requestAnimationFrame(() => { frame = 0; apply(); });
    });
    for (const element of [root, headerBar.current, footerBar.current, headerRow.current, footerRow.current, root.querySelector<HTMLElement>("[data-shell-footer]")]) {
      if (element) observer.observe(element);
    }
    return () => { observer.disconnect(); if (frame) cancelAnimationFrame(frame); };
  }, [gate, language, showFooter, screen, sideOpen, tab]);
  // Navigation changes the popover's context; returning must not revive it.
  useEffect(() => { setReaderPanel(null); }, [screen, openBook?.id]);
  // A preference load/save failure needs a visible retry path.
  useEffect(() => {
    if (translation.error && screen === "external") setReaderPanel("translation");
  }, [translation.error, screen]);

  /* The confirm every Remove goes through (RE-VOICE-020). Built from what is
     in use now, so the sentences name the voices that would go quiet. */
  /* Read at every render, so a reading that starts under the open dialog
     locks Xóa, and the click is refused too should one slip through. */
  const removalLocked = libraryLocked({
    busy: reading !== "idle" || exporting,
    job: models.job,
    removing: models.removing?.id ?? null,
  });
  const removeDialog = removeAsk && models.status ? (
    <VoiceLibraryRemoveDialog
      copy={removeAsk.id === "translator" ? translatorRemoveCopy(models.status) : removeDialogCopy({
        id: removeAsk.id,
        status: models.status,
        voices,
        keysSet,
        usage: {
          selected: voiceId,
          translation: translationInUse(translation.settings, voices),
          favorites,
          books: homeShelf.shelf,
        },
      })}
      opener={removeAsk.opener}
      onCancel={() => setRemoveAsk(null)}
      blocked={removalLocked}
      onConfirm={() => {
        if (removalLocked) return;
        const id = removeAsk.id;
        setRemoveAsk(null);
        // The button that asked goes with what it removed: the focus lands on
        // the section's heading when it is done, not on the page.
        if (id === "translator") {
          void models.removeTranslator().then(() => focusAnchor("translation"));
          return;
        }
        removalPending.current = true;
        void models.removeLibrary(id).then(() => focusAnchor("voice-libraries"));
      }}
    />
  ) : null;

  if (gate === "checking") return null;
  if (gate === "setup") {
    return (
      <>
      <FirstRun
        models={models}
        voices={voices}
        keysSet={keysSet}
        onSaveKey={saveKey}
        reading={false}
        onRemove={askRemove}
        confirming={removeAsk !== null}
        onEnter={() => {
          setGate("ready");
          // Whatever was fetched: the catalogue and the voice in use follow
          // it. A model's voices arrive by event too, but a person who
          // pressed nothing still gets a fresh listing on the way in.
          invoke<Voice[]>("engine_voices")
            .then((list) => {
              setVoices(list);
              if (list.length && !list.some((voice) => voice.id === voiceId)) {
                const first = voiceForTab(null, offeredFor(list, [], "", readingLanguageRef.current)) ?? list[0].id;
                rememberVoice(first);
              }
            })
            .catch(console.error);
          models.refresh();
        }}
      />
      {removeDialog}
      </>
    );
  }

  /* The column's foot: what the app carries everywhere - the hub, the
     appearance, the language (owner, 02/09, moved here 16/09). */
  const themeSwitch = (
    <IconButton
      onClick={toggleTheme}
      aria-label={text(theme === "dark" ? "aria.theme_to_light" : "aria.theme_to_dark")}
      title={text(theme === "dark" ? "aria.theme_to_light" : "aria.theme_to_dark")}
    >
      {theme === "dark" ? <SunIcon /> : <MoonIcon />}
    </IconButton>
  );
  const languageSelect = (
      <Select
        pill
        ghost
        label={text("aria.language")}
        value={language}
        onChange={(event) => applyLanguage(event.target.value as Language)}
      >
        <option value="vi">🇻🇳 VI</option>
        <option value="en">🇬🇧 EN</option>
      </Select>
  );
  const chrome = (
    <>
      {themeSwitch}
      {languageSelect}
    </>
  );

  const updateNotice = (compact = false) => <UpdateNotice phase={updater.phase} onQuit={updater.onQuit} compact={compact} open={updater.open}
    onPress={() => { setReaderPanel(null); setHubOpen(false); setVoicesOpen(false); setPronounceOpen(false); dismissPreview(); updater.show(); }} />;
  const updateAnchor = { left: Math.min((sideOpen ? sideWidth : 80) + LAYER_GAP, Math.max(16, window.innerWidth - 432)), bottom: 16 };

  /** The voice / translation settings, as a popover over the footer or as
   *  a page of its own (owner, 22/10). One element, two places. */
  const settingsPanel = (kind: "voice" | "translation", presentation: "popover" | "page") => (
<SettingsPanel
          presentation={presentation}
          key={`${kind}-${presentation}`}
          panelKind={kind}
          translation={translation}
          onOpenTranslation={() => {
            if (previewing !== null) stopPreview();
            if (presentation === "page") openSettingsPage("set-translation");
            else setReaderPanel("translation");
          }}
          context={screen === "external" ? "external" : screen === "reader" ? "reader" : "paste"}
          /* The whole catalogue and the shortlist: the panel narrows to the
             language's voices itself - the marked ones plus the one in use,
             the same list the mid-reading switcher shows (owner, 03/09: one
             list means one list everywhere; the way to add to it is Quản
             lý giọng). */
          voices={voices}
          shortlist={shortlist}
          favorites={favorites}
          voiceId={voiceId}
          rate={rate}
          rates={RATES}
          reading={reading !== "idle" || exporting}
          shortlisted={shortlist.length}
          voicesError={voicesError}
          readingLanguage={readingLanguage}
          contentLanguage={contentLanguage}
          hint={hint}
          models={models}
          keysSet={keysSet}
          scope={scope}
          budget={budget}
          spent={spent}
          onReadingLanguage={switchReadingLanguage}
          onScope={changeScope}
          onBudget={changeBudget}
          onVoice={switchVoice}
          /* Hear and star from the Voice picker (HIG 3.13): the voice list's
             own handlers, so a star or a sample means the same thing in both. */
          previewing={previewing}
          onPreview={previewVoice}
          onStopPreview={stopPreview}
          onFavorite={(id) => rememberFavorites(toggleShortlist(favorites, id))}
          onRate={rememberRate}
          chime={chime}
          noteReading={noteReading}
          onChime={rememberChime}
          onNoteReading={rememberNoteReading}
          onManageVoices={() => { setReaderPanel(null); setVoicesOpen(true); }}
          pronunciations={pronunciations}
          onPronunciations={() => {
            if (presentation === "page") openSettingsPage("set-pronounce");
            else { setReaderPanel(null); setPronounceOpen(true); }
          }}
          onOpenHub={() => {
            if (presentation === "page") openSettingsPage("set-hub");
            else { setReaderPanel(null); setHubOpen(true); }
          }}
          output={audioOutput}
          onRemove={askRemove}
          confirming={removeAsk !== null}
          /* Just close. This used to re-list the catalogue on the way out,
             in case a key had been added while the panel was open - but
             `saveKey` already re-lists the moment a key is accepted, and
             ElevenLabs' catalogue is a live network call with no cache
             behind it. Now that a click on the book closes this panel, that
             would be a request to their servers every time somebody
             dismissed it. */
          onClose={() => {
            // A sample started from the Voice picker ends with the panel,
            // as one started from the voice list ends with that sheet.
            if (previewing !== null) stopPreview();
            if (presentation !== "page") closeReaderPanel(kind);
          }}
        />
  );

  return (
    <div key={language} className="flex h-screen overflow-hidden">
      {/* Heard, never seen: the one live region for the reading's state
          (HIG 4.2). It lives at the root and never unmounts - a region
          inserted together with its first sentence is not announced, and
          the footer that carries the transport comes and goes with the
          screen. `polite` waits for a gap in what the reader is already
          hearing; a failure gets `role="alert"` on its own notice. */}
      <p className="sr-only" aria-live="polite">{spoken}</p>
      {/* The side column (HIG 3.16): navigation at home, a book's lists
          inside one. A real column - the content beside it is pushed, not
          covered (owner, 16/09). */}
      <SideColumn
        open={sideOpen}
        width={sideWidth}
        onResize={resizeSide}
        onToggle={() => dispatchSide({ type: "toggle" })}
        toggleLabel={text(sideOpen ? "sidebar.close" : "sidebar.open")}
        resizeLabel={text(sideOpen ? "sidebar.resize" : "sidebar.pull")}
        foot={chrome}
        notice={updateNotice()}
        railNotice={updateNotice(true)}
        showLogo={!inBook}
        /* Every screen folds to the same rail. In a book its icons open
           the document's lists through the same state machine. */
        rail={inBook ? (
          <nav aria-label={text("sidebar.lists")} className="flex flex-col items-center gap-1">
            {([
              { tab: "contents", icon: <BookClosedIcon />, label: text("reader.toc_title") },
              { tab: "notes", icon: <NoteIcon />, label: text("notes.count", { count: pageInfo?.annotations ?? 0 }) },
              { tab: "search", icon: <SearchIcon />, label: text("reader.search") },
            ] as const).map((item) => (
              <div
                key={item.tab}
                data-reader-list={item.tab}
                onPointerEnter={(event) => {
                  if (event.pointerType !== "mouse") return;
                  setReaderPanel(null);
                  if (item.tab === "notes") setNotesFocus(null);
                  previewSide(item.tab);
                }}
                onPointerLeave={leavePreview}
              >
                <RailIcon
                  preview
                  expanded={previewTab === item.tab}
                  icon={item.icon}
                  label={item.label}
                  active={previewTab === item.tab || (!previewTab && side.tab === item.tab)}
                  onPress={() => {
                    dismissPreview();
                    if (item.tab === "notes") setNotesFocus(null);
                    dispatchSide({ type: "show", tab: item.tab });
                  }}
                />
              </div>
            ))}
          </nav>
        ) : (
          <>
            <nav aria-label={text("aria.workspace")} className="flex flex-col items-center gap-1">
              {[...tabs, ...tools].map((item) => (
                <RailIcon
                  key={item.value}
                  icon={item.icon}
                  label={item.label}
                  active={tab === item.value}
                  onPress={() => goTab(item.value)}
                />
              ))}
            </nav>
            <div role="group" aria-label={text("nav.settings")} className="mt-6 flex flex-col items-center gap-1">
              {settingsItems.map(item => <RailIcon key={item.value} icon={item.icon} label={item.label} active={tab === item.value} onPress={() => openSettingsPage(item.value)} />)}
            </div>
          </>
        )}
        railFoot={themeSwitch}
      >
        {inBook ? (
          <>
            {/* Compact (owner, 16/09): the list on show carries its name, the
                other two fold to their glyph - the same glyphs their
                toolbar switches wear. */}
            <SegmentedControl
              compact
              material
              className="mx-4 mb-4 shrink-0"
              label={text("sidebar.lists")}
              value={side.tab}
              onChange={(next) => dispatchSide({ type: "show", tab: next })}
              options={[
                {
                  value: "contents" as SidebarTab,
                  icon: <BookClosedIcon />,
                  label: text("reader.toc_title"),
                  ariaLabel: text("reader.toc_title"),
                },
                {
                  value: "notes" as SidebarTab,
                  icon: <NoteIcon />,
                  label: (pageInfo?.annotations ?? 0) > 0
                    ? `${text("sidebar.notes_tab")} · ${pageInfo?.annotations}`
                    : text("sidebar.notes_tab"),
                  ariaLabel: text("notes.count", { count: pageInfo?.annotations ?? 0 }),
                },
                {
                  value: "search" as SidebarTab,
                  icon: <SearchIcon />,
                  label: text("sidebar.search_tab"),
                  ariaLabel: text("reader.search"),
                },
              ]}
            />
            {/* The reader fills this through a portal; the slot is handed
                over as an element so the reader re-renders when it appears. */}
            <div ref={setSideSlot} className="flex min-h-0 flex-1 flex-col" />
          </>
        ) : (
          <div className="min-h-0 flex-1 overflow-y-auto px-4 pb-4">
            <nav aria-label={text("aria.workspace")} className="flex flex-col gap-1">
              {tabs.map((item) => (
                <RailItem
                  key={item.value}
                  icon={item.icon}
                  label={item.label}
                  active={tab === item.value}
                  onPress={() => goTab(item.value)}
                />
              ))}
            </nav>
            {/* Two groups, one look (audit 21/10): the same spacing and header. */}
            <RailGroup title={text("nav.tools")}>
              {tools.map(item => <RailItem key={item.value} icon={item.icon} label={item.label} active={tab === item.value} onPress={() => goTab(item.value)} />)}
            </RailGroup>
            <RailGroup title={text("nav.settings")}>
              {settingsItems.map(item => <RailItem key={item.value} icon={item.icon} label={item.label} active={tab === item.value} onPress={() => openSettingsPage(item.value)} />)}
            </RailGroup>
          </div>
        )}
      </SideColumn>
      {previewTab && (
        <div
          ref={previewRoot}
          data-sidebar-preview={previewTab}
          role="complementary"
          aria-label={text(previewTab === "contents" ? "reader.toc_title" : previewTab === "notes" ? "sidebar.notes_tab" : "reader.search")}
          onPointerEnter={holdPreview}
          onPointerLeave={leavePreview}
          onFocusCapture={holdPreview}
          onBlurCapture={(event) => {
            if (!event.currentTarget.contains(event.relatedTarget)) leavePreview();
          }}
          style={{ left: RAIL_WIDTH + 12, width: Math.max(320, sideWidth), maxWidth: `calc(100vw - ${RAIL_WIDTH + 24}px)` }}
          className="fixed top-3 bottom-3 z-30 before:absolute before:inset-y-0 before:-left-3 before:w-3"
        >
          <Surface edge="strong" material="glass" radius="sheet" className="fade-in flex h-full min-h-0 flex-col overflow-hidden shadow-lifted">
            <div className="flex shrink-0 items-center gap-2 px-6 pt-5 pb-4">
              <h2 className="m-0 min-w-0 flex-1 text-base font-semibold">
                {text(previewTab === "contents" ? "reader.toc_title" : previewTab === "notes" ? "sidebar.notes_tab" : "reader.search")}
              </h2>
              <IconButton
                onClick={() => dispatchSide({ type: "show", tab: previewTab })}
                aria-label={text("sidebar.open")}
                title={text("sidebar.open")}
              ><SidebarIcon /></IconButton>
              <IconButton onClick={dismissPreview} aria-label={text("aria.close")} title={text("aria.close")}><CloseIcon /></IconButton>
            </div>
            <div ref={setPreviewSlot} className="flex min-h-0 flex-1 flex-col px-2" />
          </Surface>
        </div>
      )}
    {/* The DOL premium-blur shell (owner, 02/09): header and footer are
       overlays and the page scrolls UNDER them, which is the only way a
       backdrop blur has anything to blur. Screens learn the bars' heights
       from two named insets and pad themselves - nothing is coupled to a
       padding value written twice. Since 16/09 this is the content column
       beside the side column; the insets are measured inside it. */}
    <div
      ref={shell}
      data-workspace={screen}
      className="relative min-w-0 flex-1 overflow-hidden bg-ground"
      style={{ "--shell-top-h": "72px", "--shell-bottom-h": showFooter ? "72px" : "0px" } as CSSProperties}
    >
      {/* The window's title bar is an overlay, so this strip is what a
          person drags the window by (data-tauri-drag-region: a mousedown
          on the strip itself, never on a control inside it). */}
      <div ref={headerBar} data-tauri-drag-region className="absolute inset-x-0 top-0 z-20">
        <GradientBlur edge="top" />
        <div ref={headerRow} data-tauri-drag-region className="relative z-10 px-6 py-3">
      <Toolbar
        leading={
          <div className="flex min-w-0 items-center gap-1">
          {/* Window buttons stay over the rail on every screen, including
              the reader, so the toolbar needs no folded-state spacer. */}
          {/* A home screen's title, where a book's stands. The mode switch
              before it (16/09) is gone (owner, 22/10: "không còn phù hợp"):
              the side column lists every screen and setting, and folded it
              keeps its own "Show the side column" button (⌥⌘S). Each
              feature brings its own buttons here; a book brings ▤, the
              notes and the search instead. */}
          {!(screen === "reader" && openBook) && (
            <>
              <h2 className="m-0 min-w-0 truncate px-1 text-base font-bold">
                {[...tabs, ...tools, ...settingsItems].find((item) => item.value === tab)?.label}
              </h2>
            </>
          )}
          {/* A book pushes its own chrome into the one row the window has;
             back returns to the shelf. Two stacked rows of chrome above a
             page of text is what this buys back. */}
          {screen === "reader" && openBook && (
            <>
              <IconButton
                onClick={() => { setOpenBook(null); setSegments([]); }}
                aria-label={text("reader.back")}
                title={text("reader.back")}
              >
                <ArrowLeftIcon />
              </IconButton>
              {/* The lists' switches (HIG 3.16): each opens the column on
                  its tab, and pressing the one already showing folds the
                  column - a real switch, decided in sidebarState. */}
              <IconButton
                onClick={(event) => {
                  if (pressedByPointer()) event.currentTarget.blur();
                  dispatchSide({ type: "show", tab: "contents" });
                }}
                aria-label={sideTab === "contents" ? text("reader.toc_hide") : text("reader.toc_show")}
                aria-expanded={sideTab === "contents"}
                title={sideTab === "contents" ? text("reader.toc_hide") : text("reader.toc_show")}
                className={sideTab === "contents" ? "text-ink" : ""}
              >
                <BookClosedIcon />
              </IconButton>
              {/* Only when the book carries something: a button that opens
                  an empty list is a button that lies about the book. */}
              {(pageInfo?.annotations ?? 0) > 0 && (
                <IconButton
                  onClick={(event) => {
                    if (pressedByPointer()) event.currentTarget.blur();
                    setNotesFocus(null);
                    dispatchSide({ type: "show", tab: "notes" });
                  }}
                  aria-label={text("notes.open")}
                  title={text("notes.count", { count: pageInfo?.annotations ?? 0 })}
                  aria-expanded={sideTab === "notes"}
                  className={sideTab === "notes" ? "text-ink" : ""}
                >
                  <NoteIcon />
                </IconButton>
              )}
              <h2 className="m-0 min-w-0 flex-1 truncate px-1 text-base font-bold">
                {openBook.title}
              </h2>
              <Button
                size="sm"
                data-popover-trigger
                aria-haspopup="dialog"
                aria-expanded={bookExportOpen}
                disabled={exporting || reading !== "idle" || updater.phase.kind === "installing" || updater.phase.kind === "installed"}
                onClick={event => {
                  if (pressedByPointer()) event.currentTarget.blur();
                  setReaderPanel(current => current === "export" ? null : "export");
                }}
              >
                {text("audiobook.title")}
              </Button>
              {pageInfo && (
                /* Where you are, on request: the page keeps nothing but the
                   book (owner, 02/09). A hover or a focus shows it.

                   Hung from the ICON, through the same measured-and-clamped
                   tooltip every other icon button gets from controls.tsx. It
                   used to be pinned to the window's left inset instead: the
                   icon drifts with the length of the book's title, and back
                   when the tooltip could only pick a static side, anchoring
                   to it overflowed one edge or the other. Pinning cured the
                   overflow by pointing at nothing - it landed a whole title's
                   width away from the thing under the pointer (owner, 04/09:
                   "bị chệch về bên trái thay vì nằm giữa icon hover").
                   Measuring the button solves what choosing a side could not.

                   Two lines, because the bubble is 16rem and this used to be
                   a window-wide strip: the count and the percentage are short
                   and belong together, a chapter title is a sentence and gets
                   the line under them rather than a truncation. */
                <IconButton
                  aria-label={text("reader.page_info")}
                  /* Mute at rest, like every icon button: faint is the locked
                     shade (owner, 17/09: "mờ quá"). It asked for faint here
                     all along, and only showed mute because an icon button's
                     own colour beat the one it was given (fixed 26/09). */
                  className="shrink-0 hover:text-ink"
                  title={
                    <span className="block">
                      <span className="block">
                        {pageInfo.page !== undefined && pageInfo.pages !== undefined && (
                          <>
                            <span className="font-semibold text-ink">
                              {text("reader.page_of", { page: pageInfo.page, total: pageInfo.pages })}
                            </span>
                            <span className="text-ink-faint"> · </span>
                          </>
                        )}
                        <span className="text-ink-mute">
                          {text("library.progress", { percent: pageInfo.percent })}
                        </span>
                      </span>
                      <span className="mt-0.5 block text-ink">{pageInfo.chapterTitle}</span>
                      {typeof estimate?.remaining_s === "number" && (
                        /* And how long the rest takes to hear, from where a
                           read would pick up, at the current speed - the
                           estimate's forecast (HIG 3.24). */
                        <span className="mt-0.5 block text-ink-mute">
                          {remainingLabel(estimate.remaining_s)}
                        </span>
                      )}
                    </span>
                  }
                >
                  <InfoIcon />
                </IconButton>
              )}
            </>
          )}
          </div>
        }
        trailing={
          <>
            {screen === "reader" && (
              <>
                {/* Books' pair: "AA" for how the page is set, a lens for
                    finding words in it. Size, pages/scroll and the finer
                    choices live behind AA; appearance stays in the column's
                    foot, including its folded rail. */}
                <IconButton
                  data-popover-trigger
                  /* The tooltip follows focus, and a mouse click leaves the
                     button focused - so the tip sat over the panel it had
                     just opened (owner's screenshot, 06/09). Let it go -
                     after the mouse; the keyboard's focus goes into the
                     panel instead (HIG 4.2). */
                  onClick={(event) => {
                    if (pressedByPointer()) event.currentTarget.blur();
                    setReaderPanel(current => current === "reading" ? null : "reading");
                  }}
                  aria-label={text("reader.settings")}
                  title={text("reader.settings")}
                  aria-haspopup="dialog"
                  aria-expanded={readingSettingsOpen}
                  className={readingSettingsOpen ? "text-ink" : ""}
                >
                  <ReadingSettingsIcon />
                </IconButton>
                <IconButton
                  onClick={(event) => {
                    if (pressedByPointer()) event.currentTarget.blur();
                    closeReaderPanel("reading");
                    dispatchSide({ type: "show", tab: "search" });
                  }}
                  aria-label={text("reader.search")}
                  title={text("reader.search")}
                  aria-expanded={sideTab === "search"}
                  className={sideTab === "search" ? "text-ink" : ""}
                >
                  <SearchIcon />
                </IconButton>
              </>
            )}
          {/* A home screen's own actions (the shelf's import and Apple Books
              buttons) land here through a portal, beside the screen's title
              the way a book's actions stand beside its. */}
          {tab === "library" && !openBook && (
            <span ref={setActionsSlot} className="contents" />
          )}
          {/* The rail keeps the hub and appearance on every screen. Only
              the language selector moves to the toolbar while folded. */}
          {!sideOpen && languageSelect}
          </>
        }
      />
        </div>
      </div>

      <main className="absolute inset-0 flex flex-col px-6">
        {tab === "home" ? (
          <Home books={homeShelf.shelf} loading={homeShelf.loading} error={homeShelf.error} importing={homeShelf.importing}
            paste={{ text: content, at: pasteAt }} captures={externalHistory}
            pastes={history.entries.filter(entry => entry.kind === "paste").map(entry => ({ ...entry, text: entry.original ?? entry.text }))} historyKept={history.enabled}
            onOpenPaste={saved => { setContent(saved); setPasteAt(Date.now()); setPasteTranslation(null); setTab("paste"); }}
            active={reading !== "idle" && previewing === null && origin ? {
              title: origin.kind === "book" ? origin.book.title : summarise(current.current?.kind === "text" ? current.current.text : content),
              paused: reading === "paused", onToggle: togglePause,
              onOpen: () => { if (origin.kind === "book") { setOpenBook(origin.book); setTab("library"); } else { setHomeCapture(null); setTab(origin.kind); } },
            } : undefined}
            onImport={homeShelf.openPaths} onPaste={() => setTab("paste")} onScan={() => goTab("external")}
            onOpenBook={book => { setPosition(null); setOpenBook(book); setTab("library"); }}
            onOpenCapture={entry => { setHomeCapture(entry.at); setTab("external"); }}
            onRetry={() => void homeShelf.reload()}
            onSettings={() => { setHubOpen(false); setReaderPanel("voice"); }}
            onTranslation={() => { setHubOpen(false); setReaderPanel("translation"); }}
            voice={`${voiceName(voices.find(voice => voice.id === voiceId)?.label) || text("translation.choose_voice")} · ${rate}×`}
            translation={translationOn ? translation.settings.target.toUpperCase() : text("translation.off")} settingsBlocked={reading !== "idle" || exporting}
          />
        ) : tab === "library" ? (
          openBook ? (
            <Reader
              bookId={openBook.id}
              language={openBook.language}
              /* Only a BOOK position belongs to the book. A plain read
                 reports "part-2", which matches no segment and would blank
                 the highlight the eye is following. */
              currentSegment={position && position.startsWith("part-") ? null : position}
              currentFigure={figureCue}
              reading={reading !== "idle"}
              playback={origin?.kind === "book" && (reading === "reading" || reading === "paused") ? reading : null}
              onTogglePlayback={togglePause}
              mode={readingMode}
              prefs={prefs}
              sidebarTab={sideOpen ? side.tab : previewTab}
              sidebarSlot={sideOpen ? sideSlot : previewSlot}
              sidebarPreview={previewTab !== null}
              reveal={reveal}
              notesFocus={notesFocus}
              onShowNotes={(focus) => {
                setNotesFocus(focus);
                dispatchSide({ type: "show", tab: "notes" });
              }}
              size={readingSize}
              onSegments={setSegments}
              onReadFrom={(segmentId) => { void readBookFrom(segmentId); }}
              onPageInfo={setPageInfo}
              readingActionSlot={readingActionSlot}
              onSelection={setSelection}
              translations={bookTranslations?.bookId === openBook.id && libraryTranslated ? bookTranslations.items : undefined}
              translationLanguage={bookTranslations?.target}
            />
          ) : (
            <Library
              onOpen={(book) => { setPosition(null); setOpenBook(book); }}
              onPaste={() => setTab("paste")}
              actionsSlot={actionsSlot}
              request={shelfRequest}
              onRequestDone={() => setShelfRequest(null)}
            />
          )
        ) : tab === "external" ? (
          <External
            focusAt={homeCapture}
            readingActionSlot={readingActionSlot}
            translating={translating}
            history={externalHistory}
            playback={origin?.kind === "external" && (reading === "reading" || reading === "paused") ? reading : null}
            onTogglePlayback={togglePause}
            onClearHistory={() => {
              setExternalHistory([]);
              void clearHistory("scan").then(() => setHistory(state => ({ ...state, entries: state.entries.filter(entry => entry.kind !== "scan") })));
            }}
            onHistory={() => setHistoryPanel(open => (open === "scan" ? null : "scan"))}
            /* "reading" is a fact of the playback state - the voice IS
               reading a scanned passage, however it was started - not the
               host's capture event, which says a capture started and never
               says it ended: left to it, the screen kept announcing a
               reading long after the voice fell silent (owner, 19/09). The
               other statuses are the host's failures and stay until the
               next capture. */
            status={
              reading !== "idle" && origin?.kind === "external"
                ? "reading"
                : externalStatus === "reading" ? null : externalStatus
            }
            shortcut={accelerator}
            onChangeShortcut={changeShortcut}
            /* `position` is app-wide; it only names a part of a SCANNED
               passage while a scan is what is playing. */
            readingAt={origin?.kind === "external" ? readingAt : null}
            position={position}
            onReplay={(entry) => {
              translationPending.current = null; translationWorking.current = false;
              setTranslating(false);
              setScanVoice(entry.voiceId ?? null);
              onPlayer({ type: "start" });
              setOrigin({ kind: "external" });
              setReadingAt(entry.at);
              current.current = { kind: "text", text: entry.text };
              setPosition(null);
              void invoke("read_selection_text", {
                text: entry.text,
                selectionKey: entry.original ?? entry.text,
                segmentId: null,
                voiceId: entry.voiceId ?? voiceId,
                rate,
              }).catch((error) => onPlayer({ type: "failed", error: String(error) }));
            }}
            /* The reader's own way in: the same "read from here" a book's
               paragraph offers, on a passage that was never a book. */
            onReadPart={(entry, segmentId) => {
              if (exportBusy.current) return;
              translationPending.current = null; translationWorking.current = false;
              setTranslating(false);
              setScanVoice(entry.voiceId ?? null);
              onPlayer({ type: "start" });
              setOrigin({ kind: "external" });
              setReadingAt(entry.at);
              current.current = { kind: "text", text: entry.text };
              setPosition(segmentId);
              void invoke("read_selection_text", {
                text: entry.text,
                selectionKey: entry.original ?? entry.text,
                segmentId,
                voiceId: entry.voiceId ?? voiceId,
                rate,
              }).catch((error) => onPlayer({ type: "failed", error: String(error) }));
            }}
          />
        ) : tab === "transfer" ? (
          <Transfer />
        ) : tab === "paste" ? (
          <Paste
            content={content}
            onChange={(value) => { setContent(value); setPasteAt(Date.now()); setPasteTranslation(null); }}
            onClear={() => { setContent(""); setPasteAt(Date.now()); setPasteTranslation(null); }}
            count={text("paste.count", { count: content.length.toLocaleString(locale), limit: PASTE_LIMIT.toLocaleString(locale) })}
            overLimit={overLimit}
            translation={pasteTranslation}
            recents={history.entries.filter(entry => entry.kind === "paste").map(entry => ({ at: entry.at, text: entry.original ?? entry.text }))}
            onOpenRecent={(saved) => { setContent(saved); setPasteAt(Date.now()); setPasteTranslation(null); }}
            onHistory={() => setHistoryPanel(open => (open === "paste" ? null : "paste"))}
          />
        ) : settingsPage === "voice" ? (
          settingsPanel("voice", "page")
        ) : settingsPage === "translation" ? (
          settingsPanel("translation", "page")
        ) : settingsPage === "pronounce" ? (
          <PronunciationsPanel
            presentation="page"
            onChanged={() => setPronounceVersion((version) => version + 1)}
            onClose={() => {}}
          />
        ) : settingsPage === "hub" ? (
          <SourcesHub
            page
            translationSummary={translationSummary}
            translationSettings={translation.settings}
            onOpenTranslation={() => {
              if (previewing !== null) stopPreview();
              openSettingsPage("set-translation");
            }}
            models={models}
            voices={voices}
            keysSet={keysSet}
            onSaveKey={saveKey}
            reading={reading !== "idle" || exporting}
            onRemove={askRemove}
            confirming={removeAsk !== null}
            onClose={() => {}}
          />
        ) : (
          <section className="flex flex-1 items-center justify-center text-sm text-ink-mute">
            {text("milestone.later")}
          </section>
        )}
      </main>

      {showFooter && (
      <footer ref={footerBar} className="absolute inset-x-0 bottom-0 z-20">
        <GradientBlur edge="bottom" />
        <div className="relative z-10">
          <ExportStatus job={exportJob.job} onCancel={exportJob.cancel} onDismiss={exportJob.dismiss}
            onReview={exportJob.review ? () => setReviewOpen(true) : null} />
        </div>
        {/* What the voice is doing floats just above the transport (owner,
            06/10), centred, like Books' and Music's now-playing capsule: it
            adds nothing to the bar's measured height, so the panels and the
            page inset stay where they are, and it steps aside while a panel
            hangs over the bar. */}
        {reading !== "idle" && !(readingSettingsOpen || costOpen || settingsOpen || translationOpen || voicesOpen || voiceMenuOpen) && (
          <div className="pointer-events-none absolute inset-x-0 bottom-[calc(100%-12px)] z-10 flex justify-center px-6">
            <Surface
              material="glass"
              edge="strong"
              className="pointer-events-auto flex min-w-0 max-w-full items-center p-1 shadow-raised"
            >
              <div data-reading-status className="flex min-w-0 items-center gap-2">
                <p className="m-0 min-w-0 truncate whitespace-nowrap px-3 py-1.5 text-xs text-ink-mute">
                  {reading === "paused"
                    ? text("player.paused_state")
                    : player.warming
                      ? (bookTranslating ? text("translation.book_translating", { done: bookTranslating.done, total: bookTranslating.total })
                        : text(translating ? "translation.translating" : warmingKey(voiceId)))
                      : origin?.kind === "book"
                        ? text("player.reading_book", { title: origin.book.title })
                        : origin?.kind === "external"
                          ? text("player.reading_external")
                          : text("player.reading_paste")}
                </p>
                {origin && !atOrigin && (
                  <Button variant="ghost" size="sm" onClick={() => {
                    if (origin.kind === "book") {
                      setTab("library");
                      setOpenBook(origin.book);
                    } else setTab(origin.kind);
                  }}>
                    <ArrowLeftIcon />{text("player.return")}
                  </Button>
                )}
                <span ref={setReadingActionSlot} className="flex shrink-0 items-center empty:hidden" />
              </div>
            </Surface>
          </div>
        )}

        {/* A reading that stopped says WHY, in a whole sentence, across the
            whole bar. It used to be a chip in the right-hand column under
            `truncate`: the engine names its failures precisely and eight
            sentences were written for those names, and what reached the
            reader was `voice_failed: quota: You exceeded...` with the end cut
            off. A failure that has just cost somebody money is the one thing
            that has earned the room (owner's "đừng hiện quá nhiều thông tin"
            is about what is FINE, not about what went wrong).

            Outside `footerRow` on purpose: the panels hang off the measured
            inset of the CONTROLS, so a wrapped error line must not push them
            up. The bar's own height is observed, so it grows to fit. */}
        {player.error && (() => {
          const fault = readingFault(player.error);
          const key = faultKey(fault);
          return (
            <div className="relative z-10 px-6 pt-3">
              <Notice tone="error">{key ? text(key) : engineMessage(fault.raw)}</Notice>
            </div>
          );
        })()}
        {/* Same height as the header (72px: 12 outer, 36 row, 24 frost):
            the frost's room sits on the inner edge of each bar - the
            header's bottom, the footer's top (owner, 02/09: "tương đồng với
            header"). */}
        {showTransport && (
        <div ref={footerRow} className="@container relative z-10 grid min-h-[72px] grid-cols-[1fr_auto_1fr] items-center gap-2 px-6 pb-3 pt-6">
          {/* Left: the other way in. Middle: what a click does. Right: what
              the voice is up to. A grid keeps the middle in the middle
              whatever the sides say - and gives the bar its height (an
              absolute group gave it none: 40px, owner 02/09). */}
          {/* The side columns STRETCH to their track (no `justify-self-*`): a
              grid item aligned to an edge takes its content's width and, when
              the track is narrower, spills across the neighbouring column -
              which is how the voice chip slid under the transport at the
              narrowest window (owner, 06/09). Stretched, the column is exactly
              the track, and what is inside shrinks and truncates. */}
          <div className="flex min-w-0 items-center gap-2">
            {reading === "idle" && screen === "reader" && (
              <span className="text-xs text-ink-mute">{text("player.hint_click")}</span>
            )}
            {reading !== "idle" && origin?.kind === "book" && atOrigin && remaining !== null && (
              /* How long until this reading stops (HIG 3.24), in the corner
                 that stands empty while the voice is where the eye is. A
                 forecast from the engine's own count of what is left to
                 say, at the pace this very reading has been heard at. */
              <span className="min-w-0 truncate whitespace-nowrap text-xs text-ink-mute">
                {remainingLabel(remaining)}
              </span>
            )}
          </div>
          {/* The transport keeps an open panel open (owner, 10/09): these
              buttons act ON the reading the panel is about, so treating a
              pause as "the reader went back to the book" was wrong. A named
              group, so VoiceOver says what the buttons are for before it
              reads them one by one (HIG 4.2, point 1). */}
          <div
            data-keeps-popover
            role="group"
            aria-label={text("player.transport")}
            className="flex items-center gap-2 justify-self-center"
          >
            {reading === "idle" ? (
              /* Idle: what a click would do and where it would start, and
                 the voice it would use, side by side - one kind of thing,
                 one place (owner, 02/09: "cùng loại thì đi chung"). */
              <>
                {selection && (
                  <Button variant="primary" onClick={readSelection}>
                    {text("reader.selection")}
                  </Button>
                )}
                {canStart && (
                  /* The button says only what it DOES; what it would read is
                     shown on hover instead of crammed into the label, where a
                     chapter title was truncated to nothing useful anyway
                     (owner, 04/09).

                     Open state, not `group-hover`: this tooltip is REACHABLE
                     - its text is a link to the place - so it has to survive
                     the pointer travelling into it, and it has to be
                     verifiable. The `pb-2` on its wrapper is the bridge that
                     keeps the subtree contiguous, so `onMouseLeave` on the
                     group does not fire on the way up. */
                  <span
                    className="relative inline-flex"
                    onMouseEnter={(event) => setResumeTip(anchor(event.currentTarget))}
                    onMouseLeave={() => setResumeTip(null)}
                    onFocusCapture={(event) => setResumeTip(anchor(event.currentTarget))}
                    onBlurCapture={() => setResumeTip(null)}
                  >
                    <Button
                      size="lg"
                      variant={selection ? "secondary" : "primary"}
                      /* A paid voice cannot be started until its price is
                         known: the owner's rule (04/09) is that the figure
                         lives IN this button, so pressing it before the
                         figure arrives would be spending money the button
                         had not yet quoted. */
                      disabled={startDisabled || (pricing && estimate === null)}
                      onClick={() => {
                        if (screen === "reader") void readBookFrom(null);
                        else void startReading();
                      }}
                    >
                      {/* The speaker with a sparkle - the owner's own
                          "ai-speaker" glyph (14/09) - on the button that
                          STARTS a reading: a voice about to speak, which is
                          what this button does. The transport keeps the
                          plain play for resuming. */}
                      <AiSpeakerIcon />
                      {/* The words travel together, inset 4px from the icon
                          and from the edge. A `span` rather than the `div`
                          asked for: a button may only contain phrasing
                          content, and as a flex item the two lay out the
                          same. It keeps the button's own `gap-1.5` inside
                          itself, or grouping would close the space between
                          the label and the figure. */}
                      <span className="inline-flex items-center gap-1.5 px-1">
                        {screen !== "reader"
                          ? text("paste.read")
                          : pageInfo?.resumeChapterTitle
                            ? text("player.play_resume")
                            : pageInfo
                              ? text("player.play_start")
                              : text("player.play")}
                        {pricing && (
                          <span className="font-normal">
                            {estimateFailed
                              ? `· ${text("cost.unavailable")}`
                              : estimate === null
                                ? `· ${text("cost.measuring")}`
                                : buttonCost(estimate) &&
                                /* Which promise the figure can carry lives in
                                   `costPhrase`: a ceiling over a scope, an
                                   approximation where the provider bills
                                   something the text cannot be counted into,
                                   or the bare number for pasted text. */
                                (costPhrase(estimate) === "at_most"
                                  ? `· ${text("cost.at_most", { usd: buttonCost(estimate) })}`
                                  : costPhrase(estimate) === "about"
                                    ? `· ${text("cost.about", { usd: buttonCost(estimate) })}`
                                    : `· ${buttonCost(estimate)}`)}
                          </span>
                        )}
                      </span>
                    </Button>
                    {resumeTip && screen === "reader" && pageInfo?.resumeExcerpt && pageInfo.resumeSegmentId && createPortal(
                      /* Drawn on the BODY, hung from the button's measured
                         top edge. Kept inside the footer it could never win:
                         the cost and settings panels are siblings of
                         `<footer>` at the same z and render after it, so 21px
                         of this panel's head sat under an open one whatever
                         z-index it was given - a child cannot outrank its own
                         stacking context (owner, 04/09: "cho hover của button
                         đọc đè lên trên cùng chứ đừng đổi popover"). The
                         panels are left exactly as they are.

                         Still a React child of the hovering span, so the
                         pointer moving into it does not read as leaving the
                         group; and `pb-2` still rides inside this element, so
                         the 8px it has to cross on the way up belongs to the
                         panel rather than to whatever is behind it. */
                      <span
                        className="fixed z-50 block -translate-x-1/2 -translate-y-full pb-2"
                        style={{ left: resumeTip.centre, top: resumeTip.top }}
                      >
                        <Surface
                          edge="strong"
                          material="glass"
                          className="peek-in w-[24rem] max-w-[calc(100vw-3rem)] p-3 shadow-lifted"
                        >
                          <span className="block text-xs text-ink-mute">
                            {pageInfo.resumeChapterTitle}
                          </span>
                          <button
                            type="button"
                            onClick={() => {
                              setResumeTip(null);
                              setReveal({
                                segmentId: pageInfo.resumeSegmentId!,
                                at: Date.now(),
                              });
                            }}
                            className="-mx-1 mt-1 block w-full rounded-lg px-1 py-1 text-left text-sm leading-relaxed hover-wash"
                          >
                            <span className="line-clamp-3">{pageInfo.resumeExcerpt}</span>
                            <span className="mt-1 block text-xs text-ink-mute">
                              {text("player.resume_goto")}
                            </span>
                          </button>
                        </Surface>
                      </span>,
                      document.body,
                    )}
                  </span>
                )}
                {/* Everything else about the money is one press away, not on
                    the outside of the app (owner, 04/09: "đừng hiện quá
                    nhiều thông tin ra ngoài, nếu cần thì ẩn chúng đi"). */}
                {pricing && (
                  <IconButton
                    onClick={(event) => {
                      // An opener lets go of the focus after a mouse press
                      // (HIG 4.2), like the others (27/09).
                      if (pressedByPointer()) event.currentTarget.blur();
                      // One floating layer at a time. The settings panel and
                      // this one both stand over the book in the same place,
                      // so opening this on top of that put a panel where the
                      // one underneath could not be read or reached - and
                      // even the tooltip landed across it (owner, 04/09).
                      setVoicesOpen(false);
                      setReaderPanel(current => current === "cost" ? null : "cost");
                    }}
                    aria-label={text("cost.open")}
                    title={text("cost.open")}
                    aria-haspopup="dialog"
                    aria-expanded={costOpen}
                    data-popover-trigger
                    className={costOpen ? "text-ink" : ""}
                  >
                    <CoinIcon />
                  </IconButton>
                )}
                {/* Pasted text's second action, beside the first (owner,
                    21/10: "tối ưu các action phụ như export audio vào chung
                    một nơi với bottom actions"): what to do with the words
                    sits in one bar, the sheet above only holds them. */}
                {screen === "paste" && (
                <ExportAudio
                  job={exportJob.job}
                  disabled={exporting || updater.phase.kind === "installing" || updater.phase.kind === "installed" || !content.trim() || overLimit || !voiceId || reading !== "idle" || (pricing && (estimate === null || estimateFailed))}
                  /* The read button's own words for a price it could not
                     fetch: a disabled export with no reason was a dead end. */
                  cost={pricing && estimateFailed
                    ? text("cost.unavailable")
                    : pricing && estimate !== null ? buttonCost(estimate) || null : null}
                  onReview={exportJob.review ? () => setReviewOpen(true) : null}
                  onStart={() => {
                    // RE-PLAY-033: what was heard is what is saved - the
                    // translation shown under the box, in its voice, when
                    // there is one; the pasted text otherwise.
                    const { text: words, voiceId: speaker } = pasteExport(
                      content, voiceId, pasteTranslation,
                      pasteTranslation ? translationVoice(translation.settings, voices) : null,
                    );
                    // The export belongs to the pasted text, translated or not:
                    // editing the box is what ends its review.
                    exportedText.current = content;
                    void exportJob.start({
                      content: words,
                      voiceId: speaker,
                      voiceLabel: voiceName(voices.find((voice) => voice.id === speaker)?.label ?? "") || speaker,
                      rate,
                    });
                  }}
                  onCancel={exportJob.cancel}
                />
                )}
              </>
            ) : (
              /* Playing: the bar is a TRANSPORT, in the middle the way every
                 player puts it - plus the one setting that now means something
                 mid-reading. The voice can be changed and the reading carries
                 on (owner, 03/09); speed still cannot, so it stays out of
                 reach rather than pretending. The menu offers the shortlist,
                 not all twenty - the shortlist is defined as exactly this: the
                 voices worth reaching for while listening. */
              <>
                {selection && (
                  <Button variant="primary" size="sm" onClick={readSelection}>
                    {text("reader.selection")}
                  </Button>
                )}
                {speechSettings && previewing === null && !translating && !selectionTranslation && !((origin?.kind === "external" || origin?.kind === "paste" || (origin?.kind === "book" && bookTranslation.current !== null)) && scanVoice) && (
                  <MenuButton
                    icon={<VoiceSwitchIcon />}
                    label={text("voices.switch")}
                    onOpenChange={setVoiceMenuOpen}
                    align="left"
                    side="above"
                    items={[
                      ...favoritesFirst(offeredVoices(voices, shortlist, voiceId), favorites).map((voice) => ({
                        label: voiceName(voice.label) || voice.id,
                        // Starred voices come first; the star says why (HIG 3.13).
                        mark: favorites.includes(voice.id) ? (
                          <>
                            <StarIcon className="text-favorite" />
                            <span className="sr-only">{text("voices.group_favorites")}</span>
                          </>
                        ) : undefined,
                        hint: voice.id === voiceId ? text("voices.in_use") : undefined,
                        onSelect: () => switchVoice(voice.id),
                      })),
                      { label: text("voices.manage"), onSelect: () => { setReaderPanel(null); setVoicesOpen(true); } },
                    ]}
                  />
                )}
                {screen === "reader" && (
                  <IconButton
                    onClick={() => { void readNeighbour(-1); }}
                    aria-label={text("player.previous")}
                    title={text("player.previous")}
                  >
                    <PreviousIcon />
                  </IconButton>
                )}
                <IconButton
                  onClick={togglePause}
                  disabled={translating}
                  aria-label={reading === "paused" ? text("player.resume") : text("player.pause")}
                  title={reading === "paused" ? text("player.resume") : text("player.pause")}
                  className="text-ink"
                >
                  {reading === "paused" ? <PlayIcon /> : <PauseIcon />}
                </IconButton>
                {/* Stop is the one transport action that ENDS the reading, so
                    it is the one that gets a name and the danger tone. */}
                <Button variant="danger" size="sm" onClick={stopReading}>
                  <StopIcon />
                  {text("player.stop")}
                </Button>
                {screen === "reader" && (
                  <IconButton
                    onClick={() => { void readNeighbour(1); }}
                    aria-label={text("player.next")}
                    title={text("player.next")}
                  >
                    <NextIcon />
                  </IconButton>
                )}
              </>
            )}
          </div>
          {/* Right: which voice is in use. The
              settings chip moved out of the middle group (owner, 03/09): the
              middle is what a CLICK DOES, and the chip is a standing fact
              about the reading with a way in - it belongs beside transport,
              not inside the actions. Its panel stays centred over the bar. */}
          <div className="flex min-w-0 items-center justify-end gap-2">
            {(screen === "external" || screen === "paste") && (
              <Button
                variant="ghost"
                aria-label={`${text("translation.open_settings")}: ${translationSummary}`}
                aria-haspopup="dialog"
                aria-expanded={translationOpen}
                data-popover-trigger
                className="shrink-0"
                onClick={(event) => {
                  if (pressedByPointer()) event.currentTarget.blur();
                  if (previewing !== null) stopPreview();
                  setVoicesOpen(false);
                  setReaderPanel(current => current === "translation" ? null : "translation");
                }}
              >
                <span>{text("translation.short")} · {translationOn ? translation.settings.target.toUpperCase() : text("translation.off")}</span>
                <ChevronDownIcon />
              </Button>
            )}
            {speechSettings && (
              <Button
                variant="ghost"
                onClick={(event) => {
                  // An opener lets go of the focus after a mouse press (HIG
                  // 4.2): kept, the next Space pressed this chip again instead
                  // of pausing the reading (27/09).
                  if (pressedByPointer()) event.currentTarget.blur();
                  // One floating layer at a time: the voices sheet sits above
                  // this panel, so opening settings under it would put a
                  // panel where nobody can reach it.
                  if (previewing !== null) stopPreview();
                  setVoicesOpen(false);
                  setReaderPanel(current => current === "voice" ? null : "voice");
                }}
                aria-label={text("player.settings_open")}
                title={
                  settingsHint
                    ? text(settingsHint.kind === "switch" ? "hint.mismatch" : "hint.no_voice", { language: languageName(settingsHint.content) })
                    : text("player.settings_open")
                }
                aria-haspopup="dialog"
                aria-expanded={settingsOpen}
                /* It toggles, so the outside-click that closes the panel has
                   to leave this button alone - see `useDismiss`. */
                data-popover-trigger
                /* `min-w-0` + `truncate`, never `shrink-0`: at the narrowest
                   window this is the one thing in the footer allowed to give
                   way, so it shortens to "Phạm T…" and finally to its icon
                   instead of sliding under the transport (owner, 06/09). */
                className={`min-w-0 ${settingsOpen ? "text-ink" : ""}`}
              >
                <VoiceIcon />
                {/* The nudge, at chip size: the text in front of the reader
                    is in a language this voice was not made for. The words
                    are in the title above and in the panel it opens. */}
                {settingsHint && (
                  <SuggestionDot />
                )}
                {/* A reminder, not a description: the name that tells this
                    voice apart from the others on offer, and the speed only
                    when it is not the plain 1×. Without a voice the old chip
                    read " · 1.25×", a separator with nothing on its left; a
                    paid voice's id is `openai:gpt-4o-mini-tts:alloy`, an address, so
                    the chip shows what the catalogue calls it. */}
                <span className="min-w-0 truncate font-normal">
                  {settingsVoiceId
                    ? chipName(
                        voices.find((voice) => voice.id === settingsVoiceId) ?? { id: settingsVoiceId, label: settingsVoiceId },
                        offeredVoices(voices, shortlist, settingsVoiceId),
                      )
                    : text("translation.choose_voice")}
                  {rate !== 1 ? ` · ${rate}×` : ""}
                </span>
              </Button>
            )}
          </div>
        </div>
        )}
      </footer>
      )}
      <Presence open={readingSettingsOpen && screen === "reader" && openBook !== null}>
        {openBook && <ReadingSettingsPanel
          size={readingSize}
          sizes={READING_SIZES}
          onSize={changeReadingSize}
          mode={readingMode}
          onMode={chooseReadingMode}
          appearance={appearance}
          onAppearance={chooseAppearance}
          prefs={prefs}
          onPrefs={choosePrefs}
          onClose={() => closeReaderPanel("reading")}
        />}
      </Presence>
      <Presence open={costOpen && pricing}>
        {pricing && <CostPanel
          estimate={estimate}
          failed={estimateFailed}
          /* Pasted text has no chapters, so there is no scope to choose -
             the whole of what was pasted is what gets read. Hiding the row
             beats offering a choice that does nothing. */
          scoped={openBook !== null}
          scope={scope}
          budget={budget}
          spent={spent}
          onScope={changeScope}
          onBudget={changeBudget}
          onClose={() => closeReaderPanel("cost")}
        />}
      </Presence>
      <Presence open={(settingsOpen && speechSettings) || translationOpen}>
        {(speechSettings || translationOpen) && settingsPanel(translationOpen ? "translation" : "voice", "popover")}
      </Presence>
      <Presence open={hubOpen}>
        <SourcesHub
          translationSummary={translationSummary}
          translationSettings={translation.settings}
          onOpenTranslation={() => {
            if (previewing !== null) stopPreview();
            setHubOpen(false);
            setReaderPanel("translation");
          }}
          models={models}
          voices={voices}
          keysSet={keysSet}
          onSaveKey={saveKey}
          reading={reading !== "idle" || exporting}
          onRemove={askRemove}
          confirming={removeAsk !== null}
          onClose={() => setHubOpen(false)}
        />
      </Presence>
      {/* RE-UPDATE-001: one non-modal detail view shared by menu and sidebar. */}
      <Presence open={updater.open}>
        <UpdatePanel
          phase={updater.phase}
          exportBlocked={exporting}
          auto={updater.auto}
          onQuit={updater.onQuit}
          onInstallNow={() => { if (!exportBusy.current) void updater.installNow(); }}
          onInstallOnQuit={() => { void updater.installOnQuit(); updater.dismiss(); }}
          onAuto={updater.setAuto}
          onRestart={() => { if (!exportBusy.current) void updater.restart(); }}
          onDownload={() => { void updater.download(); updater.dismiss(); }}
          onRetry={() => void updater.retry()}
          anchor={updateAnchor}
          readingActive={reading !== "idle" || externalHistory.length > 0 || content.trim().length > 0}
          onClose={updater.dismiss}
        />
      </Presence>
      <Presence open={bookExportOpen && openBook !== null}>
        {openBook && <BookExportPanel key={openBook.id} title={openBook.title} chapters={openBook.chapters}
          voice={voices.find(v => v.id === voiceId)?.label ?? voiceId} rate={rate}
          available={Boolean(voiceId) && !isPaidVoice(voiceId)} busy={exporting || reading !== "idle" || updater.phase.kind === "installing" || updater.phase.kind === "installed"}
          onClose={() => closeReaderPanel("export")} onStart={range => {
            closeReaderPanel("export");
            void exportJob.startBook({ bookId: openBook.id, title: openBook.title, ...range, voiceId,
              voiceLabel: voices.find(v => v.id === voiceId)?.label ?? voiceId, rate });
          }} />}
      </Presence>
      {removeDialog}
      <Presence open={quitExportOpen}>
        <ExportQuitPanel onKeep={() => setQuitExportOpen(false)} onQuit={() => {
          setQuitExportOpen(false);
          quitAfterExport.current = true;
          if (exporting) exportJob.cancel(); else void invoke("exit_now");
        }} />
      </Presence>
      <Presence open={reviewOpen && exportJob.review !== null}>
        {exportJob.review && (
          <ExportReviewPanel
            review={exportJob.review}
            playing={previewing?.startsWith("take:") ? Number(previewing.slice(5)) : null}
            busy={reading !== "idle"}
            saving={exportJob.job.kind === "running"}
            onPlay={playTake}
            onStop={stopPreview}
            onRetake={(index) => void exportJob.retake(index)}
            onSave={() => void exportJob.save()}
            onDone={() => { setReviewOpen(false); exportJob.close(); }}
            onClose={() => setReviewOpen(false)}
          />
        )}
      </Presence>
      <Presence open={historyPanel !== null && (tab === "paste" || tab === "external")}>
        {historyPanel && (
          <HistoryPanel
            kind={historyPanel}
            entries={history.entries}
            enabled={history.enabled}
            days={history.days}
            onOpen={entry => {
              setHistoryPanel(null);
              if (entry.kind === "paste") { setContent(entry.original ?? entry.text); setPasteAt(Date.now()); setPasteTranslation(entry.original && entry.target ? { text: entry.text, target: entry.target } : null); }
              else { setExternalHistory(session => mergeCaptures(session, [entry])); setHomeCapture(entry.at); }
            }}
            onDelete={entry => void deleteHistory(entry.id).then(() => {
              setHistory(state => ({ ...state, entries: state.entries.filter(other => other.id !== entry.id) }));
              if (entry.kind === "scan") setExternalHistory(session => session.filter(item => !(item.text === entry.text && (item.original ?? null) === entry.original)));
            }).catch(console.error)}
            onClearAll={() => void clearHistory().then(() => {
              setHistory(state => ({ ...state, entries: [] }));
              setExternalHistory([]);
            }).catch(console.error)}
            onEnabled={enabled => {
              setHistory(state => ({ ...state, enabled }));
              void setHistorySetting("history_enabled", enabled).catch(console.error);
            }}
            onDays={days => {
              setHistory(state => ({ ...state, days }));
              void setHistorySetting("history_days", days).then(loadHistory).then(state => {
                setHistory(state);
                // What the new retention removed from the file leaves the screen too.
                const cutoff = state.days ? Date.now() - state.days * 86_400_000 : -Infinity;
                setExternalHistory(session => mergeCaptures(session.filter(item => item.at >= cutoff), state.entries));
              }).catch(console.error);
            }}
            onClose={() => setHistoryPanel(null)}
          />
        )}
      </Presence>
      <Presence open={pronounceOpen}>
        <PronunciationsPanel
          onChanged={() => setPronounceVersion((version) => version + 1)}
          onClose={() => setPronounceOpen(false)}
        />
      </Presence>
      <Presence open={voicesOpen}>
        <VoicesPanel
          error={voicesError}
          voices={voices}
          shortlist={shortlist}
          favorites={favorites}
          voiceId={voiceId}
          reading={reading !== "idle" && previewing === null}
          previewing={previewing}
          bookLanguage={openBook?.language ?? null}
          detectedLanguage={openBook?.language_detected ?? null}
          onSetLanguage={setBookLanguage}
          onToggle={(id) => rememberShortlist(toggleShortlist(shortlist, id))}
          onFavorite={(id) => rememberFavorites(toggleShortlist(favorites, id))}
          onPreview={previewVoice}
          onStopPreview={stopPreview}
          onClose={() => {
            if (previewing !== null) stopPreview();
            setVoicesOpen(false);
          }}
        />
      </Presence>
    </div>
    </div>
  );
}
