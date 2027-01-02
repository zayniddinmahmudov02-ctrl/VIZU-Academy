"use client";

import {
  BookOpen,
  Brain,
  Clock,
  CreditCard,
  Crown,
  FileText,
  FolderOpen,
  Gauge,
  Globe,
  Headphones,
  HelpCircle,
  Layers3,
  Mic,
  PenLine,
  RotateCcw,
  Sparkles,
  SpellCheck,
  Video,
  Wallet,
  type LucideIcon,
} from "lucide-react";

import { AdminCard } from "@/components/admin/admin-ui";
import type { AIStats, ContentCounts, PaymentsSummary } from "@/features/admin/types/enterprise-dashboard.types";
import { tx } from "@/lib/i18n/tx";

function formatCurrency(value: number): string {
  return `${value.toLocaleString("de-DE")} UZS`;
}

function StatTile({
  icon: Icon,
  label,
  value,
}: {
  icon: LucideIcon;
  label: string;
  value: string | number;
}) {
  return (
    <div className="flex items-center gap-3 rounded-lg bg-white/[0.02] p-3">
      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-[var(--admin-primary)]/15 text-[var(--admin-primary)]">
        <Icon size={16} />
      </div>
      <div className="min-w-0">
        <p className="truncate text-sm font-bold text-[var(--admin-text-primary)]">{value}</p>
        <p className="truncate text-[10px] uppercase tracking-wide text-[var(--admin-text-muted)]">{label}</p>
      </div>
    </div>
  );
}

export function OperationsSkeleton() {
  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
      {[0, 1, 2].map((i) => (
        <AdminCard key={i} className="h-[220px] animate-pulse">
          <div className="h-3 w-24 rounded bg-white/5" />
          <div className="mt-6 grid grid-cols-2 gap-2">
            {[0, 1, 2, 3].map((j) => (
              <div key={j} className="h-12 rounded-lg bg-white/5" />
            ))}
          </div>
        </AdminCard>
      ))}
    </div>
  );
}

function PaymentsPanel({ payments }: { payments: PaymentsSummary }) {
  return (
    <AdminCard>
      <h3 className="mb-4 text-sm font-semibold text-[var(--admin-text-primary)]">{tx("Payments")}</h3>
      <div className="grid grid-cols-2 gap-2">
        <StatTile icon={Wallet} label={tx("Today")} value={formatCurrency(payments.today_revenue)} />
        <StatTile icon={Wallet} label={tx("This Week")} value={formatCurrency(payments.week_revenue)} />
        <StatTile icon={Wallet} label={tx("This Month")} value={formatCurrency(payments.month_revenue)} />
        <StatTile icon={Clock} label={tx("Pending")} value={payments.pending_payments} />
        <StatTile icon={RotateCcw} label={tx("Refunds")} value={payments.refunds} />
        <StatTile icon={Crown} label={tx("Premium Sales")} value={payments.premium_sales} />
      </div>
    </AdminCard>
  );
}

const CONTENT_DEFS: { key: keyof ContentCounts; label: string; icon: LucideIcon }[] = [
  { key: "languages", get label() { return tx("Languages"); }, icon: Globe },
  { key: "levels", get label() { return tx("Levels"); }, icon: Gauge },
  { key: "modules", get label() { return tx("Modules"); }, icon: Layers3 },
  { key: "lessons", get label() { return tx("Lessons"); }, icon: BookOpen },
  { key: "videos", get label() { return tx("Videos"); }, icon: Video },
  { key: "vocabulary", get label() { return tx("Vocabulary"); }, icon: SpellCheck },
  { key: "grammar", get label() { return tx("Grammar"); }, icon: FileText },
  { key: "reading", get label() { return tx("Reading"); }, icon: BookOpen },
  { key: "listening", get label() { return tx("Listening"); }, icon: Headphones },
  { key: "writing", get label() { return tx("Writing"); }, icon: PenLine },
  { key: "speaking", get label() { return tx("Speaking"); }, icon: Mic },
  { key: "homework", get label() { return tx("Homework"); }, icon: FolderOpen },
  { key: "quiz", get label() { return tx("Quiz"); }, icon: HelpCircle },
  { key: "mock_tests", get label() { return tx("Mock Tests"); }, icon: CreditCard },
];

function ContentPanel({ content }: { content: ContentCounts }) {
  return (
    <AdminCard>
      <h3 className="mb-4 text-sm font-semibold text-[var(--admin-text-primary)]">{tx("Content")}</h3>
      <div className="grid grid-cols-2 gap-2">
        {CONTENT_DEFS.map((def) => (
          <StatTile key={def.key} icon={def.icon} label={def.label} value={content[def.key]} />
        ))}
      </div>
    </AdminCard>
  );
}

function AiPanel({ ai }: { ai: AIStats }) {
  return (
    <AdminCard>
      <h3 className="mb-4 text-sm font-semibold text-[var(--admin-text-primary)]">AI</h3>
      <div className="grid grid-cols-2 gap-2">
        <StatTile icon={PenLine} label={tx("Writing Checked Today")} value={ai.writing_checked_today} />
        <StatTile icon={Mic} label={tx("Speaking Checked Today")} value={ai.speaking_checked_today} />
        <StatTile icon={Clock} label={tx("Pending AI Reviews")} value={ai.pending_ai_reviews} />
        <StatTile
          icon={Sparkles}
          label={tx("Average AI Score")}
          value={ai.average_ai_score !== null ? `${ai.average_ai_score}%` : "—"}
        />
      </div>
      {ai.pending_ai_reviews === 0 && ai.writing_checked_today === 0 && ai.speaking_checked_today === 0 && (
        <p className="mt-3 flex items-center gap-1.5 text-xs text-[var(--admin-text-muted)]">
          <Brain size={13} />
          {tx("Noch keine KI-Bewertungen durchgeführt.")}
        </p>
      )}
    </AdminCard>
  );
}

export default function DashboardOperations({
  payments,
  content,
  ai,
}: {
  payments: PaymentsSummary | null;
  content: ContentCounts;
  ai: AIStats;
}) {
  return (
    <div className={`grid grid-cols-1 gap-6 ${payments ? "lg:grid-cols-3" : "lg:grid-cols-2"}`}>
      {payments && <PaymentsPanel payments={payments} />}
      <ContentPanel content={content} />
      <AiPanel ai={ai} />
    </div>
  );
}
