"use client";

import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";

import { AdminButton, AdminCheckbox, AdminInput, AdminLabel, AdminSelect, AdminTextarea } from "@/components/admin/admin-ui";
import { useErrorText } from "@/features/teacher-market/components/ui";
import { LANGUAGES, LEVELS, WEEKDAYS } from "@/features/teacher-market/types";

import { adminCreate, adminTeacherOptions, adminUpdate } from "../services/online-service";
import type { AdminCourse, AdminCourseInput } from "../types";
import { tx } from "@/lib/i18n/tx";

function initial(course: AdminCourse | null, preset?: AdminCourseInput): AdminCourseInput {
  if (!course) return { title: "", description: "", level: "A1", language: tx("Deutsch"), price: 0, max_students: 30, weekdays: [], teacher_materials_allowed: true, ...preset };
  return {
    teacher_id: course.teacher.id, title: course.title, description: course.description ?? "", level: course.level, language: course.language,
    price: course.price, max_students: course.max_students, start_date: course.start_date, end_date: course.end_date,
    enrollment_deadline: course.enrollment_deadline, duration_weeks: course.duration_weeks, lesson_count: course.lesson_count ?? null,
    lessons_per_week: course.lessons_per_week, lesson_time: course.lesson_time, lesson_minutes: course.lesson_minutes, weekdays: course.weekdays,
    teacher_materials_allowed: course.teacher_materials_allowed,
  };
}

