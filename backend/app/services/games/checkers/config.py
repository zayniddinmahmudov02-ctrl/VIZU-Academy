"""Shashka settings, Elo rating and rank names — pure functions plus the admin-tunable defaults.

Elo: expected = 1 / (1 + 10 ** ((opponent - own) / 400)); new = own + K * (score - expected), score 1 / 0.5 / 0. K = K_NEW for a player with fewer than
NEW_PLAYER_GAMES rated games (ratings settle quickly), else K. Ratings never go below RATING_FLOOR. The winner's gain and the loser's loss are
computed from the same expected value, so a game moves points between the two players (rounding can differ by 1).
Rank names (rating ranges, documented in docs/GAMES_CHECKERS.md; start rating 1000 = Amateur; to be reviewed once real ratings exist)."""

START_RATING = 1000
RATING_FLOOR = 100

# key -> (default, min, max, description) — stored in checkers_settings, changed by the Super Admin
SETTINGS: dict[str, tuple[int, int, int, str]] = {
    "match_minutes": (5, 1, 60, "Default minutes on each player's clock (students choose 3, 5 or 7)"),
    "increment_seconds": (2, 0, 30, "Seconds added to the clock after each move"),
    "daily_limit_minutes": (30, 1, 600, "Minutes of Shashka per student and day (own thinking time, Asia/Tashkent day); then: back to the main lessons"),
    "reconnect_seconds": (60, 15, 600, "A player who has not polled for this long (a lost connection) forfeits"),
    "k_factor": (24, 4, 64, "Elo K factor"),
    "k_factor_new": (40, 4, 64, "Elo K factor for players with fewer than new_player_games rated games"),
    "new_player_games": (10, 0, 100, "Rated games a player counts as new"),
    "min_rated_plies": (6, 0, 40, "Fewer plies than this: the game never counts for the rating (an early resign / abandon is cancelled)"),
    "rated_pair_daily_limit": (5, 1, 50, "Rated results of the same two players per day (more are played unrated, against rating farming)"),
    "vocab_card_ms": (2500, 1000, 6000, "How long the German vocabulary card stays on screen (ms)"),
    "queue_stale_seconds": (15, 5, 120, "A waiting player who has not polled for this long leaves the queue"),
}
DEFAULTS = {k: v[0] for k, v in SETTINGS.items()}

# the game lengths a student can choose (minutes on each clock) and the bot levels (1 easy, 2 medium, 3 hard)
ALLOWED_MINUTES = (3, 5, 7)
BOT_LEVELS = (1, 2, 3)
# how long the bot "thinks" before its move appears, seconds (min, max) per level. The student sees 5–10 s: the screen polls every 0.8 s and the search
# itself takes up to 0.8 s, so the upper ends stay below 10.
BOT_THINK_S = {1: (5.0, 6.0), 2: (6.5, 7.5), 3: (8.0, 8.5)}
# the learning day of the daily limit: Uzbekistan has no daylight saving time (UTC+5)
DAY_OFFSET_HOURS = 5

# matchmaking: the rating window widens with the waiting time (seconds -> max rating difference)
MATCH_WINDOWS = ((10, 100), (25, 250), (None, None))
ROOM_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
ROOM_CODE_LEN = 6
# the sweep that closes stale games runs at most this many matches per request (bounded work)
SWEEP_LIMIT = 20
HISTORY_PAGE = 20
LEADERBOARD_PAGE = 20
TOP_LIMIT = 100
PERIODS = ("all", "week", "month")

# (minimum rating, name de, name uz)
RANKS = (
    (0, "Anfänger", "Boshlovchi"),
    (900, "Amateur", "Havaskor"),
    (1100, "Fortgeschritten", "Ilg‘or"),
    (1300, "Experte", "Ekspert"),
    (1500, "Meister", "Usta"),
    (1700, "Großmeister", "Grossmeyster"),
)


def rank_for(rating: int) -> dict:
    i = 0
    for n, (floor, _de, _uz) in enumerate(RANKS):
        if rating >= floor:
            i = n
    floor, de, uz = RANKS[i]
    nxt = RANKS[i + 1] if i + 1 < len(RANKS) else None
    return {"index": i, "name": de, "name_uz": uz, "floor": floor, "next_at": nxt[0] if nxt else None, "next_name": nxt[1] if nxt else None,
            "next_name_uz": nxt[2] if nxt else None}


def expected_score(own: int, opponent: int) -> float:
    return 1.0 / (1.0 + 10 ** ((opponent - own) / 400.0))


def k_for(rated_games: int, cfg: dict) -> int:
    return cfg["k_factor_new"] if rated_games < cfg["new_player_games"] else cfg["k_factor"]


def new_rating(own: int, opponent: int, score: float, k: int) -> int:
    return max(RATING_FLOOR, int(round(own + k * (score - expected_score(own, opponent)))))


def match_window(waited_s: float) -> int | None:
    for limit, window in MATCH_WINDOWS:
        if limit is None or waited_s < limit:
            return window
    return None
