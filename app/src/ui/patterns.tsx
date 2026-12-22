/** The pattern layer - the HIG-shaped answer to "which element, arranged how".
 *
 * controls.tsx is the muscle (one button, one select); this file is the
 * skeleton: named screen patterns with their structure and rhythm decided
 * once. Building a screen means picking a pattern and pouring content in.
 * The written half lives in docs/readease-hig.md.
 */
import { useCallback, useEffect, useId, useRef, useState, type CSSProperties, type PointerEvent as ReactPointerEvent, type ReactNode, type RefObject } from "react";
import { hoverText } from "./format";
import { text } from "../i18n";
import { IconButton, ProgressBar, Surface } from "./controls";
import { BookClosedIcon, ChevronDownIcon, ChevronLeftIcon, ChevronRightIcon, SidebarIcon } from "./icons";
import { WINDOW_BUTTONS_IN_PAGE } from "./host";
import { dragTarget } from "./sidebarState";
import readeaseMark from "../assets/readease-mark.png";
import { Presence } from "./motion";
import { createPortal } from "react-dom";
import { useAnchoredLayer } from "./useAnchoredLayer";

/** A row of controls that must share one corner.
 *
 * DS radius guideline §3.1: the eye reads a row of controls as ONE unit, so
 * every member takes the cluster's radius tier - not the tier its own height
 * would suggest. This component is where that tier is set; controls read it
 * from `--ctl-radius` and never carry a radius class of their own.
 *
 * `control` is the app's default 12px. `pill` is the navigation shape (tabs,
 * language) . `sharp` exists for a future toolbar that wants tighter corners.
 */
const CLUSTER_RADIUS = {
  control: "0.75rem",
  pill: "9999px",
  sharp: "0.5rem",
} as const;

export function Cluster({
  radius = "control",
  className = "",
  role,
  label,
  children,
}: {
  radius?: keyof typeof CLUSTER_RADIUS;
  className?: string;
  /** `group` when the cluster is a set of controls over one dimension. */
  role?: string;
  /** The set's name. Carries the naming when the visible label is dropped -
   * a row of filter chips reads "Tất cả" with nothing to say all of WHAT. */
  label?: string;
  children: ReactNode;
}) {
  return (
    <div
      role={role}
      aria-label={label}
      className={`flex items-center gap-2 ${className}`}
      style={{ "--ctl-radius": CLUSTER_RADIUS[radius] } as CSSProperties}
    >
      {children}
    </div>
  );
}

/** The window's top row, Mac-rhythm: navigation leads, actions trail,
 * one fixed-height line so nothing wobbles between screens.
 *
 * Since the title bar became an overlay (16/09) this row is also what a
 * person drags the window by: Tauri starts a drag on a mousedown whose
 * TARGET carries `data-tauri-drag-region`, so the row and its empty middle
 * both carry it - a control inside stays a control. */
export function Toolbar({
  leading,
  trailing,
}: {
  leading: ReactNode;
  trailing?: ReactNode;
}) {
  return (
    <header data-tauri-drag-region className="flex h-9 items-center gap-3">
      {leading}
      <div data-tauri-drag-region className="h-full flex-1" />
      {trailing && <Cluster radius="pill">{trailing}</Cluster>}
    </header>
  );
}

/** One row of a list: leading glyph, a two-line body, trailing accessory.
 * The whole row is one hover surface; the accessory sits INSIDE it. */
export function ListRow({
  leading,
  title,
  subtitle,
  trailing,
  onPress,
  rowRef,
  active = false,
  dense = false,
  inset = 0,
  current = false,
  name,
}: {
  leading?: ReactNode;
  title: ReactNode;
  subtitle?: ReactNode;
  trailing?: ReactNode;
  onPress?: () => void;
  /** A handle on the row itself, for a list that has to bring one of its rows
   * into view. */
  rowRef?: RefObject<HTMLDivElement | null>;
  /** "You are here" - painted in `tint`, the column's alpha of the reading
   * line's `band` (HIG 3.16): the same rung of the ladder, on a material
   * that an opaque band would hide. */
  active?: boolean;
  /** Navigation lists (a book's contents) trade padding for how many rows
   * fit on screen; content lists keep the roomier default. */
  dense?: boolean;
  /** Pixels the row's content steps in - a level of a tree. Inside the
   * button, so the row's wash still runs the full width (HIG 3.25). */
  inset?: number;
  /** "You are here" for a screen reader: the row of the place being read
   * (`aria-current="location"`), not merely a chosen one. */
  current?: boolean;
  /** The row's name when its visible words do not read aloud as one - a
   * number in a gutter beside a title runs together ("3.1BA…"). */
  name?: string;
}) {
  const shape = dense
    // 8 px above and below, not 6: a chapter title on two lines needs the
    // air, and a one-line row is 36 - the column's control height (owner,
    // 18/09; HIG 3.16).
    ? "rounded-[var(--ctl-radius)] px-2.5 py-2"
    : "rounded-2xl px-3 py-2";
  return (
    <div
      ref={rowRef}
      className={`group flex items-center ${
        dense ? "rounded-[var(--ctl-radius)]" : "rounded-2xl pr-1.5"
      } transition-colors ${active ? "bg-tint" : "hover:bg-wash"}`}
    >
      <button
        onClick={onPress}
        aria-current={current ? "location" : undefined}
        aria-label={name}
        className={`flex min-w-0 flex-1 items-center gap-3 text-left ${shape}`}
        style={inset ? { paddingInlineStart: `calc(${inset}px + ${dense ? "0.625rem" : "0.75rem"})` } : undefined}
      >
        {leading && <span className="shrink-0 text-ink-mute">{leading}</span>}
        <span className="min-w-0 flex-1">
          <span className="flex items-baseline gap-2 min-w-0">{title}</span>
          {subtitle && (
            <span className="mt-0.5 block truncate text-xs text-ink-mute">
              {subtitle}
            </span>
          )}
        </span>
      </button>
      {trailing}
    </div>
  );
}

/** A list: an optional header label, then rows told apart by a dot rule.
 *
 * It used to be the macOS inset shape - rows on a grey card with hairlines
 * between them. On a white sheet that reads as a box inside a box, which the
 * DS forbids outright ("card treatment max depth = 1"), and the grey fought
 * every panel it sat in. Now the rows sit on the paper they are already on,
 * separated by the DS dot divider and their own breathing room, and the rows
 * carry no side padding of their own - the panel around them already sets
 * the margin (owner, 03/09, asked for this list everywhere it appears). */
