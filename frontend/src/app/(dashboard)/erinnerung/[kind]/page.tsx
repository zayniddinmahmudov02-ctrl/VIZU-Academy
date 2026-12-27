import ReminderTarget from "./reminder-target";

export const dynamic = "force-dynamic";

/** Where a tapped study reminder lands: the address is fixed in the notification, the real page is decided now. */
export default async function ReminderTargetPage({ params }: { params: Promise<{ kind: string }> }) {
  const { kind } = await params;
  return <ReminderTarget kind={kind} />;
}
