"""Kreuzwortraetsel constants and the admin-tunable settings (stored in `crossword_settings`, validated here)."""

# key -> (default, kind, lo, hi, description); kind: int | bool | str | choice
SETTINGS: dict[str, tuple] = {
    "title": ("Kreuzworträtsel", "str", 1, 60, "Game name"),
    "subtitle": ("Entdecke Deutschland und lerne Deutsch!", "str", 0, 120, "Subtitle"),
    "enabled": (True, "bool", 0, 1, "Game visible for students"),
    "unlock_mode": ("sequential", "choice", ("sequential", "open"), None, "sequential = a room opens after the room it names; open = every published room is open"),
    "points_letter": (1, "int", 0, 20, "Points for each correct letter (hint letters give none)"),
    "points_word": (5, "int", 0, 100, "Extra points for each completed word"),
    "points_complete": (20, "int", 0, 500, "Extra points for completing the crossword"),
    "hint_penalty": (2, "int", 0, 50, "Points deducted for a hint"),
    "max_hints": (6, "int", 0, 30, "Hints allowed per attempt"),
    "sfx_volume": (70, "int", 0, 100, "Sound effects volume (%)"),
    "music_volume": (35, "int", 0, 100, "Background music volume (%)"),
    "music_loop": (True, "bool", 0, 1, "Loop the music"),
    "music_mode": ("order", "choice", ("single", "order", "random"), None, "single = default track; order / random = all active tracks"),
    "music_continue": (True, "bool", 0, 1, "Keep the music running between rooms"),
    "max_audio_mb": (8, "int", 1, 30, "Largest allowed music / pronunciation file (MB)"),
}
DEFAULTS = {k: v[0] for k, v in SETTINGS.items()}

# The game has parts (journeys): part -> country, CEFR level and the exact number of active words a room of that part needs.
PARTS: dict[int, dict] = {
    1: {"country": "Deutschland", "level": "A1", "words": 6, "map": "map"},
    2: {"country": "Frankreich", "level": "A2", "words": 7, "map": "map-frankreich"},
}
WORDS_PER_ROOM = PARTS[1]["words"]  # part 1 (kept for existing imports)
MAX_ROOMS = 30


def part_info(part: int | None) -> dict:
    """The part's settings; an unknown number falls back to part 1."""
    return PARTS.get(part or 1, PARTS[1])


def words_for(room) -> int:
    return part_info(getattr(room, "part", 1))["words"]


LEVELS = ("A1", "A2")
KINDS = ("noun", "verb", "adjective", "phrase", "adverb")
CLUE_TYPES = ("definition", "gap")
ATTEMPT_MAX_CELLS = 400  # cells one check request may carry (a room has < 100)
BUILTIN_SCENES = ("berlin", "muenchen", "hamburg", "koeln", "frankfurt", "dresden", "leipzig", "stuttgart", "nuernberg", "heidelberg",
                  "paris", "lyon", "marseille", "nizza", "strassburg", "bordeaux", "toulouse", "lille", "nantes", "cannes")
THROTTLE = {"start": (12, 10.0), "check": (30, 10.0), "hint": (10, 10.0), "read": (40, 10.0)}
