/** The Apple Books shelf, brought over on request - a secondary tool.
 *
 * One way only: ReadEase reads Apple's library and highlight databases and
 * never writes to them. The sheet has the macOS shape: a short header, the
 * list grouped by what can happen to each book, and the one primary action
 * at the bottom next to what it will do. "Đồng bộ N cuốn" walks the shelf one
 * book at a time (each import is its own request, so the sheet can say where
 * it is and the engine stays free between books).
 */
import { useCallback, useEffect, useRef, useState } from "react";
import { invoke } from "@tauri-apps/api/core";
import { relaunch } from "@tauri-apps/plugin-process";
import { requestFullDiskAccessPermission } from "tauri-plugin-macos-permissions-api";
import { engineMessage, text } from "../i18n";
import { Button, IconButton, Input, Notice, Surface } from "../ui/controls";
import { BookTile, EmptyState, MenuButton, MiniCover, Scrim, useLayerFocus } from "../ui/patterns";
import { BookClosedIcon, BookIcon, ChevronDownIcon, CloseIcon, HighlightIcon, HighlightNoteIcon, ImportIcon, LockIcon, NoteIcon, SyncIcon } from "../ui/icons";
import { appleErrorKey, refusalToken } from "../ui/engineRefusal";
import {
  START, accessView, armReopen, backInApp, canRelaunch, clearReopen, keepReopen, leftApp, openedSettings,
  relaunchStep, shouldPoll, step,
} from "../ui/appleBooksAccess";
import { useCover } from "../ui/useCover";
import { SEARCH_ABOVE, matchesQuery, orderShelfItems } from "../ui/shelfFilter";

/** What comes over with a book: nothing, the highlighted passages, only
 * the passages that carry a note, or everything (owner, 02/09: an import
 * brings nothing by default). */
export type SyncMode = "none" | "highlights" | "notes" | "both";

export type ShelfBook = {
  asset_id: string;
  title: string;
  status: "linked" | "importable" | "encrypted" | "too_large" | "missing";
  book_id: string | null;
  paired_title: string | null;
  highlights: number;
};

function request<T>(method: string, params: object): Promise<T> {
  return invoke<{ result: T }>("engine_request", { method, params }).then((reply) => reply.result);
}

const isRefusal = (raw: unknown): boolean => refusalToken(raw) === "not_permitted";

function errorText(raw: unknown): string {
  const key = appleErrorKey(raw);
  return key !== null ? text(key) : engineMessage(raw);
}

/** One book as a tile (owner, 02/09: two to a row, short, no colour). The
 * real cover once the book is here, a quiet panel with a glyph when it is
 * not; blocked books stand back and carry no action. */
function ShelfTile({ book, busy, onRun }: { book: ShelfBook; busy: boolean; onRun: (mode: SyncMode) => void }) {
  const cover = useCover(book.status === "linked" ? book.book_id : null);
  const blocked = book.status !== "importable" && book.status !== "linked";
  const status =
    book.status === "linked"
      ? (book.paired_title && book.paired_title !== book.title
          ? text("apple.paired", { title: book.paired_title })
          : text("apple.status_linked"))
      : book.status === "encrypted"
        ? text("apple.status_encrypted")
        : book.status === "too_large"
          ? text("apple.status_too_large")
          : book.status === "missing"
            ? text("apple.status_missing")
            : null;
  const highlights = book.highlights ? text("apple.highlights", { count: book.highlights }) : null;
  // A blocked book's reason comes first: the line is one line, and what
  // gets cut should be the count, not why it cannot come in (27/09 - "Quá
  // lớn (trên 200 M…" lost its limit to the ellipsis).
  const facts = (blocked ? [status, highlights] : [highlights, status]).filter(Boolean).join(" · ");
  const action =
    book.status === "importable"
      ? (
        <MenuButton
          icon={<ImportIcon />}
          label={text("apple.import_options")}
          disabled={busy}
          items={[
            { icon: <BookIcon />, label: text("apple.import_only"), hint: text("apple.default"), onSelect: () => onRun("none") },
            ...(book.highlights > 0 ? [
              { icon: <HighlightIcon />, label: text("apple.import_highlights"), onSelect: () => onRun("highlights") },
              { icon: <NoteIcon />, label: text("apple.import_notes"), onSelect: () => onRun("notes") },
              { icon: <HighlightNoteIcon />, label: text("apple.import_both"), onSelect: () => onRun("both") },
            ] : []),
          ]}
        />
      )
      : book.status === "linked" && book.highlights > 0
        ? (
          <MenuButton
            icon={<SyncIcon />}
            label={text("apple.sync_options")}
            disabled={busy}
            items={[
              { label: text("apple.sync_both"), hint: text("apple.default"), onSelect: () => onRun("both") },
              { label: text("apple.sync_highlights"), onSelect: () => onRun("highlights") },
              { label: text("apple.sync_notes_only"), onSelect: () => onRun("notes") },
            ]}
          />
        )
        : undefined;
  return (
    <BookTile
      cover={<MiniCover size="md" source={cover} muted={blocked} fallback={blocked ? <LockIcon /> : <BookIcon />} />}
      title={book.title}
      meta={facts || undefined}
      action={action}
      muted={blocked}
    />
  );
}