export function GroupedSection({
  title,
  children,
  className = "",
  roomy = false,
  heading = "label",
  anchor,
}: {
  title?: ReactNode;
  children: ReactNode;
  className?: string;
  /** A sheet that lists things to act on breathes more than a settings
   * group (owner, 02/09): wider header gap, the rows opt in themselves. */
  roomy?: boolean;
  /** What the title IS. A `label` names a kind of thing ("Giọng") and is
   * set in small caps; a `name` is content - a chapter's title over its
   * notes - and is written as its author wrote it, wrapping if it must.
   * Caps hold for a few words and not for a Vietnamese chapter title
   * (owner, 17/09: "Uppercase không đẹp"). */
  heading?: "label" | "name";
  /** A name for the heading as a place focus can return to (`focusAnchor`),
   * for a button that goes away with what it did. */
  anchor?: string;
}) {
  return (
    /* A TITLED section starts a new subject, so it opens a wider gap above
       itself than the rows inside it ever have between them - 24px above the
       heading against 6px below it, which is what binds the heading to the
       rows it names rather than to the group before it (owner, 04/09:
       "phân cấp bằng spacing rõ hơn"). The margin lives here so six call
       sites cannot each pick their own. */
    <section className={`${title ? "mt-6" : ""} ${className}`}>
      {title && (
        <h3 data-anchor={anchor} tabIndex={anchor ? -1 : undefined} className={`m-0 font-semibold text-ink-mute ${
          heading === "name" ? "text-[13px] leading-snug" : "text-xs uppercase tracking-wide"
        } ${roomy ? "mb-2.5" : "mb-1.5"}`}>
          {title}
        </h3>
      )}
      <div className="dot-divided flex flex-col">{children}</div>
    </section>
  );
}

/** Puts the focus on a section's heading when nothing holds it. After a
 * removal the button that was pressed is gone and the focus would fall to the
 * page; the heading is the place that stays. Does nothing when the person has
 * already moved the focus, or the heading is not on screen. */
export function focusAnchor(anchor: string): void {
  const active = document.activeElement;
  if (active && active !== document.body && active.isConnected) return;
  const heading = [...document.querySelectorAll<HTMLElement>(`[data-anchor="${anchor}"]`)]
    .find((node) => node.getClientRects().length > 0);
  heading?.focus({ preventScroll: true });
}

/** One row inside a GroupedSection: label/description left, control right. */
export function GroupedRow({
  title,
  subtitle,
  trailing,
  roomy = false,
}: {
  title: ReactNode;
  subtitle?: ReactNode;
  /** The control at the row's end. As a function it is handed the id of the
   * row's title, so a control with no words of its own - a select - takes
   * the title as its name (`<Select labelledBy={id}>`, HIG 4.2): the title
   * standing beside it names nothing for VoiceOver on its own. */
  trailing?: ReactNode | ((titleId: string) => ReactNode);
  /** Taller row, wider gaps - for a list of items with actions on them. */
  roomy?: boolean;
}) {
  const titleId = useId();
  return (
    <div className={`flex items-center ${roomy ? "gap-4 py-4" : "gap-3 py-3.5"}`}>
      <div className="min-w-0 flex-1">
        <div id={titleId} className="text-sm font-medium">{title}</div>
        {subtitle && <div className={`text-xs text-ink-mute ${roomy ? "mt-1" : ""}`}>{subtitle}</div>}
      </div>
      {trailing && (
        <div className={`flex shrink-0 items-center ${roomy ? "gap-3" : "gap-2"}`}>
          {typeof trailing === "function" ? trailing(titleId) : trailing}
        </div>
      )}
    </div>
  );
}

/** Nothing here yet: the way in stands where the content will be, and the
 * constraint sits under the choice it constrains. */
export function EmptyState({
  icon,
  actions,
  note,
}: {
  /** Drawn above, faint and large. For a list whose way in is elsewhere
   * (a keyboard shortcut, a book you have not opened yet) there is no button
   * to offer, and one grey sentence alone in a corner reads as a bug rather
   * than as an empty shelf (owner, 09/09). */
  icon?: ReactNode;
  actions?: ReactNode;
  note?: ReactNode;
}) {
  return (
    <div className="flex h-full flex-1 flex-col items-center justify-center gap-3">
      {icon && <span className="text-ink-faint">{icon}</span>}
      {actions && <div className="flex gap-2">{actions}</div>}
      {note && (
        <p className="m-0 max-w-[42ch] text-center text-sm text-ink-mute">{note}</p>
      )}
    </div>
  );
}

/** The whole window as a target while something is dragged over it.
 *
 * Over everything and under the pointer's notice - `pointer-events-none`,
 * because the drop is the window's to receive (the webview hands it over as
 * paths) and this layer only says what will happen. It appears on drag-enter
 * and goes on leave or drop; a drop target that is always on screen would
 * be a second empty state under every shelf. */
export function DropZone({
  icon,
  headline,
  detail,
  tone = "ok",
}: {
  icon: ReactNode;
  headline: ReactNode;
  detail?: ReactNode;
  /** `error`: nothing in hand can be dropped here. The frame, the icon and
   * the headline go to the danger colour, so the refusal is seen before it
   * is read - the words alone looked like an invitation (owner, 14/09). */
  tone?: "ok" | "error";
}) {
  const refusing = tone === "error";
  return (
    <div className="pointer-events-none fixed inset-0 z-50 bg-paper/80 p-6" role={refusing ? "alert" : "status"}>
      {/* The same dimming either way - the shelf steps back the same amount -
          and the red rides on top of it, inside the frame, so the two states
          differ in colour and in nothing else. */}
      <div
        className={`flex h-full flex-col items-center justify-center rounded-3xl border-2 border-dashed ${
          refusing ? "border-danger bg-danger-wash" : "border-edge-strong"
        }`}
      >
        {/* The words on their own sheet: the shelf shows through the wash,
            and a headline laid straight over a cover was read against
            whatever picture happened to be under it (measured 14/09). */}
        <div
          className={`flex max-w-[28rem] flex-col items-center gap-3 rounded-3xl border bg-paper px-8 py-6 text-center shadow-lifted ${
            refusing ? "border-danger-edge" : "border-edge-field"
          }`}
        >
          <span className={refusing ? "text-danger" : "text-ink-mute"}>{icon}</span>
          <p
            className={`m-0 text-lg font-semibold ${refusing ? "text-danger" : "text-ink"}`}
            style={{ textWrap: "balance" }}
          >
            {headline}
          </p>
          {detail && <p className="m-0 text-sm text-ink-mute">{detail}</p>}
        </div>
      </div>
    </div>
  );
}

/** A book's cover, the object a shelf is made of.
 *
 * Printed proportions (2:3) and a small corner, because a cover is a
 * photograph of a thing, not a control. Hover deepens the shadow and nothing
 * else - the owner cut the 2px lift (02/09): a shelf should not fidget.
 * `source` undefined = still loading,
 * null = the book has none: then the title stands in on a panel, the way
 * Apple Books and Kindle draw a placeholder - readable, never a broken icon.
 */
