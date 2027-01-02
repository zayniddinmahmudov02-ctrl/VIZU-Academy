"""VIZU Coin constants: VC categories, admin-tunable feature settings (defaults), high-risk permissions and the Uzbek transaction labels.

Cash-out safety: every flag below defaults to the CLOSED state. Two independent locks must both be open before a student can request a withdrawal:
the server master lock (core/config.py COIN_CASHOUT_ALLOWED / COIN_LIVE_PAYOUT_ALLOWED, set by the owner on the server) and the Admin Panel flag, which only an
activation endpoint can set (high-risk permission + complete readiness checklist + typed confirmation)."""

CATEGORIES = ("EARNED", "PURCHASED", "PROMO")  # the three spendable origins of a VC
RESERVED = {"EARNED": "RES_EARNED", "PURCHASED": "RES_PURCHASED", "PROMO": "RES_PROMO"}
ISSUE = {"EARNED": "ISSUE_EARNED", "PURCHASED": "ISSUE_PURCHASED", "PROMO": "ISSUE_PROMO"}
SPEND_ORDER = ("PROMO", "EARNED", "PURCHASED")  # promotional VC is used first, purchased VC last
REDEEM_ORDER = ("EARNED", "PURCHASED", "PROMO")  # which eligible category a withdrawal takes first

# high-risk permissions (rows in coin_admin_permissions; granted from the server console with app/scripts/coin_permissions.py)
PERM_CASHOUT_ACTIVATE = "ECONOMY_CASHOUT_ACTIVATE"
PERM_CASHOUT_REVIEW = "ECONOMY_CASHOUT_REVIEW"
PERM_WALLET_ADJUST = "ECONOMY_WALLET_ADJUST"
PERM_KYC_VERIFY = "ECONOMY_KYC_VERIFY"
PERMISSIONS = (PERM_CASHOUT_ACTIVATE, PERM_CASHOUT_REVIEW, PERM_WALLET_ADJUST, PERM_KYC_VERIFY)

CHECKOUT_VC_MAX_PERCENT = 50  # Shop rule (owner 2026-12-08): at most 50 % of a price in VC, at least 50 % in UZS; the admin setting can only go lower, never higher

FULL_VC_PAYMENT_ALLOWED = False  # Shop rule (owner 2026-12-08): no product is paid completely with VC; `course_vc` (100 % VC for an Angebote package) stays built but closed behind this switch

PROFILE_COSMETICS_IN_SHOP = True  # owner 2027-01-02: avatar frames, profile backgrounds and menu backgrounds are sold again (False hides them; rows and inventory stay)

VC_TO_UZS = 100  # fixed display valuation: 1 VC = 100 so'm (an internal valuation, NOT a cash-redemption promise)


def uzs(vc: int) -> int:
    """UZS display value of an integer VC amount (exact integer arithmetic)."""
    return int(vc) * VC_TO_UZS


