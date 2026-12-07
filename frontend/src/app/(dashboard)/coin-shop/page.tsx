import { redirect } from "next/navigation";

/** The Coin Shop is the "Shop" tab of the wallet since 2026-12-07; old links and bookmarks land there. */
export default function CoinShopPage() {
  redirect("/wallet?tab=shop");
}