export function BookCover({
  source,
  title,
}: {
  source: string | null | undefined;
  title: string;
}) {
  return (
    <div className="aspect-[2/3] w-full overflow-hidden rounded-lg bg-panel shadow-raised transition-shadow group-hover:shadow-lifted">
      {source ? (
        <img src={source} alt="" className="h-full w-full object-cover" draggable={false} />
      ) : source === null ? (
        <div className="flex h-full">
          <div className="w-1.5 shrink-0 bg-band" />
          <div className="line-clamp-5 p-3 text-xs font-semibold leading-snug text-ink-mute">
            {title}
          </div>
        </div>
      ) : null}
    </div>
  );
}

/** One book on the shelf: cover, then title and one line of fact.
 *
 * The whole cover is the way in (one button, labelled by the title); the
 * accessory floats on the cover's corner and shows on hover, exactly the
 * ListRow contract moved onto a card. A book in progress carries a thin
 * brand bar under its cover - where the voice got to, at a glance, the
 * signal Kindle and Apple Books both put there. `caption` replaces the
 * text block for an inline confirmation.
 */
export function BookCard({
  cover,
  title,
  meta,
  progress = null,
  onOpen,
  openLabel,
  accessory,
  tag,
  caption,
}: {
  cover: ReactNode;
  title: ReactNode;
  meta?: ReactNode;
  /** 0..1 while a book is being read; null when it has not been started. */
  progress?: number | null;
  onOpen: () => void;
  openLabel: string;
  accessory?: ReactNode;
  /** Where the book came from, if that is worth saying - a small mark on the
   * cover's corner. Unlike `accessory` it is not an action and does not wait
   * for a hover: it is a fact about the book, and a fact that only appears
   * under the cursor is a fact nobody finds. */
  tag?: ReactNode;
  caption?: ReactNode;
}) {
  return (
    <div className="group relative flex min-w-0 flex-col gap-3">
      {/* Both corner marks hang off the COVER, not off the card. The card is
          cover plus title plus bar, so a card-relative `bottom` lands the tag
          next to the progress bar instead of on the picture - measured, not
          guessed (03/09). The accessory was card-relative too and only looked
          right because the cover happens to be at the top. */}
      <div className="relative">
        <button
          type="button"
          onClick={onOpen}
          aria-label={openLabel}
          className="block w-full rounded-lg text-left"
        >
          {cover}
        </button>
        {accessory && (
          <div className="absolute right-1.5 top-1.5 opacity-0 transition-opacity group-hover:opacity-100 focus-within:opacity-100">
            {accessory}
          </div>
        )}
        {/* Bottom-left, because top-right is where the remove button appears
            on hover and a fact must not sit where an action is about to. */}
        {tag && <div className="pointer-events-none absolute bottom-1.5 left-1.5">{tag}</div>}
      </div>
      {caption ?? (
        <div className="min-w-0">
          {/* Clamped to two lines, so a long title loses its end. Measured
              09/09 at the app's narrowest window: 96px of title shown in
              39px, with nothing to recover it - a reader could not read the
              name of their own book. The tooltip says the TEXT, which is
              what was taken away; it is not an action. */}
          <div className="line-clamp-2 text-sm font-semibold leading-snug" title={hoverText(title)}>
            {title}
          </div>
          {meta && <div className="mt-1.5 truncate text-xs text-ink-mute">{meta}</div>}
        </div>
      )}
      {/* Last, not under the cover: the bar is the card's footing, so a row
          of shelves shows one straight line of progress across it instead of
          a stripe interrupting each cover from its own title (owner,
          03/09). `mt-auto` pins it to the bottom when a neighbouring card is
          taller, which happens as soon as one title wraps to two lines. */}
      {progress !== null && (
        <div className="mt-auto">
          <ProgressBar value={progress} />
        </div>
      )}
    </div>
  );
}

/** The shelf itself: as many covers per row as the width allows, one column
 * width for all so the row reads as a row. Air between books is generous on
 * purpose - covers are dense objects and read better apart (owner asked for
 * more room between books and between title, fact line and bar, 02/09). */
export function BookGrid({ children }: { children: ReactNode }) {
  return (
    <div className="grid grid-cols-[repeat(auto-fill,minmax(8.5rem,1fr))] gap-x-8 gap-y-10">
      {children}
    </div>
  );
}

/** The frosted ramp under a chrome bar - the DOL premium-blur engine.
 *
 * Eight real layers, because CSS stops at two pseudo-elements and eight
 * doubling radii need eight nodes (workspace recipe, verbatim). `edge` says
 * which way the ramp fades: a header fades downward into the page, a footer
 * upward. Never takes the pointer; the bar's own content sits above it.
 */
export function GradientBlur({ edge }: { edge: "top" | "bottom" }) {
  return (
    <div className={`gradient-blur ${edge === "top" ? "to-bottom" : "to-top"}`} aria-hidden="true">
      <div /><div /><div /><div /><div /><div /><div /><div />
    </div>
  );
}

/** The margin beside a page, made a control: the whole strip turns the page.
 *
 * Its width is the empty margin between the page box and the text - never
 * more (owner, 02/09: "cẩn thận quá lố width", a zone over the text would
 * steal clicks and drags from reading and selecting). The chevron is the
 * only mark; it fades when there is nowhere to go.
 */
export function EdgeZone({
  side,
  width,
  disabled = false,
  label,
  onPress,
}: {
  side: "left" | "right";
  width: number;
  disabled?: boolean;
  label: string;
  onPress: () => void;
}) {
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      disabled={disabled}
      onClick={onPress}
      style={{ width }}
      className={`absolute inset-y-0 flex items-center text-ink-faint transition-colors hover:text-ink disabled:cursor-default disabled:opacity-0 ${
        side === "left" ? "left-0 justify-start pl-2" : "right-0 justify-end pr-2"
      }`}
    >
      {side === "left" ? <ChevronLeftIcon /> : <ChevronRightIcon />}
    </button>
  );
}

/** A cover at list size (32×48): the real picture when the book is here,
 * a quiet panel with a glyph when it is not - so "already in the library"
 * and "not yet" read at a glance without a label. */
export function MiniCover({
  source,
  fallback,
  muted = false,
  size = "sm",
}: {
  source: string | null | undefined;
  fallback: ReactNode;
  muted?: boolean;
  /** `sm` 32×48 for a list row, `md` 44×66 for a tile. */
  size?: "sm" | "md";
}) {
  return (
    <span className={`flex shrink-0 items-center justify-center overflow-hidden rounded bg-band text-ink-faint ${size === "md" ? "h-[66px] w-11" : "h-12 w-8"} ${muted ? "opacity-60" : ""}`}>
      {source ? <img src={source} alt="" className="h-full w-full object-cover" draggable={false} /> : fallback}
    </span>
  );
}

