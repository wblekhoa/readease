/** The voice libraries on this Mac and how to add to them.
 *
 * The owner asked for one place that sums it up - what is on this Mac, how
 * big it is, which keys are in - and where the download or the key happens
 * (15/09: "một nơi thống kê để user quản lý và tải model hoặc nhập API").
 * Two frames share the body: the sheet opened from the gear on the home
 * screen, and the first-run screen, which is this body before anything can
 * read.
 *
 * Rows, not cards (HIG §1): the libraries are one titled group, then the
 * translators, then the providers. Nothing here is required: every row is an
 * offer, and every Remove asks first (RE-VOICE-020).
 */
import type { ReactNode } from "react";
import { text } from "../i18n";
import { Button, IconButton, Notice, Surface } from "./controls";
import { CloseIcon } from "./icons";
import { Scrim, SettingsPage, useDismiss } from "./patterns";
import { ModelProgress } from "./ModelPanel";
import { VoiceLibraryRows } from "./VoiceLibrary.tsx";
import { ProviderKeys } from "./ProviderKeys";
import { isPaidVoice, providerOf } from "./readingCost";
import type { RemovalTarget } from "./modelRemoval";
import { sourcesLine } from "./readingSources";
import type { Models } from "./useModels";
import type { TranslationSettings } from "./translation";
import { TranslationSources } from "./TranslationSources";
import type { Voice } from "./voiceShortlist";

export type SourcesProps = {
  models: Models;
  voices: readonly Voice[];
  /** Provider id → whether a key is stored. Never the key. */
  keysSet: Record<string, boolean>;
  onSaveKey: (provider: string, key: string) => Promise<{ ok: boolean; code: string | null }>;
  /** Something is being read: nothing is fetched or removed under it. */
  reading: boolean;
  /** RE-PLAY-030: the translators, between the libraries and the API keys. */
  translation?: ReactNode;
  /** Asks to remove a library or the translator, naming the button that
   * asked: the app opens the confirm. Nothing goes before it. */
  onRemove: (id: RemovalTarget, opener?: HTMLElement) => void;
  /** The confirm is open: the sheet must not dismiss itself under it. */
  confirming?: boolean;
};

export { sourcesLine };

export function ReadingSources({ models, voices, keysSet, onSaveKey, reading, translation, onRemove }: SourcesProps) {
  const voicesOf = Object.fromEntries(
    voices.filter((voice) => isPaidVoice(voice.id)).reduce((counts, voice) => {
      const provider = providerOf(voice.id);
      if (provider) counts.set(provider, (counts.get(provider) ?? 0) + 1);
      return counts;
    }, new Map<string, number>()),
  );
  return (
    <>
      <VoiceLibraryRows models={models} voices={voices} reading={reading} onRemove={onRemove} />
      {translation}
      <ProviderKeys
        title={text("hub.section_api")}
        keysSet={keysSet}
        voicesOf={voicesOf}
        onSaveKey={onSaveKey}
      />
      <Notice tone="info" compact className="mt-3 block">{text("hub.api_note")} {text("key.local_only")}</Notice>
    </>
  );
}

/** The sheet the gear on the home screen opens. */
export function SourcesHub({ onClose, translationSummary, translationSettings, onOpenTranslation, page = false, confirming = false, ...sources }: SourcesProps & {
  onClose: () => void;
  /** A page of its own from the side column (owner, 22/10), not a sheet. */
  page?: boolean;
  translationSummary: string;
  translationSettings: TranslationSettings;
  onOpenTranslation: () => void;
}) {
  const downloading = sources.models.job !== null;
  // Esc and a click outside close it - not over a running download, which
  // would go on behind a closed sheet with nothing on screen to say so.
  const sheet = useDismiss(onClose, !downloading && !page && !confirming);
  const rows = (
    <ReadingSources {...sources} translation={
      <TranslationSources settings={translationSettings} summary={translationSummary}
        onOpenSettings={onOpenTranslation} disabled={downloading}
        models={sources.models} reading={sources.reading}
        onRemove={(opener) => sources.onRemove("translator", opener)} />
    } />
  );
  /* A download in flight stands at the TOP of the page, under its caption:
     at the foot of a long page it was out of view while every button was
     locked - the trap the sheet's footer was moved out of on 27/09. */
  if (page) return (
    <SettingsPage>
      <ModelProgress models={sources.models} className="mb-2" />
      {rows}
    </SettingsPage>
  );
  return (
    <>
    <Scrim />
    <Surface
      edge="strong"
      radius="sheet"
      ref={sheet}
      dialog={text("hub.title")}
      modal
      /* The Apple Books sheet's frame: a layer that stands on its own in the
         middle of the window, capped so a short window scrolls the body. */
      layer="sheet"
      className="fixed left-1/2 top-1/2 z-30 flex max-h-[84%] w-[36rem] max-w-[calc(100vw-3rem)] -translate-x-1/2 -translate-y-1/2 flex-col overflow-hidden shadow-lifted"
    >
      <div className="flex shrink-0 items-start gap-3 px-6 pb-2 pt-5">
        <div className="min-w-0 flex-1">
          <h2 className="m-0 text-base font-bold">{text("hub.title")}</h2>
        </div>
        <IconButton
          onClick={onClose}
          disabled={downloading}
          aria-label={text("aria.close")}
          title={text("aria.close")}
        >
          <CloseIcon />
        </IconButton>
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto px-6 pb-6">
        {rows}
      </div>
      {/* Nothing to confirm: every row acts on its own. The one button is
          the way out, for a person who came from the settings panel. A
          download in flight stands beside it, where it is always in view -
          it sat at the end of the scrolling body, out of sight at the
          window's floor while every button here, Close too, was locked
          (27/09). The Apple Books sheet keeps its progress in the same
          spot. */}
      <div className="flex shrink-0 items-center gap-4 border-t border-edge px-6 py-3">
        <ModelProgress models={sources.models} className="min-w-0 flex-1" />
        <Button size="sm" disabled={downloading} onClick={onClose} className="ml-auto">{text("aria.close")}</Button>
      </div>
    </Surface>
    </>
  );
}
