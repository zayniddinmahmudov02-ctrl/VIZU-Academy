import { StaffQuestionDetail } from "@/features/teacher-questions/components/staff-questions";

export default async function TeacherQuestionPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <StaffQuestionDetail id={id} />;
}