/** Choosing ONE book, drawn as the book rather than as a row in a menu.
 *
 * A `<select>` collapses a book to a line of text and throws away the fact
 * that decides the choice: which copy you have actually been reading. Three
 * entries with the same title are indistinguishable in a
 * menu and obvious as cards, once each carries how far it got.
 *
 * The picker itself is still a native `<select>`, laid transparent over the
 * card: clicking anywhere opens the system menu, Tab reaches it, a screen
 * reader reads it, and the card draws the focus ring through `focus-within`.
 * A hand-built listbox would have been a second implementation of all four.
 */
export function BookChoice({
  label,
  value,
  placeholder,
  books,
  onChange,
}: {
  label: string;
  value: string;
  placeholder: string;
  books: readonly { id: string; title: string; note?: string | null }[];
  onChange: (id: string) => void;
}) {
  const chosen = books.find((book) => book.id === value) ?? null;
  return (
    <label className="flex min-w-0 flex-col gap-1.5">
      <span className="text-xs font-semibold uppercase tracking-wide text-ink-mute">
        {label}
      </span>
      <span className="relative flex min-w-0 flex-1 items-center gap-3 rounded-2xl border border-edge bg-paper px-3.5 py-4 transition-[border-color,box-shadow] hover:border-edge-strong hover:shadow-lifted focus-within:border-edge-strong focus-within:shadow-lifted">
        <MiniCover source={null} fallback={<BookClosedIcon />} size="md" muted={!chosen} />
        <span className="min-w-0 flex-1">
          <span
            /* `ink-mute`, not `ink-faint`: faint is the DISABLED token and
               measured 2.1:1 on paper (axe, 22/09), and this line is the
               instruction - the only thing saying what the control is for.
               Nothing here is disabled; the picker is waiting. */
            className={`line-clamp-2 text-sm leading-snug ${
              chosen ? "font-semibold" : "text-ink-mute"
            }`}
            title={chosen ? chosen.title : undefined}
          >
            {chosen ? chosen.title : placeholder}
          </span>
          {chosen?.note && (
            <span className="mt-1 block truncate text-xs text-ink-mute">
              {chosen.note}
            </span>
          )}
        </span>
        <ChevronDownIcon className="shrink-0 text-ink-mute" />
        <select
          data-raw
          data-overlay
          aria-label={label}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          className="absolute inset-0 opacity-0"
        >
          <option value="">{placeholder}</option>
          {books.map((book) => (
            <option key={book.id} value={book.id}>
              {book.title}
            </option>
          ))}
        </select>
      </span>
    </label>
  );
}

/** A book as a compact tile, two to a row - Apple Books' "continue" shape
 * without its colour: a paper card with a quiet edge that firms up and
 * lifts under the cursor (owner, 02/09), the cover at the left, the title on
 * at most two lines, one line of fact, and the actions as icons at the
 * right. A tile that cannot be acted on stands back, muted. */
export function BookTile({
  cover,
  title,
  meta,
  action,
  muted = false,
}: {
  cover: ReactNode;
  title: ReactNode;
  meta?: ReactNode;
  action?: ReactNode;
  muted?: boolean;
}) {
  return (
    <div
      className="flex min-w-0 items-center gap-3 rounded-2xl border border-edge bg-paper p-3 transition-[border-color,box-shadow] hover:border-edge-strong hover:shadow-lifted"
    >
      {/* A tile that cannot be acted on stands back by its cover (a
          `MiniCover muted` dims itself) and its name, NOT as a whole: the
          line under them says why (too large, DRM) and must stay readable -
          dimmed with the tile it fell under AA (27/09, axe color-contrast,
          HIG 3.12). */}
      {cover}
      <div className="min-w-0 flex-1">
        <div className={`line-clamp-2 text-sm font-semibold leading-snug ${muted ? "text-ink-mute" : ""}`} title={hoverText(title)}>
          {title}
        </div>
        {meta && <div className="mt-0.5 truncate text-xs text-ink-mute">{meta}</div>}
      </div>
      {action && <div className="flex shrink-0 items-center gap-1">{action}</div>}
    </div>
  );
}

/** Escape, or a click anywhere outside, closes a floating panel.
 *
 * Every panel here already closed on Escape and on its own ✕. Neither is
 * where a hand goes: the reader clicks back onto the book and expects the
 * panel to get out of the way (owner, 05/09). Returns the ref to put on the
 * panel - a click inside it is not a click outside.
 *
 * The button that OPENED the panel is exempt, because it toggles: closing on
 * its mousedown and reopening on its click would leave the panel stuck open
 * and the button apparently dead. Mark such a button `data-popover-trigger`.
 *
 * The transport is exempt too, for a different reason (owner, 10/09). Pause,
 * stop, skip and the speaker do not move the reader's attention anywhere -
 * they act on the reading the open panel is ABOUT. Closing the voice list
 * because somebody paused to hear a voice more clearly means reopening it and
 * finding their place again, every time. Mark such a control
 * `data-keeps-popover`; it is deliberately not the same mark as the trigger,
 * which is exempt because it toggles rather than because it belongs.
 */
export function useDismiss(onClose: () => void, enabled = true) {
  const panel = useRef<HTMLDivElement>(null);
  const giveBack = useLayerFocus(panel);
  useEffect(() => {
    if (!enabled) return;
    const onDown = (event: MouseEvent) => {
      const target = event.target as HTMLElement | null;
      if (!target || panel.current?.contains(target)) return;
      if (target.closest("[data-popover-trigger]")) return;
      if (target.closest("[data-keeps-popover]")) return;
      onClose();
    };
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") { onClose(); giveBack(); }
    };
    document.addEventListener("mousedown", onDown);
    window.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDown);
      window.removeEventListener("keydown", onKey);
    };
  }, [enabled, onClose, giveBack]);
  return panel;
}

/* Which hand is on the app, for the keyboard's half of HIG 4.2 (point 3).
   Only a real press counts as the pointer; a key counts as the keyboard.
   VoiceOver's own press is EXPECTED to reach the page as a bare click with
   neither in front of it, and so to leave the last answer standing - in
   practice the keyboard, which is who it is for. Expected, not measured:
   that is WebKit's behaviour, and the owner's VoiceOver checklist (item 6)
   is the check. Captured, so no handler further down can hide an event. */
let lastInput: "key" | "pointer" | null = null;
if (typeof window !== "undefined") {
  window.addEventListener("keydown", () => { lastInput = "key"; }, true);
  window.addEventListener("pointerdown", () => { lastInput = "pointer"; }, true);
}

