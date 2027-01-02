import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";

import { coinMessage } from "@/features/coin/lib/format";
import { buyProduct, newKey, type ShopProduct } from "@/features/coin/services/coin-service";
import { useTranslation } from "@/lib/i18n/use-translation";

export const WALLET_KEYS = ["coin-shop", "coin-wallet", "coin-inventory", "coin-shop-orders", "coin-history", "coin-equipped", "coin-vc-courses", "coin-promo-codes"];

/** Buying one Shop product: ask for confirmation, then send it with a key that stays the same for this intention. */
export function useProductPurchase(p: ShopProduct, onBought: (name: string) => void) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [confirming, setConfirming] = useState(false);
  const [key, setKey] = useState(newKey); // one key per purchase intention: a retry of the SAME click can never charge twice
  const [error, setError] = useState("");
  const buy = useMutation({
    mutationFn: () => buyProduct(p.id, key),
    onSuccess: () => {
      setConfirming(false); setError(""); setKey(newKey());
      for (const k of WALLET_KEYS) qc.invalidateQueries({ queryKey: [k] });
      onBought(p.name);
    },
    onError: (e) => { setError(coinMessage(t, e)); setConfirming(false); },
  });
  return { confirming, setConfirming, error, buy };
}