def vc_for_uzs(amount_uzs: int) -> int:
    """VC needed to cover a UZS price (rounded up: the student never pays less than the price)."""
    return -(-int(amount_uzs) // VC_TO_UZS)


# the reward table as the owner published it (order of the "Qanday ishlaydi?" tab); event types of the table, then everything else
OFFICIAL_REWARD_ORDER = (
    "lesson_completed", "daily_login", "streak_7", "crossword_room_completed", "dictionary_words", "music_listening", "movie_completed", "modelltest_completed", "book_read",
    "checkers_match_completed", "battle_match_completed", "video_lesson_watched", "course_purchased", "mock_purchased",
)

CONFIRM_CASHOUT = "ENABLE CASHOUT"
CONFIRM_LIVE_PAYOUT = "ENABLE LIVE PAYOUT"

READINESS = (
    ("legal_classification", "Legal classification of VIZU Coin confirmed by a qualified adviser in Uzbekistan"),
    ("legal_redemption_rules", "Which VC categories may be redeemed confirmed (earned / purchased / promotional)"),
    ("payout_partner", "Licensed payout partner contracted and credentials configured on the server"),
    ("kyc_provider", "Identity verification (KYC) process or provider in place"),
    ("aml_policy", "AML / sanctions policy approved"),
    ("tax_treatment", "Tax and accounting treatment confirmed"),
    ("terms_published", "User agreement and withdrawal terms published"),
    ("operational_runbook", "Payout, refund and incident runbook approved; staff trained"),
)

# key: (default, kind, lo, hi, description). kinds: bool, int (lo..hi), str (max length hi), strlist (items, each <= hi chars), iso (datetime text or empty)
SETTINGS: dict[str, tuple] = {
    "wallet_enabled": (True, "bool", 0, 0, "Wallet and Coin Shop pages are available to students"),
    "purchases_enabled": (True, "bool", 0, 0, "Students can order VC packages"),
    "shop_enabled": (True, "bool", 0, 0, "Students can buy shop products with VC"),
    "purchase_instructions": ("", "str", 0, 1000, "How to pay for a VC package (card / account details and the note to write), shown to students on the packages list"),
    "course_vc_enabled": (True, "bool", 0, 0, "Students can pay the course packages an administrator marked for VC with their VC"),
    "course_spend_categories": (list(CATEGORIES), "strlist", 0, 12, "VC origins that may pay for a course (EARNED / PURCHASED / PROMO)"),
    "shop_spend_categories": (list(CATEGORIES), "strlist", 0, 12, "VC origins that may pay in the Shop (EARNED / PURCHASED / PROMO)"),
    "checkout_vc_enabled": (True, "bool", 0, 0, "Students can pay PART of a course / package / Mock Test order with VC (the rest is paid in UZS as before)"),
    "checkout_vc_max_percent": (CHECKOUT_VC_MAX_PERCENT, "int", 0, CHECKOUT_VC_MAX_PERCENT, "Highest share of an order price payable in VC (hard ceiling 50 %: a full VC payment is not possible)"),
    "refund_reverses_purchase_reward": (True, "bool", 0, 0, "A refunded course / Mock Test order takes its purchase reward back (a reversal transaction, when the VC are still there)"),
    "book_page_min_seconds": (6, "int", 1, 300, "Seconds a page must stay open before it counts as read (book reward)"),
    "dictionary_words_per_minute": (20, "int", 1, 600, "Most distinct dictionary words per minute that count toward the reward"),
    "cashout_enabled": (False, "bool", 0, 0, "Cash-out is open (set only by the activation endpoint)"),
    "cashout_live_payout_enabled": (False, "bool", 0, 0, "Payouts are really executed (set only by the activation endpoint)"),
    "cashout_manual_review_enabled": (False, "bool", 0, 0, "Every request waits in UNDER_REVIEW for an administrator"),
    "cashout_require_kyc": (True, "bool", 0, 0, "The student must be KYC verified"),
    "cashout_require_payout_account_verification": (True, "bool", 0, 0, "The payout account must be verified by staff"),
    "cashout_allow_earned": (False, "bool", 0, 0, "Earned VC can be withdrawn"),
    "cashout_allow_purchased": (False, "bool", 0, 0, "Purchased VC can be withdrawn"),
    "cashout_allow_promotional": (False, "bool", 0, 0, "Promotional VC can be withdrawn"),
    "cashout_min_vc": (0, "int", 0, 100_000_000, "Minimum VC per request (0 = not configured)"),
    "cashout_max_vc": (0, "int", 0, 100_000_000, "Maximum VC per request (0 = not configured)"),
    "cashout_daily_limit_vc": (0, "int", 0, 1_000_000_000, "Daily VC limit per student (0 = not configured)"),
    "cashout_monthly_limit_vc": (0, "int", 0, 1_000_000_000, "Monthly VC limit per student (0 = not configured)"),
    "cashout_fee_percent_bp": (0, "int", 0, 5000, "Service fee in basis points of the VC amount (100 = 1 %)"),
    "cashout_fee_fixed_vc": (0, "int", 0, 1_000_000, "Fixed service fee in VC"),
    "cashout_payout_methods": ([], "strlist", 0, 30, "Payout methods offered to students"),
    "cashout_processing_time": ("", "str", 0, 200, "Processing time shown to students"),
    "cashout_terms": ("", "str", 0, 4000, "Withdrawal terms shown to students"),
    "cashout_starts_at": ("", "iso", 0, 0, "Cash-out opens at (ISO date-time, empty = no start limit)"),
    "cashout_ends_at": ("", "iso", 0, 0, "Cash-out closes at (ISO date-time, empty = no end)"),
    "cashout_maintenance": (False, "bool", 0, 0, "Maintenance mode: cash-out is closed"),
    **{f"readiness_{key}": (False, "bool", 0, 0, text) for key, text in READINESS},
}
DEFAULTS = {k: v[0] for k, v in SETTINGS.items()}
# only the activation endpoints may change these two
GUARDED_KEYS = ("cashout_enabled", "cashout_live_payout_enabled")

# Uzbek transaction labels (the ledger stores only the key)
LABELS_UZ = {
    "reward.lesson_completed": "Dars yakunlandi — mukofot",
    "reward.module_completed": "Modul yakunlandi — mukofot",
    "reward.learning_path_completed": "O'quv yo'li yakunlandi — mukofot",
    "reward.course_completed": "Kurs yakunlandi — mukofot",
    "reward.test_completed": "Test natijasi uchun mukofot",
    "reward.test_score": "Test natijasi uchun mukofot",
    "reward.test_perfect": "Testda to'liq natija — mukofot",
    "reward.test_first_attempt_pass": "Testdan birinchi urinishda o'tish — mukofot",
    "reward.crossword_room_completed": "Crossword bosqichi yakunlandi",
    "reward.crossword_completed": "Crossword o'yini yakunlandi",
    "reward.battle_victory": "VIZU Battle g'alabasi",
    "reward.game_achievement": "O'yin yutug'i — mukofot",
    "reward.tournament_achievement": "Turnir yutug'i — mukofot",
    "reward.daily_login": "Kundalik kirish — mukofot",
    "reward.streak_7": "7 kunlik seriya — mukofot",
    "reward.streak_30": "30 kunlik seriya — mukofot",
    "reward.challenge_completed": "Vazifa yakunlandi — mukofot",
    "reward.medal_earned": "Medal uchun mukofot",
    "reward.campaign": "Aksiya mukofoti",
    "reward.dictionary_words": "Lug'at: 10 ta so'z qidirildi",
    "reward.music_listening": "Musiqa tinglash: 10 daqiqa",
    "reward.movie_completed": "Film yakunlandi",
    "reward.modelltest_completed": "Modelltest yakunlandi",
    "reward.book_read": "Kitob o'qildi",
    "reward.checkers_match_completed": "Shashka reytingli o'yini",
    "reward.battle_match_completed": "VIZU Battle reytingli o'yini",
    "reward.video_lesson_watched": "Video dars to'liq ko'rildi",
    "reward.course_purchased": "Kurs xaridi mukofoti",
    "reward.mock_purchased": "Mock Test xaridi mukofoti",
    "reward.dialog_completed": "VIZU-Dialog yakunlandi",
    "course_purchase": "Kurs xaridi (VC bilan)",
    "course_refund": "Kurs xaridi qaytarildi",
    "order_vc_payment": "Buyurtma qisman VC bilan to'landi",
    "order_vc_release": "Buyurtma bekor bo'ldi: VC qaytarildi",
    "reward_reversal": "Mukofot qaytarildi (xarid bekor qilindi)",
    "purchase": "VIZU Coin xaridi",
    "purchase_bonus": "VIZU Coin xaridi — bonus",
    "purchase_refund": "VIZU Coin xaridi bekor qilindi",
    "shop_purchase": "VIZU Shop xaridi",
    "shop_refund": "VIZU Shop xaridi qaytarildi",
    "admin_credit": "Admin mukofoti",
    "admin_debit": "Admin tuzatishi",
    "promo_credit": "Aksiya mukofoti",
    "redemption_request": "Pul yechish so'rovi",
    "redemption_release": "Pul yechish so'rovi bekor qilindi",
    "redemption_paid": "Pul yechish amalga oshirildi",
    "reversal": "Tuzatish (qaytarish)",
    "expiration": "Muddati tugadi",
}
