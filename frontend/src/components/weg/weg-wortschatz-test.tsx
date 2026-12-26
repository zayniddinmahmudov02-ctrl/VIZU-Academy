"use client";

import { useState } from "react";
import { Check } from "lucide-react";

import { exercisesKey } from "@/components/lesson-player/skill-test/exercise-sets";
import SkillTest from "@/components/lesson-player/skill-test/skill-test";
import { reviewExercise, startExercise, submitExercise, type ExerciseSet } from "@/features/lessons/services/lesson-skills-service";
import { lmsKeys } from "@/features/lms/hooks/use-lms";
import { useTranslation } from "@/lib/i18n/use-translation";

/** The "Wortschatz-Test" sheet of a lesson: the lesson's Wortschatz exercise sets on a background in the level colour (`--lv`), one at a time.
 * Every set stays mounted, so a half-filled test keeps its answers while the student looks at another one. Graded on the server. */
export default function WegWortschatzTest({ lessonId, sets }: { lessonId: string; sets: ExerciseSet[] }) {
  const { t } = useTranslation();
  const [active, setActive] = useState(0);
  const done = sets.filter((s) => s.summary.best_score !== null).length;
  const invalidate = [exercisesKey(lessonId, "wortschatz"), [...lmsKeys.lesson(lessonId)], ["lesson-skill-results", lessonId], ["section-gate", lessonId]];

  return (
    <div className="rounded-2xl p-3 sm:p-5" style={{ background: "linear-gradient(165deg, var(--lv), color-mix(in srgb, var(--lv) 70%, #000))" }} data-testid="weg-wtest">
      <p className="text-sm font-semibold text-white" data-testid="weg-wtest-progress">{t("weg.wtestProgress", { done, total: sets.length })}</p>
      <div className="mt-2 flex flex-wrap gap-2" role="tablist">
        {sets.map((set, i) => (
          <button key={set.id} type="button" role="tab" aria-selected={i === active} onClick={() => setActive(i)} data-testid="weg-wtest-set"
                  className={`inline-flex min-h-10 items-center gap-1.5 rounded-xl px-3 py-2 text-[13px] font-semibold ${i === active ? "bg-white text-[var(--lv)]" : "bg-white/15 text-white ring-1 ring-inset ring-white/40"}`}>
            {set.summary.best_score !== null && <Check size={13} aria-hidden />}
            {set.title.replace("Wortschatz-Test: ", "")}
            {set.summary.best_score !== null && <span className="tabular-nums opacity-80">{set.summary.best_score}%</span>}
          </button>
        ))}
      </div>
      {sets.map((set, i) => (
        <section key={set.id} className={i === active ? "mt-4 space-y-3" : "hidden"} data-testid="exercise-set">
          {set.instruction && <p className="text-sm font-medium text-white">{set.instruction}</p>}
          <SkillTest
            testId="exercise-wortschatz"
            sections={[{ id: set.id, questions: set.questions }]}
            summary={set.summary}
            attempts={set.attempts}
            start={() => startExercise(lessonId, "wortschatz", set.id)}
            submit={(attemptId, answers) => submitExercise(lessonId, "wortschatz", set.id, attemptId, answers)}
            review={(attemptId) => reviewExercise(lessonId, "wortschatz", set.id, attemptId)}
            invalidate={invalidate}
          />
        </section>
      ))}
    </div>
  );
}
