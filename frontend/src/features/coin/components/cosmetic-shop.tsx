"use client";

import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { CosmeticPreview } from "@/features/coin/components/cosmetics";
import { accentColor, COSMETIC_CATEGORIES } from "@/features/coin/lib/cosmetics";
import { fmt } from "@/features/coin/lib/format";
import { useProductPurchase } from "@/features/coin/lib/use-product-purchase";
import { getInventory, getShop, setEquipped, type ShopProduct } from "@/features/coin/services/coin-service";
import { useTranslation } from "@/lib/i18n/use-translation";

/* The cards are WHITE in both themes (owner 2027-01-02), so every colour here is fixed instead of a theme token. */
const primary = "w-full rounded-lg bg-accent-blue px-3 py-2 text-sm font-semibold text-white hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50";
const secondary = "w-full rounded-lg px-3 py-2 text-sm font-semibold text-slate-700 ring-1 ring-slate-300 hover:bg-slate-50 disabled:opacity-50";

function CosmeticCard({ p, balance, equipped, onBought }: { p: ShopProduct; balance: number; equipped: boolean; onBought: (name: string) => void }) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const { confirming, setConfirming, error, buy } = useProductPurchase(p, onBought);
  const equip = useMutation({
    mutationFn: (on: boolean) => setEquipped(p.id, on),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["coin-inventory"] }); qc.invalidateQueries({ queryKey: ["coin-equipped"] }); },
  });
  const owned = p.owned > 0;
  const missing = Math.max(0, p.price_vc - balance);
  return (
    <li className="flex min-w-0 flex-col rounded-xl bg-white p-3 shadow-sm ring-1 ring-slate-200" data-testid="cosmetic-card" data-category={p.category} data-owned={owned ? "1" : "0"} data-equipped={equipped ? "1" : "0"}>
      <p className="text-base font-extrabold leading-tight" style={{ color: accentColor(p.style) ?? "#0f172a" }} data-testid="cosmetic-label">{t(`coin.cosmetic_${p.category}`)}</p>
      <p className="mb-2 text-xs font-medium text-slate-500">{p.name.split(": ").pop()}</p>
      <CosmeticPreview category={p.category} style={p.style} />
      <p className="mt-2 text-lg font-extrabold text-slate-900">{fmt(p.price_vc)} <span className="text-sm text-accent-gold">VC</span></p>
      <p className="text-xs text-slate-500">{t("coin.inUzs", { uzs: fmt(p.price_uzs) })}</p>
      {!owned && missing > 0 && (
        <p className="mt-1 text-xs font-medium text-red-600" data-testid="shop-insufficient">
          {t("coin.shopNeedMore", { n: fmt(missing) })} · <Link href="/wallet?tab=how" className="underline">{t("coin.shopHowLink")}</Link>
        </p>
      )}
      <div className="mt-2 flex-1" />
      {owned ? (
        <button type="button" className={equipped ? secondary : primary} disabled={equip.isPending} onClick={() => equip.mutate(!equipped)} data-testid="cosmetic-equip">{equipped ? t("coin.unequip") : t("coin.equip")}</button>
      ) : !confirming ? (
        <button type="button" className={primary} disabled={p.sold_out || missing > 0 || buy.isPending} onClick={() => setConfirming(true)} data-testid="cosmetic-buy">{p.sold_out ? t("coin.soldOut") : t("coin.buy")}</button>
      ) : (
        <div className="space-y-2" data-testid="cosmetic-confirm">
          <p className="text-sm text-slate-800">{t("coin.confirmBuy", { name: p.name, price: fmt(p.price_vc) })}</p>
          <button type="button" className={primary} disabled={buy.isPending} onClick={() => buy.mutate()} data-testid="cosmetic-confirm-yes">{t("coin.confirm")}</button>
          <button type="button" className={secondary} disabled={buy.isPending} onClick={() => setConfirming(false)}>{t("coin.cancel")}</button>
        </div>
      )}
      {error && <p className="mt-2 text-xs font-medium text-red-600" role="alert" data-testid="shop-error">{error}</p>}
    </li>
  );
}

/** Avatar frames, profile background effects and menu backgrounds: buy with VC, then switch on / off right on the card. Hidden while the Shop sells none. */
export default function CosmeticShop({ balance, onBought }: { balance: number; onBought: (name: string) => void }) {
  const { t } = useTranslation();
  const shop = useQuery({ queryKey: ["coin-shop", ""], queryFn: () => getShop(), retry: false });
  const inventory = useQuery({ queryKey: ["coin-inventory"], queryFn: getInventory, retry: false });
  const items = shop.data?.items ?? [];
  const equipped = new Set((inventory.data?.items ?? []).filter((i) => i.equipped).map((i) => i.product_id));
  const groups = COSMETIC_CATEGORIES.map((category) => ({ category, list: items.filter((p) => p.category === category) })).filter((g) => g.list.length > 0);
  if (groups.length === 0) return null;
  return (
    <section className="space-y-4 rounded-card bg-white p-3 shadow-[var(--shadow-card)] ring-1 ring-slate-200 sm:p-5" data-testid="cosmetic-shop">
      {groups.map(({ category, list }) => (
        <div key={category} data-testid={`cosmetic-group-${category}`}>
          <h2 className="mb-2 text-lg font-bold text-slate-900">{t(`coin.cosmeticGroup_${category}`)}</h2>
          <ul className="grid grid-cols-2 gap-2 sm:gap-3 lg:grid-cols-4">
            {list.map((p) => <CosmeticCard key={p.id} p={p} balance={balance} equipped={equipped.has(p.id)} onBought={onBought} />)}
          </ul>
        </div>
      ))}
    </section>
  );
}
