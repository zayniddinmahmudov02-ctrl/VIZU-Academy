"use client";

import { Suspense } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft } from "lucide-react";

import { AdminPageHeader } from "@/components/admin/admin-ui";
import ZertifikateClient from "@/features/admin/components/certificates/zertifikate-client";
import { tx } from "@/lib/i18n/tx";

/** One student's certificates — course certificates and VIZU-Multilevel — from the unified view. */
export default function UserCertificateProfilePage() {
  const { userId } = useParams<{ userId: string }>();

  return (
    <div>
      <Link
        href="/admin/certificates"
        className="mb-4 inline-flex items-center gap-1.5 text-sm text-[var(--admin-text-muted)] hover:text-[var(--admin-text-primary)]"
      >
        <ArrowLeft size={14} />
        {tx("Zertifikate")}
      </Link>

      <AdminPageHeader title={tx("Zertifikatsprofil")} description={tx("Alle Zertifikate dieses Lernenden.")} />

      <Suspense fallback={<p className="py-10 text-center text-sm text-[var(--admin-text-muted)]">{tx("Lädt …")}</p>}>
        <ZertifikateClient userId={userId} />
      </Suspense>
    </div>
  );
}