/** Whether the press being handled came from the mouse (or a trackpad).
 *
 * The openers blur themselves after THAT press only: the tooltip follows
 * focus and would hang over the panel it just opened (owner, 06/09 and
 * 16/09), and App's Space handler skips anything with a `value` - a button
 * has one - so a focused opener would turn the next Space into a second
 * press instead of a pause. From the keyboard the focus has somewhere to go
 * instead: into the panel, then back (`useLayerFocus`). */
export const pressedByPointer = () => lastInput === "pointer";

const TABBABLE =
  'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

/** Every open layer's way back - what opened it, then what opened THAT -
 * so a layer opened from a row inside another layer that closes as it
 * opens (the voice settings' "Manage voices…") can still hand the focus
 * back to the button in the footer once the row is gone. */
const ways = new WeakMap<HTMLElement, HTMLElement[]>();

/** The keyboard's way into a floating layer and back out (HIG 4.2, point 3).
 *
 * Opened from the keyboard, the layer takes the focus itself - it is a named
 * `role="dialog"` (see `Surface`'s `dialog`), so VoiceOver reads its title
 * and the next Tab reaches its first control - unless something inside
 * already took it (a search field with `autoFocus`). Closed from the
 * keyboard, the focus goes back to what opened it; otherwise it falls to the
 * page and the next Tab starts again from the top of the window.
 *
 * Opened by the mouse, nothing moves, now or on the way out: pulling the
 * focus into the panel or handing it back to the opener would put back the
 * very tooltip and the Space trouble `pressedByPointer` is there to avoid.
 *
 * A layer marked `aria-modal` (a sheet over the scrim - nothing behind it
 * can be used) keeps Tab inside it, whichever hand opened it; a popover
 * lets it leave, since a click outside would close it anyway.
 *
 * Returns the way back, for Escape: at once, rather than when the layer has
 * finished fading out. */
export function useLayerFocus(layer: RefObject<HTMLElement | null>) {
  const way = useRef<HTMLElement[]>([]);
  useEffect(() => {
    const element = layer.current;
    if (!element) return;
    const active = document.activeElement;
    // Someone typing keeps their field: a layer never pulls the caret out.
    const typing = active instanceof HTMLInputElement || active instanceof HTMLTextAreaElement ||
      (active instanceof HTMLElement && active.isContentEditable);
    if (lastInput !== "pointer" && !typing) {
      // The focus already inside is this layer's own doing - React's
      // development double mount runs this twice - so the way back stays.
      if (active instanceof HTMLElement && active !== document.body && !element.contains(active)) {
        const host = active.closest<HTMLElement>('[role="dialog"]');
        way.current = [active, ...((host && host !== element && ways.get(host)) || [])];
        ways.set(element, way.current);
      }
      if (!element.contains(document.activeElement)) element.focus({ preventScroll: true });
    }
    const onTab = (event: KeyboardEvent) => {
      if (event.key !== "Tab" || element.getAttribute("aria-modal") !== "true") return;
      const stops = [...element.querySelectorAll<HTMLElement>(TABBABLE)]
        .filter((stop) => stop.getClientRects().length > 0 && !stop.closest("[inert]"));
      const at = document.activeElement;
      const first = stops[0];
      const last = stops[stops.length - 1];
      let to: HTMLElement | undefined;
      // A menu of this layer's, drawn on the body (MenuButton), handles its
      // own Tab: it hands the focus back to its button inside this layer.
      if (at instanceof HTMLElement && !element.contains(at) && at.closest("[data-menu-layer]")) return;
      if (!at || !element.contains(at)) to = event.shiftKey ? last : first;
      else if (event.shiftKey && (at === first || at === element)) to = last;
      else if (!event.shiftKey && at === last) to = first;
      if (!to && stops.length) return;
      event.preventDefault();
      to?.focus();
    };
    window.addEventListener("keydown", onTab, true);
    return () => {
      window.removeEventListener("keydown", onTab, true);
      // Closed from the keyboard with the focus inside (a ✕ pressed with
      // Enter): it fell to the page with the layer - put it back.
      const lost = !document.activeElement || document.activeElement === document.body;
      if (lost && lastInput !== "pointer") way.current.find((node) => node.isConnected)?.focus({ preventScroll: true });
    };
  }, [layer]);
  return useCallback(() => {
    if (lastInput !== "pointer") way.current.find((node) => node.isConnected)?.focus({ preventScroll: true });
  }, []);
}


/** An icon button that opens a short list of choices under it - or over
 * it, for a button in the bar at the bottom of the window (`side="above"`),
 * where a menu opened down falls out of the window (owner, 25/09).
 *
 * `side` is only the preference: the menu is measured against the window
 * (`placeLayer`) and flips when the other side is the one with room, and it
 * is drawn on the body, so a sheet that clips cannot cut it. The Apple Books
 * sheet's "Đồng bộ" menu opened down off the bottom of the window with its
 * last row cut in half (owner, 14/12).
 *
 * The first item is the default, marked as such; choosing anything closes
 * the menu, as do Escape and a click elsewhere. Small on purpose: this is
 * the "options behind an action" pattern, not a navigation menu. */
