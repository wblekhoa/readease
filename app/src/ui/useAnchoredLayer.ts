import { useLayoutEffect, useState } from "react";
import type { RefObject } from "react";
import { placeLayer } from "./anchor";
import type { Placement, Side } from "./anchor";
import { LAYER_GAP } from "./controls";

/** Measure an open layer against its control and the window (`placeLayer`),
 * and measure again when the window resizes or anything scrolls under it.
 * `null` until the first measurement: hide the layer for that frame. */
export function useAnchoredLayer(
  open: boolean,
  trigger: RefObject<HTMLElement | null>,
  layer: RefObject<HTMLElement | null>,
  { prefer = "below", align = "right", margin = 12 }: { prefer?: Side; align?: "left" | "right"; margin?: number } = {},
): Placement | null {
  const [place, setPlace] = useState<Placement | null>(null);
  useLayoutEffect(() => {
    // Kept on close, so a menu fades out where it stood; an open measures
    // again before it is painted.
    if (!open) return;
    const measure = () => {
      const box = layer.current;
      const at = trigger.current?.getBoundingClientRect();
      if (!box || !at) return;
      setPlace(placeLayer({
        anchor: at,
        width: box.offsetWidth,
        height: box.scrollHeight,
        viewport: { width: window.innerWidth, height: window.innerHeight },
        prefer,
        align,
        gap: LAYER_GAP,
        margin,
      }));
    };
    measure();
    window.addEventListener("resize", measure);
    // Capture: a scroll in any container moves the control, not only the page's.
    window.addEventListener("scroll", measure, true);
    return () => {
      window.removeEventListener("resize", measure);
      window.removeEventListener("scroll", measure, true);
    };
  }, [open, trigger, layer, prefer, align, margin]);
  return place;
}
