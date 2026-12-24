import WegLessonClient from "./weg-lesson-client";

export const dynamic = "force-dynamic";

interface Props {
  params: Promise<{ lessonId: string }>;
}

export default async function WegLessonPage({ params }: Props) {
  const { lessonId } = await params;
  return <WegLessonClient lessonId={lessonId} />;
}
