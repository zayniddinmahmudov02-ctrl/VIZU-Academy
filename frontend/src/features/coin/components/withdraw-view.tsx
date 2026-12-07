"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import CoinNav from "@/features/coin/components/coin-nav";
import { coinMessage, fmt, fmtDate } from "@/features/coin/lib/format";
import {
  addPayoutAccount, cancelWithdrawal, getEligibility, getQuote, getWithdrawals, newKey, requestWithdrawal,
  type Eligibility, type Withdrawal, type WithdrawalQuote,
} from "@/features/coin/services/coin-service";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

const card = "rounded-card bg-surface-card p-5 shadow-[var(--shadow-card)] ring-1 ring-surface-border";
const primary = "rounded-lg bg-accent-blue px-4 py-2 text-sm font-semibold text-white hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50";
const secondary = "rounded-lg px-4 py-2 text-sm font-semibold text-text-secondary ring-1 ring-surface-border hover:bg-surface-hover disabled:opacity-50";
const input = "w-full rounded-lg bg-surface-hover px-3 py-2 text-sm text-text-primary ring-1 ring-surface-border outline-none focus:ring-2 focus:ring-accent-blue";

type Open = Extract<Eligibility, { available: true }>;

function Requests() {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const list = useQuery({ queryKey: ["coin-withdrawals"], queryFn: getWithdrawals });
  const cancel = useMutation({
    mutationFn: (w: Withdrawal) => cancelWithdrawal(w.id),
    onSuccess: () => { for (const k of ["coin-withdrawals", "coin-wallet", "coin-eligibility", "coin-history"]) qc.invalidateQueries({ queryKey: [k] }); },
  });
  if (!list.data || list.data.items.length === 0) return null;
  return (
    <section className={card} data-testid="withdraw-history">
      <h2 className="text-lg font-bold text-text-primary">{t("coin.withdrawHistory")}</h2>
      <ul className="mt-2 divide-y divide-surface-border">
        {list.data.items.map((w) => (
          <li key={w.id} className="py-2.5 text-sm" data-testid="withdraw-row" data-status={w.status}>
            <div className="flex justify-between gap-2"><span className="font-semibold text-text-primary">{fmt(w.vc_gross)} VC → {fmt(w.uzs_net)} {t("coin.uzs")}</span><span className="text-xs font-semibold text-text-secondary">{t(`coin.wd${w.status}`)}</span></div>
            <p className="text-xs text-text-muted">{fmtDate(w.created_at)} · {w.payout_method} {w.payout_account ?? ""}</p>
            {w.status_reason && <p className="text-xs text-text-secondary">{w.status_reason}</p>}
            {["PENDING", "UNDER_REVIEW", "APPROVED"].includes(w.status) && (
              <button type="button" className={cn(secondary, "mt-2")} disabled={cancel.isPending} onClick={() => cancel.mutate(w)}>{t("coin.withdrawCancel")}</button>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}

function Form({ e }: { e: Open }) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [amount, setAmount] = useState("");
  const [method, setMethod] = useState(e.payout_methods[0] ?? "");
  const [accountId, setAccountId] = useState("");
  const [newNumber, setNewNumber] = useState("");
  const [holder, setHolder] = useState("");
  const [terms, setTerms] = useState(false);
  const [quote, setQuote] = useState<WithdrawalQuote | null>(null);
  const [key, setKey] = useState(newKey);
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);
  const vc = Number.parseInt(amount, 10);
  const valid = Number.isInteger(vc) && String(vc) === amount.trim() && vc > 0;
  const accounts = e.payout_accounts.filter((a) => a.method === method);
  const refresh = () => { for (const k of ["coin-withdrawals", "coin-wallet", "coin-eligibility", "coin-history"]) qc.invalidateQueries({ queryKey: [k] }); };

  const quoteMut = useMutation({ mutationFn: () => getQuote(vc), onSuccess: (q) => { setQuote(q); setError(""); }, onError: (err) => { setQuote(null); setError(coinMessage(t, err)); } });
  const addMut = useMutation({
    mutationFn: () => addPayoutAccount(method, newNumber, holder),
    onSuccess: (a) => { setAccountId(a.id); setNewNumber(""); setError(""); refresh(); },
    onError: (err) => setError(coinMessage(t, err)),
  });
  const submit = useMutation({
    mutationFn: () => requestWithdrawal({ vc_amount: vc, payout_method: method, payout_account_id: accountId, idempotency_key: key, accepted_terms: terms }),
    onSuccess: () => { setDone(true); setAmount(""); setQuote(null); setTerms(false); setKey(newKey()); setError(""); refresh(); },
    onError: (err) => setError(coinMessage(t, err)),
  });

  return (
    <section className={card} data-testid="withdraw-form">
      <div className="grid grid-cols-2 gap-3 text-sm">
        <div className="rounded-xl bg-surface-hover p-3"><p className="text-xs text-text-muted">{t("coin.withdrawEligible")}</p><p className="text-lg font-bold text-text-primary" data-testid="withdraw-eligible">{fmt(e.eligible_vc)} VC</p></div>
        <div className="rounded-xl bg-surface-hover p-3"><p className="text-xs text-text-muted">{t("coin.withdrawIneligible")}</p><p className="text-lg font-bold text-text-secondary">{fmt(e.ineligible_vc)} VC</p></div>
      </div>
      <ul className="mt-3 space-y-0.5 text-xs text-text-muted">
        <li>{t("coin.withdrawRate", { rate: e.rate_uzs_per_vc })}</li>
        <li>{t("coin.withdrawLimits", { min: fmt(e.min_vc), max: fmt(e.max_vc) })}</li>
        <li>{t("coin.withdrawRemaining", { day: fmt(e.daily_remaining_vc), month: fmt(e.monthly_remaining_vc) })}</li>
        <li>{t("coin.withdrawFee", { pct: (e.fee_percent_bp / 100).toString(), fixed: fmt(e.fee_fixed_vc) })}</li>
        {e.processing_time && <li>{t("coin.withdrawProcessing", { text: e.processing_time })}</li>}
        {e.kyc_required && e.kyc_status !== "VERIFIED" && <li className="font-semibold text-warning">{t("coin.withdrawKyc", { status: e.kyc_status })}</li>}
      </ul>

      <div className="mt-4 space-y-3">
        <div>
          <label className="mb-1 block text-xs font-medium text-text-secondary" htmlFor="wd-method">{t("coin.withdrawMethod")}</label>
          <select id="wd-method" className={input} value={method} onChange={(ev) => { setMethod(ev.target.value); setAccountId(""); }} data-testid="withdraw-method">
            {e.payout_methods.map((m) => <option key={m} value={m}>{m}</option>)}
          </select>
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium text-text-secondary" htmlFor="wd-account">{t("coin.withdrawAccount")}</label>
          <select id="wd-account" className={input} value={accountId} onChange={(ev) => setAccountId(ev.target.value)} data-testid="withdraw-account">
            <option value="">—</option>
            {accounts.map((a) => <option key={a.id} value={a.id}>{a.account}{a.verified ? "" : ` (${t("coin.withdrawAccountUnverified")})`}</option>)}
          </select>
        </div>
        <details className="rounded-xl bg-surface-hover p-3">
          <summary className="cursor-pointer text-sm font-semibold text-text-primary">{t("coin.withdrawAccountNew")}</summary>
          <div className="mt-2 space-y-2">
            <input className={input} placeholder={t("coin.withdrawAccountNumber")} value={newNumber} onChange={(ev) => setNewNumber(ev.target.value)} maxLength={40} inputMode="numeric" data-testid="withdraw-new-number" />
            <input className={input} placeholder={t("coin.withdrawAccountHolder")} value={holder} onChange={(ev) => setHolder(ev.target.value)} maxLength={120} />
            <button type="button" className={secondary} disabled={newNumber.trim().length < 6 || addMut.isPending} onClick={() => addMut.mutate()}>{t("coin.withdrawAccountAdd")}</button>
          </div>
        </details>
        <div>
          <label className="mb-1 block text-xs font-medium text-text-secondary" htmlFor="wd-amount">{t("coin.withdrawAmount")}</label>
          <input id="wd-amount" className={input} inputMode="numeric" value={amount} onChange={(ev) => { setAmount(ev.target.value); setQuote(null); setDone(false); }} data-testid="withdraw-amount" />
        </div>
        <button type="button" className={secondary} disabled={!valid || quoteMut.isPending} onClick={() => quoteMut.mutate()} data-testid="withdraw-quote">{t("coin.withdrawQuote")}</button>
        {quote && <p className="rounded-xl bg-surface-hover p-3 text-sm font-semibold text-text-primary" data-testid="withdraw-quote-result">{t("coin.withdrawQuoteLine", { fee: fmt(quote.vc_fee), net: fmt(quote.vc_net), uzs: fmt(quote.uzs_net) })}</p>}
        {e.terms && <p className="max-h-32 overflow-y-auto whitespace-pre-line rounded-xl bg-surface-hover p-3 text-xs text-text-secondary">{e.terms}</p>}
        <label className="flex items-start gap-2 text-sm text-text-primary">
          <input type="checkbox" checked={terms} onChange={(ev) => setTerms(ev.target.checked)} className="mt-0.5" data-testid="withdraw-terms" /> {t("coin.withdrawTerms")}
        </label>
        <button type="button" className={primary} disabled={!valid || !quote || !accountId || !terms || submit.isPending} onClick={() => submit.mutate()} data-testid="withdraw-submit">{t("coin.withdrawSubmit")}</button>
        {error && <p className="text-sm font-medium text-danger" role="alert" data-testid="withdraw-error">{error}</p>}
        {done && <p className="text-sm font-semibold text-success" role="status">{t("coin.withdrawSent")}</p>}
      </div>
    </section>
  );
}

/** /wallet/withdraw — while cash-out is closed (the default) the server answers `available: false` and this page shows only the closed notice: no form, nothing to submit. */
export default function WithdrawView() {
  const { t } = useTranslation();
  const eligibility = useQuery({ queryKey: ["coin-eligibility"], queryFn: getEligibility });
  const e = eligibility.data;
  return (
    <div className="mx-auto w-full max-w-3xl space-y-5" data-testid="withdraw-page">
      <CoinNav />
      <h2 className="text-center text-xl font-bold text-text-primary">{t("coin.withdrawTitle")}</h2>
      {eligibility.isLoading && <div className="h-32 animate-pulse rounded-card bg-surface-hover" aria-busy="true" />}
      {eligibility.isError && <p className={cn(card, "text-sm text-danger")}>{t("coin.loadError")}</p>}
      {e && !e.available && (
        <section className={cn(card, "text-center")} data-testid="withdraw-closed">
          <p className="text-lg font-bold text-text-primary">{t("coin.withdrawClosedTitle")}</p>
          <p className="mt-2 text-sm text-text-secondary">{t("coin.withdrawClosedText")}</p>
        </section>
      )}
      {e && e.available && <Form e={e} />}
      <Requests />
    </div>
  );
}