export function MenuButton({
  icon,
  label,
  items,
  disabled = false,
  align = "right",
  side = "below",
  onOpenChange,
}: {
  icon: ReactNode;
  label: string;
  items: readonly {
    /** A glyph before the label, for a menu of places rather than of
     * options - the mode switch shows each feature's own (owner, 16/09:
     * "thêm icon cho các tính năng"). 16px, `ink-mute`. */
    icon?: ReactNode;
    label: string;
    /** A small glyph right after the label that says something about the
     * item - the star on a favourite voice (HIG 3.13). Give it words for a
     * screen reader inside (`sr-only`); the glyph itself is aria-hidden. */
    mark?: ReactNode;
    hint?: string;
    onSelect: () => void;
  }[];
  disabled?: boolean;
  align?: "left" | "right";
  /** Which way it opens: toward the room the button has. */
  side?: "below" | "above";
  /** Told while the menu is open, for what must step aside from it - the
   * floating reading status above the transport (06/10). */
  onOpenChange?: (open: boolean) => void;
}) {
  const [open, setOpen] = useState(false);
  useEffect(() => {
    if (!open || !onOpenChange) return;
    onOpenChange(true);
    return () => onOpenChange(false);
  }, [open, onOpenChange]);
  const holder = useRef<HTMLSpanElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const list = useRef<HTMLDivElement>(null);
  const layer = useRef<HTMLDivElement>(null);
  const place = useAnchoredLayer(open, trigger, layer, { prefer: side, align, margin: 8 });
  useEffect(() => {
    if (!open) return;
    const items = () => [...(list.current?.querySelectorAll<HTMLElement>('[role="menuitem"]') ?? [])];
    // Opened from the keyboard, the first item takes the focus - the menu
    // pattern VoiceOver expects (HIG 4.2, point 3). From the mouse nothing
    // moves: the button let go of the focus when it was pressed.
    if (!pressedByPointer()) items()[0]?.focus({ preventScroll: true });
    const onDown = (event: MouseEvent) => {
      const target = event.target as Node;
      if (!holder.current?.contains(target) && !layer.current?.contains(target)) setOpen(false);
    };
    const onKey = (event: KeyboardEvent) => {
      // Swallow it entirely: the sheet under the menu also closes on
      // Escape, and one press should close only the menu. The keyboard that
      // was in the menu goes back to the button that opened it.
      if (event.key === "Escape") {
        event.stopImmediatePropagation();
        setOpen(false);
        if (holder.current?.contains(document.activeElement) || layer.current?.contains(document.activeElement)) trigger.current?.focus({ preventScroll: true });
        return;
      }
      const rows = items();
      const at = rows.indexOf(document.activeElement as HTMLElement);
      if (at < 0) return;
      // Tab leaves the menu and closes it, back onto its button. The menu
      // lives on the body, so the browser's own next stop after it would be
      // outside the sheet the button belongs to - past a modal's trap.
      if (event.key === "Tab") {
        event.preventDefault();
        trigger.current?.focus({ preventScroll: true });
        setOpen(false);
        return;
      }
      const to = event.key === "ArrowDown" ? (at + 1) % rows.length
        : event.key === "ArrowUp" ? (at - 1 + rows.length) % rows.length
        : event.key === "Home" ? 0
        : event.key === "End" ? rows.length - 1
        : -1;
      if (to < 0) return;
      event.preventDefault();
      rows[to].focus({ preventScroll: true });
    };
    document.addEventListener("mousedown", onDown);
    window.addEventListener("keydown", onKey, true);
    return () => {
      document.removeEventListener("mousedown", onDown);
      window.removeEventListener("keydown", onKey, true);
    };
  }, [open]);
  return (
    <span ref={holder} className="relative inline-flex">
      <IconButton
        ref={trigger}
        /* The tooltip follows focus, and a click leaves the button focused
           - so the tip sat over the menu's first row (16/09). Let it go -
           after a mouse press; the keyboard's focus moves into the menu. */
        onClick={(event) => { if (pressedByPointer()) event.currentTarget.blur(); setOpen((value) => !value); }}
        disabled={disabled}
        aria-label={label}
        title={label}
        aria-haspopup="menu"
        aria-expanded={open}
        className={open ? "text-ink" : ""}
      >
        {icon}
      </IconButton>
      {createPortal(
      <Presence open={open}>
        <div
          /* Outside the panel's DOM, so a panel that closes on a click
             outside it must be told this is part of it. */
          data-keeps-popover
          data-menu-layer
          className="fixed z-40"
          style={{
            left: place?.left ?? 0,
            top: place?.top ?? 0,
            // Unseen for the frame before it is measured, so it never shows
            // in the wrong place first - by opacity, not visibility, because
            // a menu opened from the keyboard focuses its first row at once.
            opacity: place ? undefined : 0,
            pointerEvents: place ? undefined : "none",
          }}
        >
        <Surface
          ref={layer}
          edge="strong"
          material="glass"
          radius="menu"
          layer="menu"
          className="min-w-[15rem] overflow-y-auto overscroll-contain p-2 shadow-lifted"
          style={place ? { maxHeight: place.maxHeight } : undefined}
        >
          <div ref={list} role="menu" aria-label={label} className="flex flex-col">
            {items.map((item, index) => (
              <button
                key={item.label}
                type="button"
                role="menuitem"
                /* Reached by the arrows, not by Tab (the menu pattern): Tab
                   leaves the menu, and closes it. */
                tabIndex={-1}
                onClick={() => {
                  const keys = !pressedByPointer();
                  setOpen(false);
                  item.onSelect();
                  // Chosen from the keyboard: back to the button, not to the
                  // top of the window. A layer the choice opens takes it from
                  // there, and hands it back to the button when it closes.
                  if (keys) trigger.current?.focus({ preventScroll: true });
                }}
                /* 12px, not the 8px this started at: the menu's own corner is
                 * 16 and its padding is 4, so a nested row is only concentric
                 * with it at 12 - which is also the control tier (owner asked
                 * for a rounder item, 02/09). Hardcoded rather than
                 * `--ctl-radius`, because this layer can float above a `pill`
                 * cluster and would inherit its shape. */
                className="flex items-center gap-2.5 rounded-xl px-3 py-2 text-left text-sm text-ink hover-wash"
              >
                {item.icon && (
                  <span className="shrink-0 text-ink-mute [&_svg]:h-4 [&_svg]:w-4">{item.icon}</span>
                )}
                <span className="flex-1">
                  {item.label}
                  {item.mark && (
                    <span className="ml-1.5 inline-flex align-[-0.125em] [&_svg]:h-3.5 [&_svg]:w-3.5">{item.mark}</span>
                  )}
                </span>
                {/* Mute, not faint: the hint says something ("Đang mở",
                    "⌥⌘S") and faint is the disabled shade - on the dark menu
                    it measured under 2:1 (owner, 17/09: "mờ quá"). */}
                {(item.hint || index === 0) && (
                  <span className="text-xs text-ink-mute">{item.hint ?? ""}</span>
                )}
              </button>
            ))}
          </div>
        </Surface>
        </div>
      </Presence>,
      document.body,
      )}
    </span>
  );
}


/** The side column: a real column of the layout, beside the content, not
 * a layer over it (HIG 3.16; owner, 16/09: "một sidebar riêng nằm một bên
 * của layout luôn chứ không phải là popover... giống như cách codex làm").
 *
 * Three tiers: a 52px head that is the window's drag region and holds the
 * macOS window buttons (the title bar is an overlay, so the lights sit
 * inside the column - `trafficLightPosition` in tauri.conf.json) with the
 * collapse switch at its right; a body the caller fills (navigation at
 * home, a book's lists inside one); a foot for what the app carries
 * everywhere. Folded is an 80px icon rail when supplied, otherwise 0; the
 * inner column keeps its full width so text does not rewrap while it slides; no
 * `@starting-style` - in a hidden WKWebView the timeline stands still and
 * an element stays at its starting style (measured 16/09).
 *
 * Whether it is open is not decided here: `ui/sidebarState.ts` holds the
 * rules (a hand beats the width, context changes the content), and the
 * caller passes the answer. */
/** How wide the folded column stands when it folds to icons: room for the
 * window's three lights (x 20-72) above a column of 40 px buttons. */
export const RAIL_WIDTH = 80;

