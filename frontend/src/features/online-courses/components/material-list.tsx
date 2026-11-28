"use client";

import { useState, type ReactNode } from "react";
import { ExternalLink, FileText, Headphones, Image as ImageIcon, Link2, Type } from "lucide-react";

import { Modal, buttonSecondary, useErrorText } from "@/features/teacher-market/components/ui";
import { useTranslation } from "@/lib/i18n/use-translation";

import { materialBlob } from "../services/online-service";
import type { Material } from "../types";

const ICONS = { pdf: FileText, image: ImageIcon, audio: Headphones, link: Link2, text: Type };

/** Opens a protected course file from a blob URL: audio and pictures in a window here, a PDF as a download / viewer tab. */
function FileButton({ material }: { material: Material }) {
  const { t } = useTranslation();
  const errorText = useErrorText();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [shown, setShown] = useState<string | null>(null);
  const open = async () => {
    setBusy(true);
    setError("");
    try {
      const url = URL.createObjectURL(await materialBlob(material.file_url!));
      if (material.file_type === "pdf") {
        const a = document.createElement("a");
        a.href = url;
        a.download = `${material.title}.pdf`;
        a.click();
        setTimeout(() => URL.revokeObjectURL(url), 60_000);
      } else setShown(url);
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  };
  const close = () => {
    if (shown) URL.revokeObjectURL(shown);
    setShown(null);
  };
  return (
    <>
      <button type="button" className={buttonSecondary} disabled={busy} onClick={() => void open()} data-testid="material-open">{t("online.openFile")}</button>
      {error && <p className="basis-full text-xs text-danger" role="alert">{error}</p>}
      <Modal open={!!shown} onClose={close} title={material.title} wide testId="material-viewer">
        {shown && (material.file_type === "audio"
          ? <audio controls autoPlay src={shown} className="w-full" />
          // eslint-disable-next-line @next/next/no-img-element -- a blob URL of a protected file
          : <img src={shown} alt={material.title} className="mx-auto max-h-[70dvh] max-w-full rounded-xl object-contain" />)}
      </Modal>
    </>
  );
}

export default function MaterialList({ materials, actions }: { materials: Material[]; actions?: (m: Material) => ReactNode }) {
  const { t } = useTranslation();
  if (!materials.length) return <p className="text-sm text-text-muted" data-testid="materials-empty">{t("online.materialsEmpty")}</p>;
  return (
    <ul className="space-y-2">
      {materials.map((m) => {
        const Icon = ICONS[m.kind === "file" ? m.file_type ?? "pdf" : m.kind];
        return (
          <li key={m.id} className="flex flex-wrap items-center gap-3 rounded-xl bg-surface-bg p-3 ring-1 ring-surface-border" data-testid="material-row">
            <Icon size={18} className="shrink-0 text-accent-blue" aria-hidden />
            <div className="min-w-0 flex-1">
              <p className="break-words text-sm font-semibold text-text-primary">{m.title}
                {!m.is_published && <span className="ml-2 text-xs font-normal text-text-muted">({t("online.hidden")})</span>}</p>
              {m.body && <p className="whitespace-pre-line break-words text-sm text-text-secondary">{m.body}</p>}
            </div>
            {m.kind === "file" && m.file_url && <FileButton material={m} />}
            {m.kind === "link" && m.url && (
              <a href={m.url} target="_blank" rel="noopener noreferrer" className={buttonSecondary} data-testid="material-link">
                <ExternalLink size={15} /> {t("online.openLink")}</a>
            )}
            {actions?.(m)}
          </li>
        );
      })}
    </ul>
  );
}
