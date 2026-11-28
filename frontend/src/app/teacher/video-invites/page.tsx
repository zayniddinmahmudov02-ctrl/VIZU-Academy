"use client";

import { TeacherPageTitle } from "@/components/teacher/teacher-ui";
import InvitationManager from "@/features/video-rooms/components/invitation-manager";
import { useTranslation } from "@/lib/i18n/use-translation";

/** Teacher Panel: "Video darsga taklif qilish" — invitation links of the teacher's own video lessons. */
export default function TeacherVideoInvitesPage() {
  const { t } = useTranslation();
  return (
    <div data-testid="teacher-video-invites">
      <TeacherPageTitle title={t("videoInvite.button")} subtitle={t("videoInvite.pageSubtitle")} />
      <InvitationManager />
    </div>
  );
}
