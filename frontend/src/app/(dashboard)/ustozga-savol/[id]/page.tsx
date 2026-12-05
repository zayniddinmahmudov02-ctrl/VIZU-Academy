import QuestionThread from "@/features/teacher-questions/components/question-thread";

export default async function UstozgaSavolDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <QuestionThread id={id} />;
}