export function SideColumn({
  open,
  width,
  onResize,
  onToggle,
  toggleLabel,
  resizeLabel,
  children,
  foot,
  rail,
  railFoot,
  notice,
  railNotice,
  showLogo = true,
}: {
  open: boolean;
  /** How wide it stands when open, in px - the person's to drag. */
  width: number;
  /** The edge being dragged: a width per move, then `null` when the hand
   * lets go (the moment to remember it). */
  onResize: (width: number | null) => void;
  onToggle: () => void;
  /** The switch's accessible name, for the state it would move to. */
  toggleLabel: string;
  resizeLabel: string;
  children: ReactNode;
  foot?: ReactNode;
  notice?: ReactNode;
  railNotice?: ReactNode;
  /** Folded, the column narrows to these icons instead of leaving the page
   * (owner, 09/10: "collapse dạng icon gọn gàng thay vì ẩn đi hẳn"). None,
   * and folding hides the column outright. App and reader both supply a
   * rail so their collapse, expand and drag behaviour stays the same. */
  rail?: ReactNode;
  /** Home navigation carries the app logo; document lists start directly. */
  showLogo?: boolean;
  /** The folded column's foot, above the switch that unfolds it. */
  railFoot?: ReactNode;
}) {
  /* The edge as a handle (owner, 16/09: "sidebar có thể nắm kéo để
     resize"): a strip over the hairline, pointer-captured so the drag
     survives leaving it, the width reported per move and the transition
     held off while a hand is on it - a column that eases after the cursor
     is a column that lags. Double-click puts the default back.
     The same edge folds and unfolds (owner, 09/10: "nắm kéo thông minh"):
     pulled out of the icons it opens, pushed in past the narrowest column
     it folds, snapping live at the line `dragTarget` draws so the hand
     sees where it will land before letting go. The fold itself is the
     switch's (`onToggle`), so it is remembered as a choice like a click. */
  const folded = rail !== undefined ? RAIL_WIDTH : 0;
  const [drag, setDrag] = useState<{ open: boolean } | null>(null);
  const dragging = drag !== null;
  /* Crossing the line, the column EASES to its new state (owner, 09/10:
     "animation khi nắm kéo từ collapse -> expand") - for one --dur-move,
     then it follows the hand again without a lag. */
  const [snapping, setSnapping] = useState(false);
  const snapTimer = useRef<number | null>(null);
  useEffect(() => () => { if (snapTimer.current !== null) window.clearTimeout(snapTimer.current); }, []);
  const shown = drag ? drag.open : open;
  const railed = !shown && rail !== undefined;
  const onPointerDown = (event: ReactPointerEvent<HTMLDivElement>) => {
    if (event.button !== 0) return;
    event.preventDefault();
    const handle = event.currentTarget;
    const start = event.clientX;
    const wasOpen = open;
    const from = open ? width : folded;
    let landed = { open, width: from };
    handle.setPointerCapture(event.pointerId);
    setDrag({ open });
    // The cursor stays a resize cursor while the column snaps away under it.
    document.documentElement.style.cursor = "col-resize";
    const move = (moved: PointerEvent) => {
      const before = landed.open;
      landed = dragTarget(from + moved.clientX - start, folded);
      if (landed.open !== before) {
        setSnapping(true);
        if (snapTimer.current !== null) window.clearTimeout(snapTimer.current);
        // --dur-move (240 ms); Reduce Motion zeroes the transition itself.
        snapTimer.current = window.setTimeout(() => { snapTimer.current = null; setSnapping(false); }, 240);
      }
      setDrag({ open: landed.open });
      if (landed.open) onResize(landed.width);
    };
    const stop = () => {
      handle.removeEventListener("pointermove", move);
      handle.removeEventListener("pointerup", stop);
      handle.removeEventListener("pointercancel", stop);
      document.documentElement.style.cursor = "";
      setDrag(null);
      // Folded by the drag, the column keeps the width it had, for the
      // next time it opens.
      if (!landed.open && wasOpen) onResize(width);
      onResize(null);
      if (landed.open !== wasOpen) onToggle();
    };
    handle.addEventListener("pointermove", move);
    handle.addEventListener("pointerup", stop);
    handle.addEventListener("pointercancel", stop);
  };
  return (
    <aside
      aria-label={text("sidebar.label")}
      // Folded, the column is off the page for the keyboard and the screen
      // reader too, not only for the eye: `inert` takes its controls out of
      // the tab order (WebKit has had it since 16.4).
      inert={(!shown && !railed) || undefined}
      style={{ width: shown ? width : railed ? RAIL_WIDTH : 0 }}
      className={`relative shrink-0 overflow-hidden bg-column ${
        dragging && shown && !snapping ? "" : "transition-[width] duration-(--dur-move) ease-standard"
      } ${shown || railed ? "border-r border-edge-alpha" : ""}`}
    >
      {railed && (
        <div className="fade-in flex h-full flex-col items-center" style={{ width: RAIL_WIDTH }}>
          {/* The same 60 px strip as the open column: the lights sit in it,
              and it is what the window is dragged by. */}
          <div data-tauri-drag-region className="h-[60px] w-full shrink-0" />
          {/* The switch that unfolds it leads, under the lights, where the
              open column keeps it too (owner, 09/10: "đưa nút expand sidebar
              lên trên") - SpeakEase's folded column does the same. */}
          <div className="flex shrink-0 justify-center pb-2">
            <IconButton onClick={onToggle} aria-label={toggleLabel} title={toggleLabel} aria-expanded={shown} tipSide="right">
              <SidebarIcon />
            </IconButton>
          </div>
          <div className="flex min-h-0 w-full flex-1 flex-col items-center gap-1 overflow-y-auto pb-3">{rail}</div>
          {railNotice && <div className="shrink-0 pb-3">{railNotice}</div>}
          {railFoot && (
            <div className="flex w-full shrink-0 flex-col items-center gap-1 border-t border-edge-alpha py-3">
              {railFoot}
            </div>
          )}
        </div>
      )}
      {/* Mounted for the whole drag, even while it snaps the column to 0 -
          the grip holds the pointer capture, and unmounting it would lose
          the hand's release. */}
      {(shown || railed || dragging) && (
        <div
          role="separator"
          aria-orientation="vertical"
          aria-label={resizeLabel}
          title={resizeLabel}
          onPointerDown={onPointerDown}
          onDoubleClick={() => {
            if (!open) { onToggle(); return; }
            onResize(Number.NaN); onResize(null);
          }}
          data-dragging={dragging || undefined}
          className="rail-grip absolute inset-y-0 right-0 z-10 w-1.5 cursor-col-resize"
        />
      )}
      {!railed && <div className="fade-in flex h-full flex-col" style={{ width }}>
        {/* The lights live in the first 88px of this strip (x 20-72, then
            16px of air) - in the window; a browser has none, and leaves no
            hole for them. The switch takes the far end, where Codex puts it.
            60px tall so its centre line (30) is the content toolbar's
            (pt-3 + half of 36): the lights, this switch and the toolbar's
            controls sit on ONE line across the window, folded or not
            (owner, 17/09: the lights rode above the title; then "đưa
            navbar lên trên một xíu"). */}
        <div
          data-tauri-drag-region
          className={`flex h-[60px] shrink-0 items-center justify-end pr-3 ${WINDOW_BUTTONS_IN_PAGE ? "pl-[88px]" : "pl-4"}`}
        >
          <IconButton onClick={onToggle} aria-label={toggleLabel} title={toggleLabel} aria-expanded={shown}>
            <SidebarIcon />
          </IconButton>
        </div>
        {rail !== undefined && showLogo && <AppLogo className="mx-4 mt-1 mb-4" />}
        <div className="flex min-h-0 flex-1 flex-col">{children}</div>
        {notice}
        {foot && (
          <div className="flex shrink-0 items-center gap-2 border-t border-edge-alpha px-4 py-3">{foot}</div>
        )}
      </div>}
    </aside>
  );
}