export function AppleBooksPanel({
  onClose,
  onLibraryChanged,
}: {
  onClose: () => void;
  onLibraryChanged: () => void;
}) {
  const [shelf, setShelf] = useState<ShelfBook[] | null>(null);
  const [working, setWorking] = useState<{ done: number; total: number; title: string } | null>(null);
  const [notice, setNotice] = useState<{ tone: "ok" | "error"; message: string } | null>(null);
  const [query, setQuery] = useState("");
  /* macOS refuses the Books folder until Full Disk Access is granted: the
     one error the person fixes in System Settings. While refused the sheet
     hides Sync and shows one row that opens the pane; a read that works
     brings the normal sheet back. Some Macs apply the grant only after a
     restart, so once the person has been to Settings and come back still
     refused, the row also offers a relaunch. */
  const [access, setAccess] = useState(START);
  const view = accessView(access);
  const relaunchable = canRelaunch(access);
  /* A reading is playing and the person has been told a relaunch stops it. */
  const [asked, setAsked] = useState(false);
  const [waiting, setWaiting] = useState(false);
  const latest = useRef(access);
  latest.current = access;
  const reading = useRef(false);
  /* The field typed into stays put (27/09). The sheet is centred and sizes
     itself to its tiles, so a query that dropped tiles pulled the search box
     140px down under the typing. From the first letter until the box is
     emptied, the sheet keeps the height it had when the typing began. */
  const [held, setHeld] = useState<number | null>(null);

  const refresh = useCallback(() => {
    if (reading.current) return;
    reading.current = true;
    request<{ books: ShelfBook[] }>("applebooks.shelf", {})
      .then((reply) => {
        setShelf(reply.books);
        setAccess((state) => step(state, "ok"));
      })
      .catch((error) => {
        setShelf([]);
        if (isRefusal(error)) setAccess((state) => step(state, "refused"));
        else {
          setAccess((state) => step(state, "other"));
          setNotice({ tone: "error", message: errorText(error) });
        }
      })
      .finally(() => { reading.current = false; });
  }, []);
  useEffect(refresh, [refresh]);

  /* Asked again while refused: the switch is flipped in System Settings and
     the person comes back expecting the sheet to notice (the same way the
     Accessibility card does - on focus, and every 1.5 s). Only while refused;
     one read at a time. */
  const polling = shouldPoll(access);
  useEffect(() => {
    if (!polling) return;
    const back = () => { setAccess(backInApp); refresh(); };
    const away = () => setAccess(leftApp);
    window.addEventListener("focus", back);
    window.addEventListener("blur", away);
    const timer = window.setInterval(refresh, 1500);
    return () => {
      window.removeEventListener("focus", back);
      window.removeEventListener("blur", away);
      window.clearInterval(timer);
    };
  }, [polling, refresh]);

  /* A read that works after a refusal: say so once, and the reopen note has
     done its job. */
  useEffect(() => {
    if (!access.granted) return;
    clearReopen(localStorage);
    void invoke("hide_access_helper").catch(() => undefined);
    setNotice({ tone: "ok", message: text("apple.access_ok") });
  }, [access.granted]);
  /* Closed while still refused keeps the note, so macOS's own Quit & Reopen
     brings the sheet back; any other close drops it. */
  useEffect(() => () => {
    if (!keepReopen(latest.current)) clearReopen(localStorage);
    void invoke("hide_access_helper").catch(() => undefined);
  }, []);
  useEffect(() => { if (!relaunchable) setAsked(false); }, [relaunchable]);

  const openAccess = () => {
    setAccess(openedSettings);
    armReopen(localStorage);
    void requestFullDiskAccessPermission().catch(() => undefined);
    // So the app can be dragged into the list that pane shows: a small helper
    // beside Settings, else (a dev build) the app shown in Finder.
    invoke<boolean>("show_access_helper", { label: text("apple.drag_hint"), closeLabel: text("aria.close") })
      .catch(() => false)
      .then((shown) => { if (!shown) void invoke("reveal_app_in_finder").catch(() => undefined); });
  };
  const restart = async () => {
    const playing = await invoke<boolean>("reading_busy").catch(() => false);
    const exporting = await invoke<boolean>("export_busy").catch(() => false);
    const next = relaunchStep(playing, asked, exporting);
    setWaiting(next === "wait");
    if (next === "wait") return;
    if (next === "ask") { setAsked(true); return; }
    armReopen(localStorage);
    relaunch().catch(() => clearReopen(localStorage));
  };

  // A sheet like the others (HIG 4.2): opened from the keyboard it holds
  // the focus, and Escape hands it back to the button that opened it.
  const sheet = useRef<HTMLDivElement>(null);
  const giveBack = useLayerFocus(sheet);
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape" && !working) { onClose(); giveBack(); }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose, working, giveBack]);

  /** Import (if needed) then bring over what `mode` asks for. */
  const run = useCallback(async (books: ShelfBook[], mode: SyncMode) => {
    let imported = 0, matched = 0, unmatched = 0;
    const errors: string[] = [];
    let touched = false;
    let refused = false;
    for (const [index, book] of books.entries()) {
      setWorking({ done: index + 1, total: books.length, title: book.title });
      try {
        if (book.status === "importable") {
          const result = await request<{ was_existing: boolean }>("applebooks.import", { asset_id: book.asset_id });
          if (!result.was_existing) imported += 1;
          touched = true;
        }
        if (mode !== "none" && book.highlights > 0 && (book.status === "importable" || book.status === "linked")) {
          const result = await request<{ matched: number; unmatched: number }>("applebooks.sync_notes", { asset_id: book.asset_id, mode });
          matched += result.matched;
          unmatched += result.unmatched;
        }
      } catch (error) {
        if (isRefusal(error)) refused = true;
        errors.push(`${book.title}: ${errorText(error)}`);
      }
    }
    setWorking(null);
    if (refused) setAccess((state) => step(state, "refused"));
    setNotice(errors.length
      ? { tone: "error", message: errors.join(" · ") }
      : { tone: "ok", message: text("apple.summary", { imported, matched, unmatched }) });
    refresh();
    if (touched) onLibraryChanged();
  }, [refresh, onLibraryChanged]);

  const books = shelf ?? [];
  const importable = books.filter((book) => book.status === "importable");
  const linked = books.filter((book) => book.status === "linked");
  const blocked = books.filter((book) => !["importable", "linked"].includes(book.status));
  const actionable = [...importable, ...linked.filter((book) => book.highlights > 0)];
  // One list, most useful first; a search box only once the shelf is long
  // enough to need one (owner, 02/09: "tối giản", "filter thông minh").
  const ordered = orderShelfItems(books).filter((book) => matchesQuery(book, query));
  const searchable = books.length > SEARCH_ABOVE;

  return (
    <>
      <Scrim />
      <Surface
        ref={sheet}
        style={held === null ? undefined : { minHeight: held }}
        dialog={text("apple.title")}
        modal
        edge="strong"
        radius="sheet"
        layer="sheet"
        className="fixed left-1/2 top-1/2 z-30 flex max-h-[84%] w-[38rem] -translate-x-1/2 -translate-y-1/2 flex-col shadow-lifted"
      >
        <div className="flex items-start gap-3 px-6 pb-4 pt-5">
          <div className="min-w-0 flex-1">
            <h2 className="m-0 text-base font-bold">{text("apple.title")}</h2>
            <p className="m-0 mt-1 text-xs text-ink-mute">{text("apple.one_way")}</p>
          </div>
          <IconButton onClick={onClose} disabled={!!working} aria-label={text("aria.close")} title={text("aria.close")}>
            <CloseIcon />
          </IconButton>
        </div>

        {searchable && (
          <div className="px-6 pb-3">
            <Input
              type="search"
              value={query}
              placeholder={text("apple.search")}
              onChange={(event) => {
                const next = event.target.value;
                if (!next) setHeld(null);
                else if (!query) setHeld(sheet.current?.offsetHeight ?? null);
                setQuery(next);
              }}
              className="w-full"
            />
          </div>
        )}

        <div className="min-h-0 flex-1 overflow-y-auto px-6 pb-4">
          {shelf !== null && books.length === 0 && !notice && view === "open" && (
            <EmptyState
              icon={<BookClosedIcon className="h-8 w-8" />}
              note={text("apple.empty")}
            />
          )}
          {books.length > 0 && ordered.length === 0 && (
            <p className="m-0 text-sm text-ink-mute">{text("apple.no_match")}</p>
          )}
          {ordered.length > 0 && (
            <div className="grid grid-cols-2 gap-3">
              {ordered.map((book) => (
                <ShelfTile key={book.asset_id} book={book} busy={!!working} onRun={(mode) => void run([book], mode)} />
              ))}
            </div>
          )}
        </div>

        {/* The one primary action, at the bottom beside what it will do - the
            macOS sheet shape; a summary or the progress takes the same spot. */}
        <div className="flex items-center gap-4 border-t border-edge px-6 py-4">
          {view !== "open" ? (
            <>
              <LockIcon className="h-5 w-5 shrink-0 text-ink-mute" />
              <Notice className="min-w-0 flex-1">
                <span title={text("apple.error.not_permitted")}>
                  {text(waiting ? "apple.relaunch_export" : asked ? "apple.relaunch_reading" : "apple.access_line")}
                </span>
              </Notice>
              {relaunchable && (
                <Button onClick={() => void restart()}>{text("update.relaunch")}</Button>
              )}
              <Button variant="primary" onClick={openAccess}>{text("apple.open_access")}</Button>
            </>
          ) : (
            <>
              <div className="min-w-0 flex-1">
                {working ? (
                  <Notice className="truncate">{text("apple.working", working)}</Notice>
                ) : notice ? (
                  /* What an action came to is read whole: on one line it lost its
                     tail at the window's floor ("0 not fou…", 27/09). Two lines
                     hold a summary; a longer list of failures keeps its words on
                     hover, as every clipped line does. */
                  <Notice tone={notice.tone} className="line-clamp-2">
                    <span title={notice.message}>{notice.message}</span>
                  </Notice>
                ) : shelf ? (
                  <Notice className="truncate">
                    {actionable.length
                      ? text("apple.ready_summary", { importable: importable.length, linked: linked.length, blocked: blocked.length })
                      : text("apple.nothing_to_do")}
                  </Notice>
                ) : null}
              </div>
              <span className="flex items-center gap-1">
                <Button
                  variant="primary"
                  disabled={!!working || actionable.length === 0}
                  onClick={() => void run(actionable, "none")}
                >
                  {actionable.length ? text("apple.sync_count", { count: actionable.length }) : text("apple.sync_all")}
                </Button>
                <MenuButton
                  icon={<ChevronDownIcon />}
                  label={text("apple.import_options")}
                  disabled={!!working || actionable.length === 0}
                  items={[
                    { icon: <BookIcon />, label: text("apple.import_only"), hint: text("apple.default"), onSelect: () => void run(actionable, "none") },
                    { icon: <HighlightIcon />, label: text("apple.import_highlights"), onSelect: () => void run(actionable, "highlights") },
                    { icon: <NoteIcon />, label: text("apple.import_notes"), onSelect: () => void run(actionable, "notes") },
                    { icon: <HighlightNoteIcon />, label: text("apple.import_both"), onSelect: () => void run(actionable, "both") },
                  ]}
                />
              </span>
            </>
          )}
        </div>
      </Surface>
    </>
  );
}
