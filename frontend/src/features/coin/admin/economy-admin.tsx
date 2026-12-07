"use client";

import { useState } from "react";

import { AdminPageHeader } from "@/components/admin/admin-ui";
import { DashboardTab, PackagesTab, PurchasesTab, ShopTab, TransactionsTab, WalletsTab } from "./tabs-money";
import { AuditTab, ConfigTab, ReconciliationTab, ReportsTab, RiskTab, RulesTab, WithdrawalsTab } from "./tabs-ops";

const TABS = [
  { id: "dashboard", label: "Übersicht", view: DashboardTab },
  { id: "wallets", label: "Wallets", view: WalletsTab },
  { id: "transactions", label: "Transaktionen", view: TransactionsTab },
  { id: "rules", label: "Belohnungen", view: RulesTab },
  { id: "packages", label: "VC-Pakete", view: PackagesTab },
  { id: "purchases", label: "Zahlungen", view: PurchasesTab },
  { id: "shop", label: "Shop", view: ShopTab },
  { id: "withdrawals", label: "Auszahlungen", view: WithdrawalsTab },
  { id: "config", label: "Cash-out-Konfiguration", view: ConfigTab },
  { id: "risk", label: "Betrugssignale", view: RiskTab },
  { id: "reconciliation", label: "Abstimmung", view: ReconciliationTab },
  { id: "reports", label: "Berichte", view: ReportsTab },
  { id: "audit", label: "Audit-Log", view: AuditTab },
] as const;

/** VIZU Economy: wallet, ledger, rewards, packages, shop, cash-out (closed by default) and its controls. Every rule is enforced by the server; this page only shows and sends. */
export default function EconomyAdmin() {
  const [tab, setTab] = useState<(typeof TABS)[number]["id"]>("dashboard");
  const Active = TABS.find((t) => t.id === tab)?.view ?? DashboardTab;
  return (
    <div className="min-w-0" data-testid="eco-admin">
      <AdminPageHeader title="VIZU Economy" description="VIZU Coin: Wallets, Hauptbuch, Belohnungen, Käufe, Shop und Cash-out-Steuerung. Cash-out ist standardmäßig gesperrt." />
      <div role="tablist" aria-label="VIZU Economy" className="mb-5 flex gap-1.5 overflow-x-auto pb-1">
        {TABS.map((t) => (
          <button
            key={t.id}
            role="tab"
            type="button"
            aria-selected={tab === t.id}
            data-testid={`eco-tab-${t.id}`}
            onClick={() => setTab(t.id)}
            className={`shrink-0 rounded-lg px-3 py-1.5 text-sm font-semibold transition ${
              tab === t.id ? "bg-[var(--admin-primary)] text-white" : "bg-[var(--admin-card)] text-[var(--admin-text-secondary)] ring-1 ring-[var(--admin-border)] hover:text-[var(--admin-text-primary)]"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>
      <Active />
    </div>
  );
}
