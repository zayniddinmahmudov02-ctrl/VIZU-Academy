# VIZU – Google Play payment compliance review

Status 2026-12-10. **This is a technical and policy review, not legal advice, and not a Google decision.** Sources: Google Play
Payments policy (support.google.com/googleplay/android-developer/answer/9858738 and the Play Billing overview 10281818), the
Android Developers Blog post of 2026-06-24 on expanded billing choice (only its opening was read), Play Help "Supported locations
for merchant registration". Everything marked **verify** must be confirmed in the Play Console / with Google Play support
before the first submission. Nothing in the production payment system was changed.

## 1. The rule that matters

Apps distributed on Google Play that require or accept payment for access to in-app features, services or **digital content or
goods** (the policy names virtual currencies, add-on items, subscriptions, cloud software) must use Google Play's billing system
for those transactions, unless an exception applies. Apps may not lead users to a payment method other than Play Billing,
except inside a Play programme for eligible countries (alternative billing / external offers; e.g. EEA, UK and a few other
regions). Exceptions: physical goods and services, and digital goods that can only be consumed **outside** the Play app.
Website checkout is **not** automatically exempt: what counts is whether the purchased digital content is consumed in the app,
and whether the app itself sells or steers to payment.

Uzbekistan: the Play Help tables list it as supported for developer **and merchant** registration, and for buyers (USD default
currency, wire-transfer payouts) — **verify** in the Console. So Play Billing is technically available for this developer; no
"no merchant account" argument exists.
No Play programme for Uzbekistan was found (the programmes found cover EEA / UK / some other regions) — **verify** the
"alternative billing / external offers" eligibility list in the Console.

## 2. VIZU payment inventory (from the code)

All payments are **manual** (`services/vizu_pay`): the student pays outside the app (bank / card transfer to the academy),
enters a reference or uploads a receipt, staff approve, the entitlement is granted. No payment SDK, no card form, no
in-app processor. VC cash-out is closed. Prices come only from `services/vizu_pay/offers.py` / packages tables.

| Product | Consumed where | Play Billing needed in a Play build? | Notes |
|---|---|---|---|
| Video course packages A1–C1 (access days) | in the app / site | **Yes (in scope)** | Digital educational content. |
| Online courses (`online-kurse`) | live or recorded classes through the site | **Likely** (digital service accessed in the app); if only a booking of live teaching outside the app, could be a service exception — **verify** | Review per product. |
| Books / library / Musik / Movies (Medien) | in the app | **Yes if sold**; free items no | Check which items are paid. |
| Mock tests: Multilevel, Vorbereitung, Goethe | in the app | **Yes (in scope)** | Digital content / feature unlock. |
| VIZU Coin packages (purchased VC) | in the app (Coin Shop, wallet discount) | **Yes, explicitly** (virtual currency) | VC may only be spent inside this app. |
| Wallet / VC part payment (max 50 %) | in the app | follows the order it discounts | VC earned by activity is not a purchase. |
| Coin Shop products | depends on the product | **Digital: yes. Physical goods or services: no** | Catalogue must be classified item by item. |
| Promo codes | n/a | no payment itself | A promo that unlocks paid content is fine; a code sold for money is a purchase. |
| Manual receipt / "pay to this card" instructions, price lists linking to the bank flow | in the app | **Not allowed in a Play build without a programme** (steering to another payment method) | The main exposure. |
| VC cash-out | in the app | not enabled | Must stay closed in the Play build (financial-service / payout rules — separate review before ever opening it). |
| Teacher-led group classroom, free content | n/a | no | |

## 3. Options

| Option | What it means | Effort / risk |
|---|---|---|
| **P1 – Consumption-only Play app (recommended first release)** | In the Play build, hide prices, "buy", VC packages, receipt upload and any text telling the student to pay elsewhere. Students who bought on the website log in and use their entitlement. The website stays the place to buy. Keep the APK download as the full-feature channel. | Small web change (gated by the `VIZU-Play` user-agent marker the Play build already sets). Still **verify** that Play accepts access to content bought elsewhere without any steering — plain mention of purchasing in the app is the thing to avoid. Students on Play cannot buy in the app (less convenience). |
| P2 – Play Billing for digital products | Server-side product catalogue in Play Console, purchase verification with the Play Developer API (new endpoints, tables, price handling in USD / local), acknowledge / consume, refunds, tax, service fee. Manual flow stays for web / APK. | Large: production backend + DB migration + Play Console products; changes the payment system → needs explicit owner approval and a separate project. Two systems must grant the same entitlements. |
| P3 – Alternative billing / external offers | Only inside a Play programme for an eligible country. Uzbekistan was not found in the lists. | Not available unless Play confirms eligibility. |
| P4 – Distribute outside Play only | Keep the APK on the site; no Play listing. | No Play review, but also no Play reach. |

**Not allowed / not proposed:** hiding the checkout only from the reviewer, cloaking by user agent for reviewers, disguising
the manual payment as something else, or any other bypass. The `VIZU-Play` marker must hide checkout for **every** user of the
Play build, not for some.

## 4. Required changes for P1 (not done, needs owner approval; website change = web deploy)

1. Frontend: when `isPlayStoreApp()` (`features/mobile-app/utils/native.ts`, added 2026-12-10), hide purchase entry points:
   `/purchases`, `/vizu-pay`, `/angebote`, `/coin-shop` buy buttons, VC package purchase, receipt upload, payment
   instructions, price lists in course cards, promo purchase text. Entitlements, wallet balance of earned VC and access to
   already bought content stay.
2. Backend: no change needed for P1 (server still protects every purchase endpoint by role / auth; the UI gate is not the security).
3. Texts: store listing and app text must not mention buying elsewhere or discounts for paying outside Play.
4. Re-check the Play listing's "Contains ads / In-app purchases" declarations accordingly.

## 5. Questions for the owner (nothing is decided)

1. Which of P1 / P2 for the first Play release? (P1 recommended.)
2. Classify every Shop product and Medien item as digital or physical / service.
3. Are the online courses live teaching delivered by teachers outside the app (service) or access to recorded in-app content?
4. Ask Google Play support (Console → Help) for a written answer on P1 (consumption of externally bought content) for an
   education app registered in Uzbekistan.

## 6. Not claimed

No payment was made, no order created, no Play Billing call, no Play Console access. The statements above about Google's
policy are from the pages cited and may be out of date on the submission day.
