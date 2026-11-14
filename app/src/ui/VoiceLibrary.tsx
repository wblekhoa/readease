/** The voice libraries on this Mac: one titled list, one row per library, and
 * the confirm every Remove goes through (RE-VOICE-019, RE-VOICE-020).
 *
 * Rows only; what is installed and what is in flight live in `useModels`, so
 * the hub, the first-run screen and the settings panel's empty tab draw the
 * same facts. The rules - which rows, their states, their sentences - are in
 * `voiceLibrary.ts`, which has the tests; this file draws them.
 */
import { runtime, text } from "../i18n";
import { Button, ProgressBar, Surface } from "./controls";
import { GroupedRow, GroupedSection, Scrim, useDismiss } from "./patterns";
import type { LibraryId } from "./readingSources";
import type { Models } from "./useModels";
import {
  libraryHeading,
  libraryName,
  libraryRows,
  rowDimmed,
  rowInstalled,
  rowSubtitle,
  type LibraryRow,
  type RemoveCopy,
} from "./voiceLibrary";
import type { Voice } from "./voiceShortlist";

export function VoiceLibraryRows({
  models,
  voices,
  reading,
  onRemove,
  only,
}: {
  models: Models;
  voices: readonly Voice[];
  /** A reading or an export runs: nothing is fetched or removed under it. */
  reading: boolean;
  /** Asks to remove a library, naming the button that asked. Nothing is
   * removed until the dialog confirms. */
  onRemove: (id: LibraryId, opener?: HTMLElement) => void;
  /** Only these libraries, in the page's order (the settings panel's empty tab). */
  only?: readonly LibraryId[];
}) {
  const { status, job, removing } = models;
  const all = libraryRows({ status, voices, job, removing: removing?.id ?? null, busy: reading });
  const rows = only ? all.filter((row) => only.includes(row.id)) : all;
  if (!rows.length) return null;
  const { title, used } = libraryHeading(rows);
  return (
    <GroupedSection
      anchor="voice-libraries"
      title={<>{title}{used && <span className="font-normal normal-case"> · {used}</span>}</>}
    >
      {rows.map((row) => (
        <LibraryRowView key={row.id} row={row} models={models} onRemove={onRemove} />
      ))}
    </GroupedSection>
  );
}

function LibraryRowView({
  row,
  models,
  onRemove,
}: {
  row: LibraryRow;
  models: Models;
  onRemove: (id: LibraryId, opener?: HTMLElement) => void;
}) {
  const name = libraryName(row.id);
  // A locked button says why: nothing on screen otherwise explains a reading.
  const lock = row.disabled ? { disabled: true, title: text("voicelib.busy") } : {};
  const build = row.id === "vieneu-fp32" ? "fp32" : "int8";
  const start = () => {
    if (row.id === "kokoro") void models.downloadEnglish();
    else if (row.id === "voxcpm") void models.downloadVoxcpm();
    else void models.downloadVietnamese(build);
  };
  const job = models.job;
  // Green dot only for a library whole on this Mac; only one that is not here reads dimmer. Room is kept for the dot.
  const installed = rowInstalled(row);
  const dimmed = rowDimmed(row);
  return (
    <GroupedRow
      title={
        <span className={`inline-flex items-center gap-2 ${dimmed ? "text-ink-mute" : ""}`}>
          <span aria-hidden="true" className={`h-2 w-2 shrink-0 rounded-full ${installed ? "bg-ok" : ""}`} />
          {name}
        </span>
      }
      subtitle={
        row.state === "downloading" ? (
          <div className="mt-1.5">
            <ProgressBar value={job?.progress ?? 0} />
            {job?.message && <div className="mt-1">{runtime(job.message)}</div>}
          </div>
        ) : (
          rowSubtitle(row, models.removing?.message)
        )
      }
      trailing={
        <>
          {row.cancel && (
            <Button size="sm" onClick={models.cancel}>{text("model.cancel")}</Button>
          )}
          {row.download && (
            <Button
              size="sm"
              aria-label={`${text(row.download === "resume" ? "model.resume" : "voicelib.download")} ${name}`}
              onClick={start}
              {...lock}
            >
              {text(row.download === "resume" ? "model.resume" : "voicelib.download")}
            </Button>
          )}
          {row.use && (
            <Button size="sm" aria-label={`${text("model.use_build")} ${name}`} onClick={start} {...lock}>
              {text("model.use_build")}
            </Button>
          )}
          {row.remove && (
            <Button
              size="sm"
              aria-label={`${text("model.remove")} ${name}`}
              onClick={(event) => onRemove(row.id, event.currentTarget)}
              {...lock}
            >
              {text("model.remove")}
            </Button>
          )}
        </>
      }
    />
  );
}

/** The confirm before a library (or the translator) goes: what is freed,
 * what is lost, what is in use. Focus starts on Cancel and Escape cancels;
 * the destructive button is the danger one and is never the focused one.
 * Cancelling puts the focus back on the button that opened it: the layer's
 * own way back is never recorded, because Cancel takes the focus first. */
export function VoiceLibraryRemoveDialog({
  copy,
  opener,
  onCancel,
  onConfirm,
  blocked = false,
}: {
  copy: RemoveCopy;
  /** The Remove button that asked. */
  opener?: HTMLElement | null;
  /** A reading, an export, a download or a removal runs, perhaps one that
   * began after the dialog opened: Xóa is locked, with the reason as its title. */
  blocked?: boolean;
  onCancel: () => void;
  onConfirm: () => void;
}) {
  const cancel = () => {
    onCancel();
    if (opener?.isConnected) opener.focus({ preventScroll: true });
  };
  const layer = useDismiss(cancel);
  const lines = [copy.frees, copy.lost, copy.inUse, copy.spare, copy.last].filter(
    (line): line is string => line !== null,
  );
  return (
    <>
      <Scrim />
      <Surface
        ref={layer}
        dialog={copy.title}
        modal
        edge="strong"
        radius="sheet"
        layer="popover"
        className="absolute left-1/2 top-1/2 z-50 w-[26rem] max-w-[calc(100vw-3rem)] -translate-x-1/2 -translate-y-1/2 p-6 shadow-lifted"
      >
        <h2 className="m-0 text-base font-bold">{copy.title}</h2>
        {lines.map((line) => (
          <p key={line} className="m-0 mt-2 text-sm text-ink-mute">{line}</p>
        ))}
        <div className="mt-5 flex flex-wrap gap-2">
          <Button autoFocus onClick={cancel}>{text("voicelib.cancel")}</Button>
          <Button
            variant="danger"
            onClick={onConfirm}
            {...(blocked ? { disabled: true, title: text("voicelib.busy") } : {})}
          >
            {text("model.remove")}
          </Button>
        </div>
      </Surface>
    </>
  );
}