/** The dimmed, blurred window under a sheet in the middle of it (HIG 3.13,
 * owner 17/09: "một lớp blur overlay để focus vào phần modal"). Fixed to
 * the window so the side column dims with the page. It is not a button:
 * `useDismiss` already treats a click on it as a click outside the sheet,
 * and keeps the sheet up while a download runs. */
/** A setting with a page of its own, opened from the side column (owner,
 * 22/10: "tạo trang riêng cho các menu này, giống với SpeakEase"): the
 * toolbar carries its name, the body is one centred column that scrolls
 * under the chrome like the library does, and nothing floats or dims. The
 * same panels still open as popovers from the footer while reading. */
export function SettingsPage({ caption, footer, children }: {
  caption?: ReactNode;
  footer?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section className="settings-page flex min-h-0 flex-1 flex-col">
      <div className="shell-inset-content min-h-0 flex-1 overflow-y-auto">
        <div className="mx-auto flex w-full max-w-[44rem] flex-col px-6">
          {caption && <p className="m-0 mb-5 text-sm text-ink-mute">{caption}</p>}
          {children}
          {footer && <div className="mt-6 flex flex-wrap items-center gap-4">{footer}</div>}
        </div>
      </div>
    </section>
  );
}

export function Scrim() {
  // A strong blur: the window behind is a backdrop, not a page seen through
  // gauze (owner, 17/09: "blur mạnh hơn, để nó như là một nền background").
  // `scrim`: fades with the sheet it sits under (HIG 3.17), through the
  // same `Presence` - it is a sibling of the sheet, so the one state covers
  // both.
  return <div aria-hidden="true" className="scrim fixed inset-0 z-20 bg-scrim backdrop-blur-2xl" />;
}

/** One entry of the column's navigation: a glyph and a name, painted `tint`
 * + `ink` when it is the screen on show - the column's "you are here", one
 * rung over the hover wash (HIG 3.16; it was `wash`, so the open entry and
 * a hovered neighbour were the same colour). */
export function RailItem({
  icon,
  label,
  active = false,
  onPress,
  trailing,
}: {
  icon?: ReactNode;
  label: ReactNode;
  active?: boolean;
  onPress: () => void;
  trailing?: ReactNode;
}) {
  return (
    <button
      onClick={onPress}
      aria-current={active ? "page" : undefined}
      className={`flex w-full items-center gap-3 rounded-[var(--ctl-radius)] px-3 py-2 text-left text-sm transition-colors ${
        active ? "bg-tint text-ink" : "text-ink-mute hover:bg-wash hover:text-ink"
      }`}
    >
      {icon && <span className="shrink-0">{icon}</span>}
      <span className="min-w-0 flex-1 truncate">{label}</span>
      {trailing}
    </button>
  );
}

/** A navigation entry of the folded column: the glyph alone, its name on
 * hover and to a screen reader, painted like `RailItem` when it is the
 * screen on show. */
/** The app's name at the head of the open column: its icon, small, beside
 * the name in the display face, "Ease" in the brand blue - the same mark
 * SpeakEase carries, so the two apps read as one family (owner, 09/10:
 * "hệ thống app đồng bộ với nhau"). A brand name, the same in every
 * language. Home screens only: a book's column leads with the book. */
/** A glyph on a soft brand-tinted tile: the entry points of Read home. */
export function IconTile({ children }: { children: ReactNode }) {
  return <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[color-mix(in_srgb,var(--color-brand-600)_14%,transparent)] text-brand-600">{children}</span>;
}

export function AppLogo({ className = "" }: { className?: string }) {
  return (
    <div role="img" aria-label="ReadEase" className={`flex select-none items-center gap-2.5 ${className}`}>
      <img
        src={readeaseMark}
        alt=""
        width={31}
        height={31}
        draggable={false}
        className="shrink-0 rounded-[7px]"
      />
      <span aria-hidden className="font-[family-name:var(--font-display)] text-[19px] font-bold leading-none tracking-[-0.02em]">
        <span className="text-ink">Read</span>
        <span className="text-brand-600">Ease</span>
      </span>
    </div>
  );
}

export function RailIcon({
  icon,
  label,
  active = false,
  onPress,
  preview = false,
  expanded,
}: {
  icon: ReactNode;
  label: string;
  active?: boolean;
  onPress: () => void;
  /** A reader list has an interactive preview instead of a help tag. */
  preview?: boolean;
  expanded?: boolean;
}) {
  // The app's own help tag, beside the icon: a folded column has no words,
  // so the name is the tooltip (owner, 09/10). WKWebView shows no `title`.
  return (
    <IconButton
      onClick={onPress}
      aria-label={label}
      title={preview ? undefined : label}
      tipSide="right"
      aria-current={active ? "page" : undefined}
      aria-expanded={expanded}
      frame="grid h-10 w-10 shrink-0 place-items-center rounded-[var(--ctl-radius)]"
      className={active ? "bg-tint text-ink" : "text-ink-mute hover:bg-wash hover:text-ink"}
    >
      {icon}
    </IconButton>
  );
}


/** A named group of rail items - "Đang đọc" - with the heading the app's
 * other groups wear (`GroupedSection`: small caps, tracked, mute), so a
 * section reads as a section here as it does in the settings panels
 * (owner, 17/09, of the plain sentence-case label: "thử style khác"). */
export function RailGroup({ title, children }: { title: string; children: ReactNode }) {
  return (
    /* Groups are told apart by space alone (owner, 21/10: "bỏ đi divider,
       phân tích bằng spacing thôi"): the gap above a group is wider than
       the one under its heading, which is wider than between its items. */
    <div className="mt-7">
      <p className="m-0 px-3 pb-2 text-xs font-semibold uppercase tracking-wide text-ink-mute">{title}</p>
      <div className="flex flex-col gap-1">{children}</div>
    </div>
  );
}
