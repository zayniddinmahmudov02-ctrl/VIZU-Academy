"use client";

import { useState } from "react";

import { AdminPageHeader } from "@/components/admin/admin-ui";
import { DashboardTab, PackagesTab, PurchasesTab, ShopTab, TransactionsTab, WalletsTab } from "./tabs-money";
import { AuditTab, ConfigTab, ReconciliationTab, ReportsTab, RiskTab, RulesTab, WithdrawalsTab } from "./tabs-ops";
import { tx } from "@/lib/i18n/tx";

const TABS = [
  { id: "dashboard", get label() { return tx("Übersicht"); }, view: DashboardTab },
  { id: "wallets", get label() { return tx("Wallets"); }, view: WalletsTab },
  { id: "transactions", get label() { return tx("Transaktionen"); }, view: TransactionsTab },
  { id: "rules", get label() { return tx("Belohnungen"); }, view: RulesTab },
  { id: "packages", get label() { return tx("VC-Pakete"); }, view: PackagesTab },
  { id: "purchases", get label() { return tx("Zahlungen"); }, view: PurchasesTab },
  { id: "shop", get label() { return tx("Shop"); }, view: ShopTab },
  { id: "withdrawals", get label() { return tx("Auszahlungen"); }, view: WithdrawalsTab },
  { id: "config", get label() { return tx("Cash-out-Konfiguration"); }, view: ConfigTab },
  { id: "risk", get label() { return tx("Betrugssignale"); }, view: RiskTab },
  { id: "reconciliation", get label() { return tx("Abstimmung"); }, view: ReconciliationTab },
  { id: "reports", get label() { return tx("Berichte"); }, view: ReportsTab },
  { id: "audit", get label() { return tx("Audit-Log"); }, view: AuditTab },
] as const;

/** VIZU Economy: wallet, ledger, rewards, packages, shop, cash-out (closed by default) and its controls. Every rule is enforced by the server; this page only shows and sends. */
export default function EconomyAdmin() {
  const [tab, setTab] = useState<(typeof TABS)[number]["id"]>("dashboard");
  const Active = TABS.find((t) => t.id === tab)?.view ?? DashboardTab;
  return (
    <div className="min-w-0" data-testid="eco-admin">
      <AdminPageHeader title={tx("VIZU Economy")} description={tx("VIZU Coin: Wallets, Hauptbuch, Belohnungen, Käufe, Shop und Cash-out-Steuerung. Cash-out ist standardmäßig gesperrt.")} />
      <div role="tablist" aria-label={tx("VIZU Economy")} className="mb-5 flex gap-1.5 overflow-x-auto pb-1">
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
