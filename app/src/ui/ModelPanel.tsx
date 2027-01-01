/** What is left of the old per-language model panel: the download in flight
 * and the last word about one. The rows themselves are `VoiceLibrary.tsx`;
 * a download that belongs to a row is drawn on that row (RE-VOICE-019), so
 * only the ones no row owns - the translator's, one already running when the
 * app looked - stand here, under whichever page started them.
 */
import { runtime, text } from "../i18n";
import { Button, ProgressBar } from "./controls";
import { libraryOfJob } from "./voiceLibrary";
import type { Models } from "./useModels";

/** The download in flight and the last word about one, under whichever
 * rows started it. */
export function ModelProgress({ models, className = "" }: { models: Models; className?: string }) {
  const { job: running, note, status } = models;
  const job = running && libraryOfJob(running, status) === null ? running : null;
  if (!job && !note) return null;
  return (
    <div className={className}>
      {job && (
        <div className="flex items-center gap-3">
          <div className="min-w-0 flex-1">
            <ProgressBar value={job.progress ?? 0} />
          </div>
          <Button size="sm" onClick={models.cancel}>
            {text("model.cancel")}
          </Button>
        </div>
      )}
      {/* The engine writes its progress in Vietnamese; every sentence it
          says is in RUNTIME_EN, so the line is said in the reader's
          language - it showed the engine's own words in English (27/09).
          A line the shell wrote itself passes through unchanged. */}
      {(job?.message ?? note) && (
        <p className="m-0 mt-2 text-xs leading-relaxed text-ink-mute">{runtime(job?.message ?? note ?? "")}</p>
      )}
    </div>
  );
}
