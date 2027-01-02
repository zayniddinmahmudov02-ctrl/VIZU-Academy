"use client";

import { useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";

import { AdminButton, AdminCard, AdminCheckbox, AdminPageHeader } from "@/components/admin/admin-ui";
import {
  getLanguage,
  getLanguageSettings,
  updateLanguageSettings,
} from "@/features/admin/services/language-management-service";
import type { LanguageSettings } from "@/features/admin/types/language.types";
import { tx } from "@/lib/i18n/tx";

const TOGGLE_GROUPS: { title: string; keys: (keyof Omit<LanguageSettings, "language_id">)[] }[] = [
  {
    get title() { return tx("Kompetenzen"); },
    keys: ["vocabulary_enabled", "grammar_enabled", "reading_enabled", "listening_enabled", "writing_enabled", "speaking_enabled"],
  },
  {
    get title() { return tx("Bewertung & Prüfungen"); },
    keys: ["homework_enabled", "quiz_enabled", "mock_exams_enabled", "certificates_enabled"],
  },
  {
    get title() { return tx("KI-Funktionen"); },
    keys: ["ai_writing_enabled", "ai_speaking_enabled"],
  },
  {
    get title() { return tx("Plattform"); },
    keys: ["leaderboard_enabled", "video_lessons_enabled", "media_library_enabled"],
  },
];

const LABELS: Record<string, string> = {
  get certificates_enabled() { return tx("Certificates"); },
  get leaderboard_enabled() { return tx("Leaderboard"); },
  get vocabulary_enabled() { return tx("Vocabulary"); },
  get grammar_enabled() { return tx("Grammar"); },
  get reading_enabled() { return tx("Reading"); },
  get listening_enabled() { return tx("Listening"); },
  get writing_enabled() { return tx("Writing"); },
  get speaking_enabled() { return tx("Speaking"); },
  get homework_enabled() { return tx("Homework"); },
  get quiz_enabled() { return tx("Quiz"); },
  get ai_writing_enabled() { return tx("AI Writing"); },
  get ai_speaking_enabled() { return tx("AI Speaking"); },
  get mock_exams_enabled() { return tx("Mock Exams"); },
  get video_lessons_enabled() { return tx("Video Lessons"); },
  get media_library_enabled() { return tx("Media Library"); },
};

export default function LanguageSettingsPage() {
  const { id } = useParams<{ id: string }>();

  const { data: language } = useQuery({ queryKey: ["language", id], queryFn: () => getLanguage(id) });
  const { data: settings, isLoading } = useQuery({
    queryKey: ["language-settings", id],
    queryFn: () => getLanguageSettings(id),
  });

  return (
    <div>
      <Link
        href="/admin/languages"
        className="mb-4 inline-flex items-center gap-1.5 text-sm text-[var(--admin-text-muted)] hover:text-[var(--admin-text-primary)]"
      >
        <ArrowLeft size={14} />
        {tx("Languages")}
      </Link>

      <AdminPageHeader
        title={tx("Einstellungen — {0}", language?.name ?? "")}
        description={tx("Feature-Toggles für diese Sprache.")}
      />

      {isLoading || !settings ? (
        <p className="text-sm text-[var(--admin-text-muted)]">{tx("Wird geladen...")}</p>
      ) : (
        <LanguageSettingsForm id={id} settings={settings} />
      )}
    </div>
  );
}

// Only mounted once `settings` has loaded, so its editable copy can be
// derived once at mount time (lazy useState initializer) instead of
// synced in afterward via an effect.
function LanguageSettingsForm({ id, settings }: { id: string; settings: LanguageSettings }) {
  const [form, setForm] = useState<LanguageSettings>(settings);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  async function handleSave() {
    setSaving(true);
    setSaved(false);
    try {
      // eslint-disable-next-line @typescript-eslint/no-unused-vars
      const { language_id: _languageId, ...updates } = form;
      const updated = await updateLanguageSettings(id, updates);
      setForm(updated);
      setSaved(true);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div>
      <div className="mb-6 flex justify-end">
        <AdminButton onClick={handleSave} disabled={saving}>
          {saving ? tx("Wird gespeichert...") : saved ? tx("Gespeichert ✓") : tx("Speichern")}
        </AdminButton>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {TOGGLE_GROUPS.map((group) => (
          <AdminCard key={group.title}>
            <h3 className="mb-4 text-sm font-semibold text-[var(--admin-text-primary)]">{group.title}</h3>
            <div className="space-y-3">
              {group.keys.map((key) => (
                <label key={key} className="flex cursor-pointer items-center justify-between">
                  <span className="text-sm text-[var(--admin-text-secondary)]">{LABELS[key]}</span>
                  <AdminCheckbox
                    checked={form[key]}
                    onCheckedChange={(checked) => {
                      setSaved(false);
                      setForm({ ...form, [key]: checked });
                    }}
                  />
                </label>
              ))}
            </div>
          </AdminCard>
        ))}
      </div>
    </div>
  );
}
