/** Where a layer hung from a control goes: the one rule every dropdown and
 * popover in the app places itself by.
 *
 * A layer positioned by CSS alone (`absolute top-full`) knows nothing about
 * the window: the Apple Books sheet's "Đồng bộ" menu opened down from the
 * sheet's footer and the bottom of the window cut its second row in half
 * (owner, 14/12: "dropdown bị crop xuống dưới app"). So a layer is measured
 * against the control's rectangle and the window, drawn `fixed` through a
 * portal so no clipping ancestor can cut it, and:
 *
 * - opens on the side it prefers when the whole layer fits there;
 * - flips to the other side when only that one fits;
 * - when neither does, takes the roomier side and scrolls inside it;
 * - lines up with the control's left or right edge, kept inside the window.
 *
 * Pure, so it can be tested without a DOM. */

export type Side = "below" | "above";

export type Placement = {
  left: number;
  top: number;
  /** The most the layer may be tall on the side it took. */
  maxHeight: number;
  side: Side;
  /** Whether the whole layer fits on that side - a caller with a better
   * answer for "fits nowhere" (the voice list opens over its button) can
   * use its own. */
  fits: boolean;
};

export type Rect = { top: number; bottom: number; left: number; right: number };

export function placeLayer({
  anchor,
  width,
  height,
  viewport,
  prefer = "below",
  align = "right",
  gap,
  margin,
}: {
  anchor: Rect;
  width: number;
  height: number;
  viewport: { width: number; height: number };
  prefer?: Side;
  align?: "left" | "right";
  /** Between the control and the layer (`LAYER_GAP`). */
  gap: number;
  /** Kept clear between the layer and the window's edge. */
  margin: number;
}): Placement {
  const room: Record<Side, number> = {
    below: Math.max(0, viewport.height - anchor.bottom - gap - margin),
    above: Math.max(0, anchor.top - gap - margin),
  };
  const other: Side = prefer === "below" ? "above" : "below";
  const fits = height <= room[prefer] ? prefer : height <= room[other] ? other : null;
  const side = fits ?? (room[prefer] >= room[other] ? prefer : other);
  const shown = Math.min(height, room[side]);
  const top = side === "below" ? anchor.bottom + gap : anchor.top - gap - shown;
  const wanted = align === "right" ? anchor.right - width : anchor.left;
  const left = Math.max(margin, Math.min(wanted, viewport.width - width - margin));
  return { left, top, maxHeight: room[side], side, fits: fits !== null };
}
