"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Eye, EyeOff, Plus, Trash2 } from "lucide-react";

import { buttonPrimary, buttonSecondary, inputClass, useErrorText } from "@/features/teacher-market/components/ui";
import { useTranslation } from "@/lib/i18n/use-translation";

import { addMaterial, deleteMaterial, getMaterials, updateMaterial, type MaterialScope } from "../services/online-service";
import type { MaterialKind } from "../types";
import MaterialList from "./material-list";

/** Files, links and texts of one course: the course teacher (while the admin allows it) or the Super Admin. */
export default function MaterialsManager({ courseId, scope, canEdit = true }: { courseId: string; scope: MaterialScope; canEdit?: boolean }) {
  const { t } = useTranslation();
  const errorText = useErrorText();
  const qc = useQueryClient();
  const key = ["course-materials", scope, courseId];
  const q = useQuery({ queryKey: key, queryFn: () => getMaterials(scope, courseId) });
  const refresh = () => void qc.invalidateQueries({ queryKey: key });
  const [kind, setKind] = useState<MaterialKind>("file");
  const [title, setTitle] = useState("");
  const [url, setUrl] = useState("");
  const [body, setBody] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [round, setRound] = useState(0); // clears the file input after an upload
  const add = useMutation({
    mutationFn: () => addMaterial(scope, courseId, { kind, title, url: kind === "link" ? url : undefined, body: body || undefined,
                                                     file: kind === "file" ? file : null }),
    onSuccess: () => { setTitle(""); setUrl(""); setBody(""); setFile(null); setRound((n) => n + 1); refresh(); },
  });
  const toggle = useMutation({ mutationFn: (m: { id: string; is_published: boolean }) => updateMaterial(scope, courseId, m.id, { is_published: m.is_published }),
                               onSuccess: refresh });
  const remove = useMutation({ mutationFn: (id: string) => deleteMaterial(scope, courseId, id), onSuccess: refresh });
  const failed = toggle.error ?? remove.error;

  return (
    <div className="space-y-4" data-testid="materials-manager">
      {q.isLoading ? <p className="text-sm text-text-muted">…</p> : q.isError ? <p className="text-sm text-danger" role="alert">{errorText(q.error)}</p> : (
        <MaterialList materials={q.data ?? []} actions={canEdit ? (m) => (
          <>
            <button type="button" className={buttonSecondary} disabled={toggle.isPending} onClick={() => toggle.mutate({ id: m.id, is_published: !m.is_published })}
                    data-testid="material-toggle">
              {m.is_published ? <EyeOff size={15} /> : <Eye size={15} />} {t(m.is_published ? "online.hide" : "online.show")}</button>
            <button type="button" className={`${buttonSecondary} text-danger`} disabled={remove.isPending} aria-label={t("online.remove")}
                    onClick={() => { if (window.confirm(t("online.removeConfirm", { title: m.title }))) remove.mutate(m.id); }} data-testid="material-delete">
              <Trash2 size={15} /></button>
          </>
        ) : undefined} />
      )}
      {failed ? <p className="text-sm text-danger" role="alert">{errorText(failed)}</p> : null}
      {!canEdit ? <p className="text-sm text-text-muted" data-testid="materials-locked">{t("market.err_MATERIALS_NOT_ALLOWED")}</p> : (
        <form className="space-y-3 border-t border-surface-border pt-4" onSubmit={(e) => { e.preventDefault(); add.mutate(); }} data-testid="material-form">
          <p className="text-sm font-semibold text-text-primary">{t("online.addMaterial")}</p>
          <div className="grid gap-3 sm:grid-cols-[140px_1fr]">
            <label className="text-xs text-text-secondary">{t("online.kind")}
              <select className={inputClass} value={kind} onChange={(e) => setKind(e.target.value as MaterialKind)} data-testid="material-kind">
                {(["file", "link", "text"] as const).map((k) => <option key={k} value={k}>{t(`online.kind_${k}`)}</option>)}
              </select></label>
            <label className="text-xs text-text-secondary">{t("online.materialTitle")}
              <input className={inputClass} value={title} onChange={(e) => setTitle(e.target.value)} required minLength={2} maxLength={200} data-testid="material-title" /></label>
          </div>
          {kind === "file" && (
            <label className="block text-xs text-text-secondary">{t("online.materialFile")}
              <input key={round} type="file" required accept=".pdf,.jpg,.jpeg,.png,.webp,.mp3,.m4a" className={inputClass}
                     onChange={(e) => setFile(e.target.files?.[0] ?? null)} data-testid="material-file" /></label>
          )}
          {kind === "link" && (
            <label className="block text-xs text-text-secondary">{t("online.materialUrl")}
              <input type="url" required className={inputClass} value={url} onChange={(e) => setUrl(e.target.value)} maxLength={1000} data-testid="material-url" /></label>
          )}
          <label className="block text-xs text-text-secondary">{t("online.materialText")}
            <textarea className={inputClass} rows={2} value={body} onChange={(e) => setBody(e.target.value)} required={kind === "text"} maxLength={10000}
                      data-testid="material-body" /></label>
          {add.isError && <p className="text-sm text-danger" role="alert">{errorText(add.error)}</p>}
          <button type="submit" className={buttonPrimary} disabled={add.isPending} data-testid="material-add"><Plus size={16} /> {t("online.addMaterial")}</button>
        </form>
      )}
    </div>
  );
}
