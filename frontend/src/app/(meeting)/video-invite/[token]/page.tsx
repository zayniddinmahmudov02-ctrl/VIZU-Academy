"use client";

import InvitationLanding from "@/features/video-rooms/components/invitation-landing";
import { useParams } from "next/navigation";

/** The shareable invitation link. The (meeting) layout sends a signed-out visitor to /login?next=<this page> first. */
export default function VideoInvitePage() {
  const { token } = useParams<{ token: string }>();
  return <InvitationLanding token={token} />;
}