/** Create (draft) or edit an online course. Price 0 = free course; the server validates everything again. */
export default function AdminCourseForm({ course, preset, onSaved }: {
  course: AdminCourse | null; preset?: AdminCourseInput; onSaved: (c: AdminCourse) => void;
}) {
  const errorText = useErrorText();
  const teachers = useQuery({ queryKey: ["admin-online-teachers"], queryFn: adminTeacherOptions });
  const [f, setF] = useState<AdminCourseInput>(() => initial(course, preset));
  const save = useMutation({
    mutationFn: () => {
      const body: AdminCourseInput = { ...f, start_date: f.start_date || null, end_date: f.end_date || null,
        enrollment_deadline: f.enrollment_deadline || null, lesson_time: f.lesson_time || null };
      return course ? adminUpdate(course.id, body) : adminCreate(body);
    },
    onSuccess: onSaved,
  });
  const num = (k: keyof AdminCourseInput) => (e: React.ChangeEvent<HTMLInputElement>) => setF({ ...f, [k]: e.target.value === "" ? null : Number(e.target.value) });
  const str = (k: keyof AdminCourseInput) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value });
  const numberField = (k: "duration_weeks" | "lesson_count" | "lessons_per_week" | "lesson_minutes" | "max_students", label: string, min: number, max: number) => (
    <div><AdminLabel htmlFor={`oc-${k}`}>{label}</AdminLabel>
      <AdminInput id={`oc-${k}`} type="number" min={min} max={max} value={f[k] ?? ""} onChange={num(k)} data-testid={`oc-${k}`} /></div>
  );

  return (
    <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); save.mutate(); }} data-testid="admin-course-form">
      <div className="grid gap-3 sm:grid-cols-2">
        <div><AdminLabel htmlFor="oc-title">{tx("Kursname")}</AdminLabel>
          <AdminInput id="oc-title" value={f.title ?? ""} onChange={str("title")} required minLength={3} maxLength={200} data-testid="oc-title" /></div>
        <div><AdminLabel htmlFor="oc-teacher">{tx("Lehrkraft")}</AdminLabel>
          <AdminSelect id="oc-teacher" value={f.teacher_id ?? ""} onChange={str("teacher_id")} required data-testid="oc-teacher">
            <option value="" disabled>{teachers.isLoading ? "…" : tx("Bitte wählen")}</option>
            {teachers.data?.map((x) => <option key={x.id} value={x.id}>{x.name}{x.listed ? "" : " " + tx("(Profil nicht sichtbar)")}</option>)}
          </AdminSelect></div>
      </div>
      <div><AdminLabel htmlFor="oc-description">{tx("Beschreibung")}</AdminLabel>
        <AdminTextarea id="oc-description" rows={4} maxLength={6000} value={f.description ?? ""} onChange={str("description")} data-testid="oc-description" /></div>
      <div className="grid gap-3 sm:grid-cols-4">
        <div><AdminLabel htmlFor="oc-level">{tx("Niveau")}</AdminLabel>
          <AdminSelect id="oc-level" value={f.level} onChange={str("level")} data-testid="oc-level">{LEVELS.map((l) => <option key={l}>{l}</option>)}</AdminSelect></div>
        <div><AdminLabel htmlFor="oc-language">{tx("Unterrichtssprache")}</AdminLabel>
          <AdminSelect id="oc-language" value={f.language} onChange={str("language")}>{LANGUAGES.map((l) => <option key={l}>{l}</option>)}</AdminSelect></div>
        <div><AdminLabel htmlFor="oc-price">{tx("Preis (so'm, 0 = kostenlos)")}</AdminLabel>
          <AdminInput id="oc-price" type="number" min={0} step={1000} required value={f.price ?? 0} onChange={num("price")} data-testid="oc-price" /></div>
        {numberField("max_students", tx("Max. Plätze"), 1, 500)}
      </div>
      <div className="grid gap-3 sm:grid-cols-4">
        {numberField("duration_weeks", tx("Dauer (Wochen)"), 1, 104)}
        {numberField("lesson_count", tx("Anzahl Lektionen"), 1, 500)}
        {numberField("lessons_per_week", tx("Lektionen pro Woche"), 1, 14)}
        {numberField("lesson_minutes", tx("Minuten pro Lektion"), 15, 300)}
      </div>
      <div className="grid gap-3 sm:grid-cols-4">
        <div><AdminLabel htmlFor="oc-start">{tx("Beginn")}</AdminLabel><AdminInput id="oc-start" type="date" value={f.start_date ?? ""} onChange={str("start_date")} data-testid="oc-start" /></div>
        <div><AdminLabel htmlFor="oc-end">{tx("Ende")}</AdminLabel><AdminInput id="oc-end" type="date" value={f.end_date ?? ""} onChange={str("end_date")} /></div>
        <div><AdminLabel htmlFor="oc-deadline">{tx("Anmeldefrist")}</AdminLabel><AdminInput id="oc-deadline" type="date" value={f.enrollment_deadline ?? ""} onChange={str("enrollment_deadline")} /></div>
        <div><AdminLabel htmlFor="oc-time">{tx("Uhrzeit (Taschkent)")}</AdminLabel><AdminInput id="oc-time" type="time" value={f.lesson_time ?? ""} onChange={str("lesson_time")} /></div>
      </div>
      <div><p className="mb-1.5 text-sm font-medium text-[var(--admin-text-primary)]">{tx("Unterrichtstage")}</p>
        <div className="flex flex-wrap gap-1.5">
          {WEEKDAYS.map((d) => {
            const on = (f.weekdays ?? []).includes(d);
            return <AdminButton key={d} type="button" size="sm" variant={on ? "primary" : "secondary"} aria-pressed={on}
                                onClick={() => setF({ ...f, weekdays: on ? (f.weekdays ?? []).filter((x) => x !== d) : [...(f.weekdays ?? []), d] })}>{d}</AdminButton>;
          })}
        </div></div>
      <label className="flex items-center gap-2 text-sm text-[var(--admin-text-primary)]">
        <AdminCheckbox checked={f.teacher_materials_allowed ?? true} onCheckedChange={(v) => setF({ ...f, teacher_materials_allowed: v })} aria-label={tx("Lehrkraft darf Materialien verwalten")} />
        {tx("Lehrkraft darf die Kursmaterialien verwalten")}
      </label>
      {save.isError && <p className="text-sm text-[var(--admin-danger)]" role="alert">{errorText(save.error)}</p>}
      <AdminButton type="submit" disabled={save.isPending} data-testid="oc-save">{course ? tx("Änderungen speichern") : tx("Als Entwurf anlegen")}</AdminButton>
    </form>
  );
}
