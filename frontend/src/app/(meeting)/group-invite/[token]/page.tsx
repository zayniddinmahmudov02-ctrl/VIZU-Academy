"use client";

import GroupInviteLanding from "@/features/groups/components/group-invite-landing";
import { useParams } from "next/navigation";

/** A group's invite link. The (meeting) layout sends a signed-out visitor to /login?next=<this page> first. */
export default function GroupInvitePage() {
  const { token } = useParams<{ token: string }>();
  return <GroupInviteLanding token={token} />;
}
