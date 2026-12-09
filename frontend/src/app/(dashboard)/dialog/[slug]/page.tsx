import DialogRoom from "@/features/dialog/components/dialog-room";

export default async function DialogRoomPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  return <DialogRoom slug={slug} />;
}
