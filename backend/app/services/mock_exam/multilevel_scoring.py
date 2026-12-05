"""Multilevel Modelltest scoring tables (owner, 2026-11-28) — pure functions, no database. Every section is 0–75, the total 0–300.

* Lesen / Hören (35-question scale): the owner's bands — C1 28–35 → 65–75, B2 18–27 → 51–64, B1 10–17 → 38–50, below B1 0–9 → 0–37.
  The default table gives every raw count 0–35 one score: linear inside its band, rounded half up (deterministic, 35 → 75). The table is
  admin-configurable (app_settings["multilevel_scoring"]["lesen_table"], 36 non-decreasing values ending in 75).
* Any other question count (Hören with 30, or a test where keys are missing) is put on the 35 scale first:
  equivalent = round_half_up(correct × 35 / questions), then the same table — 30 / 30 = 75, the same rounding everywhere.
* Schreiben: the AI gives Teil 1.1 (0–5), Teil 1.2 (0–7) and Teil 2 (0–24) in steps of 0.5 → raw 0–36 → the official conversion table
  (rows "from–to → score"). The rows the owner could read are the default; 16.6–22.0 and 0–5.5 were not readable and are NOT invented: a
  raw score there has no converted score (the section waits for the Super Admin — score by hand or complete the table in the settings).
* Sprechen (official scale, owner 2026-11-28 #2): three tasks — Teil 1 (1.1 + 1.2 together), Teil 2, Teil 3 — each 0–7 in steps of 0.5
  (owner's choice "3 topshiriq × 0–7"), raw 0–21 → the official Speaking table (43 values, 21 → 75, 0 → 0). Aussprache / Flüssigkeit are judged
  only from what a model heard in the audio; a recording nobody could hear leaves the section for the Super Admin (never guessed).
* Sprechen scheme "Teil" (owner 2026-12-05): four Teile with their own maxima — Teil 1.1 = 5, Teil 1.2 = 5, Teil 2 = 5, Teil 3 = 6 — whose sum is
  the same raw 21, so the SAME official Speaking table converts it (no second scale, no proportional formula). Teacher, admin and AI all score
  these four Teile; results of the former 3-task / 6-criteria schemes stay as they are (their per-Teil split cannot be mapped — never multiplied).
* Raw scores are validated centrally (validate_raw_score): a number, 0 … max, steps of 0.5; any other step is normalized half up to 0.5 and
  the normalization is recorded (never silently). The AI never computes the converted score — speaking_raw_to_rating / writing_raw_to_rating do.
* Every converted score carries get_scoring_scale_version(): the official tables = OFFICIAL_SCALE, an edited table = OFFICIAL_SCALE+custom-<hash>.
* Level bands (same source as the Lesen table): below B1 0–37, B1 38–50, B2 51–64, C1 65–75 — admin-configurable lower bounds.
* Final result (owner 2026-11-28 #3): Final Score = (Listening + Reading + Writing + Speaking) / 4, rounded half up to a whole number
  (owner's choice: 50.5 → 51), its CEFR level from the same bands (65–75 C1, 51–64 B2, 38–50 B1, 0–37 below B1 = no certificate). Only when all
  four skills have a score — a skill that is not graded yet is never counted as 0 (final_score → None)."""

import hashlib
import json
import math
import re

SECTION_MAX = 75
LESEN_SCALE = 35  # the Lesen table is defined for 35 questions
LESEN_BANDS = ((0, 9, 0, 37), (10, 17, 38, 50), (18, 27, 51, 64), (28, 35, 65, 75))  # (raw from, raw to, score from, score to)
DEFAULT_BANDS = {"B1": 38, "B2": 51, "C1": 65}
NICHT_BESTANDEN = "NICHT_BESTANDEN"

SCHREIBEN_TEIL_MAX = {"1.1": 5.0, "1.2": 7.0, "2": 24.0}
SCHREIBEN_RAW_MAX = 36.0
# the official 36 → 75 table as far as it was readable (owner's upload, 2026-11-28): [from, to, score]
DEFAULT_SCHREIBEN_TABLE = [
    [35.1, 36.0, 75], [34.1, 35.0, 74], [33.1, 34.0, 73], [32.6, 33.0, 72], [32.1, 32.5, 71], [31.6, 32.0, 70], [31.1, 31.5, 69],
    [30.6, 31.0, 68], [30.1, 30.5, 67], [29.1, 30.0, 66], [28.1, 29.0, 65], [27.1, 28.0, 64], [26.6, 27.0, 63], [26.1, 26.5, 62],
    [25.6, 26.0, 61], [25.1, 25.5, 60], [24.6, 25.0, 59], [24.1, 24.5, 58], [23.6, 24.0, 57], [23.1, 23.5, 56], [22.6, 23.0, 55],
    [22.1, 22.5, 54],
    # 16.6–22.0: not readable in the upload — left out on purpose
    [16.1, 16.5, 42], [15.6, 16.0, 41], [15.1, 15.5, 40], [14.6, 15.0, 39], [14.1, 14.5, 38], [13.6, 14.0, 37], [13.1, 13.5, 36],
    [12.6, 13.0, 35], [12.1, 12.5, 34], [11.6, 12.0, 33], [11.1, 11.5, 32], [10.6, 11.0, 31], [10.1, 10.5, 30], [9.6, 10.0, 29],
    [9.1, 9.5, 28], [8.6, 9.0, 27], [8.1, 8.5, 26], [7.6, 8.0, 25], [7.1, 7.5, 24], [6.6, 7.0, 23], [6.1, 6.5, 22], [5.6, 6.0, 21],
    # 0–5.5: not readable in the upload — left out on purpose
]

SPRECHEN_CRITERIA = (
    ("aufgabe", "Aufgabenbewältigung"), ("fluessigkeit", "Flüssigkeit"), ("wortschatz", "Wortschatz"), ("grammatik", "Grammatik"),
    ("aussprache", "Aussprache"), ("kohaerenz", "Kohärenz und Interaktion"),
)
AUDIO_ONLY = {"aussprache", "fluessigkeit"}  # never from the transcript alone
SPRECHEN_RAW_MAX = 21.0
SPRECHEN_TASK_MAX = 7.0
SPRECHEN_TASKS = ("1", "2", "3")  # Teil 1 = Teil 1.1 + Teil 1.2 — the HISTORICAL 3-task scheme (kept to read old results)
# the current scheme (owner 2026-12-05): (Teil, maximum) — the maxima add up to SPRECHEN_RAW_MAX, so the official table below is unchanged
SPRECHEN_TEILE = (("1.1", 5.0), ("1.2", 5.0), ("2", 5.0), ("3", 6.0))
SPRECHEN_TEIL_MAX = dict(SPRECHEN_TEILE)
SPRECHEN_SCHEME = "TEIL_V2"  # `scheme` of an AI / teacher result of the 4-Teil scheme; a result without it is a historical one
assert sum(SPRECHEN_TEIL_MAX.values()) == SPRECHEN_RAW_MAX
# the official Speaking raw → rating table (owner 2026-11-28 #2): index = raw × 2 (0, 0.5, … 21)
DEFAULT_SPRECHEN_TABLE = [0, 10, 11, 13, 15, 17, 19, 21, 23, 24, 26, 27, 29, 30, 32, 33, 35, 37, 38, 39, 40, 42, 43, 45, 46, 47, 49, 50, 51, 52, 54,
                          56, 57, 59, 61, 63, 64, 65, 67, 69, 71, 73, 75]
RAW_MAX = {"SCHREIBEN": SCHREIBEN_RAW_MAX, "SPRECHEN": SPRECHEN_RAW_MAX}
OFFICIAL_SCALE = "UZ-MULTILEVEL-2026-11-28"

EPS = 1e-6


def round_half_up(value: float) -> int:
    return int(math.floor(value + 0.5 + EPS))


# ---------------------------------------------------------------- Lesen / Hören


def default_lesen_table() -> list[int]:
    table = [0] * (LESEN_SCALE + 1)
    for raw_from, raw_to, s_from, s_to in LESEN_BANDS:
        for raw in range(raw_from, raw_to + 1):
            table[raw] = s_from if raw_to == raw_from else round_half_up(s_from + (raw - raw_from) * (s_to - s_from) / (raw_to - raw_from))
    return table


def validate_lesen_table(table) -> list[int]:
    if not isinstance(table, list) or len(table) != LESEN_SCALE + 1:
        raise ValueError(f"lesen_table needs {LESEN_SCALE + 1} values (0–{LESEN_SCALE} correct)")
    out = []
    for v in table:
        if isinstance(v, bool) or not isinstance(v, (int, float)) or float(v) != int(v) or not 0 <= int(v) <= SECTION_MAX:
            raise ValueError("lesen_table values are whole numbers 0–75")
        out.append(int(v))
    if any(b < a for a, b in zip(out, out[1:])):
        raise ValueError("lesen_table must not go down")
    if out[-1] != SECTION_MAX:
        raise ValueError("35 correct must be 75")
    return out


def equivalent_correct(raw: int, raw_max: int) -> int:
    """Correct answers on the 35-question scale (30 → × 35 / 30), rounded half up."""
    if raw_max == LESEN_SCALE:
        return max(0, min(LESEN_SCALE, raw))
    return max(0, min(LESEN_SCALE, round_half_up(max(0, min(raw, raw_max)) * LESEN_SCALE / raw_max)))


def auto_score(raw: int, raw_max: int, table: list[int]) -> int | None:
    if not raw_max or raw_max <= 0:
        return None
    return table[equivalent_correct(raw, raw_max)]


# ---------------------------------------------------------------- Schreiben


def schreiben_teil_key(title: str | None) -> str | None:
    """"Teil 1.1" → "1.1", "Teil 2" → "2" (None for anything else)."""
    m = re.search(r"teil\s*(\d+(?:[.,]\d+)?)", title or "", re.IGNORECASE)
    if not m:
        return None
    key = m.group(1).replace(",", ".")
    return key if key in SCHREIBEN_TEIL_MAX else None


def validate_schreiben_table(rows) -> list[list]:
    if not isinstance(rows, list) or not 1 <= len(rows) <= 200:
        raise ValueError("schreiben_table needs 1–200 rows")
    out = []
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) != 3:
            raise ValueError("each row is [from, to, score]")
        lo, hi, score = row
        if any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in row):
            raise ValueError("rows are numbers")
        lo, hi = round(float(lo), 1), round(float(hi), 1)
        if not 0 <= lo <= hi <= SCHREIBEN_RAW_MAX or float(score) != int(score) or not 0 <= int(score) <= SECTION_MAX:
            raise ValueError("from ≤ to within 0–36, score a whole number 0–75")
        out.append([lo, hi, int(score)])
    out.sort(key=lambda r: r[0], reverse=True)
    for upper, lower in zip(out, out[1:]):
        if lower[1] >= upper[0] - EPS:
            raise ValueError(f"rows overlap: {lower[0]}–{lower[1]} and {upper[0]}–{upper[1]}")
        if lower[2] > upper[2]:
            raise ValueError("a higher raw score must not give a lower score")
    return out


def schreiben_score(raw: float, rows: list[list]) -> int | None:
    """Converted 0–75, or None when the table has no row for this raw score (the Super Admin decides)."""
    raw = round(float(raw), 1)
    for lo, hi, score in rows:
        if lo - 0.05 - EPS <= raw <= hi + EPS:
            return int(score)
    return None


def missing_schreiben_ranges(rows: list[list]) -> list[list[float]]:
    """Raw scores 0–36 (steps of 0.5) the table does not convert, merged into ranges — shown to the admin as "missing"."""
    gaps, start, prev = [], None, None
    for i in range(int(SCHREIBEN_RAW_MAX * 2) + 1):
        raw = i / 2
        if schreiben_score(raw, rows) is None:
            start = raw if start is None else start
            prev = raw
        elif start is not None:
            gaps.append([start, prev])
            start = None
    if start is not None:
        gaps.append([start, prev])
    return gaps


# ---------------------------------------------------------------- Sprechen + central raw handling


def sprechen_task_key(title: str | None) -> str | None:
    """"Teil 1.1" / "Teil 1.2" → "1", "Teil 2" → "2", "Teil 3" → "3"."""
    m = re.search(r"teil\s*(\d+)", title or "", re.IGNORECASE)
    return m.group(1) if m and m.group(1) in SPRECHEN_TASKS else None


def sprechen_teil_key(title: str | None) -> str | None:
    """"Teil 1.1" → "1.1", "Teil 1.2" → "1.2", "Teil 2" → "2", "Teil 3" → "3"; anything else (also a bare "Teil 1") → None."""
    m = re.search(r"teil\s*(\d+)(?:\s*\.\s*(\d+))?", title or "", re.IGNORECASE)
    if not m:
        return None
    key = m.group(1) + (f".{m.group(2)}" if m.group(2) else "")
    return key if key in SPRECHEN_TEIL_MAX else None


def validate_teil_points(points) -> tuple[dict[str, float], float]:
    """A teacher's / admin's Sprechen input: ALL four Teile, each a number from 0 to its maximum (5 / 5 / 5 / 6) in steps of 0.5 →
    ({Teil: points}, raw sum 0–21). Nothing is rounded or clipped — a value that does not fit is refused. Raises ValueError("CODE:Teil") with
    TEIL_MISSING / TEIL_UNKNOWN / TEIL_INVALID / TEIL_NEGATIVE / TEIL_ABOVE_MAX / TEIL_STEP."""
    if not isinstance(points, dict):
        raise ValueError("TEIL_INVALID:points")
    for key in points:
        if str(key) not in SPRECHEN_TEIL_MAX:
            raise ValueError(f"TEIL_UNKNOWN:{key}")
    step = RAW_STEP["SPRECHEN"]
    out: dict[str, float] = {}
    for key, maximum in SPRECHEN_TEILE:
        value = points.get(key)
        if value is None:
            raise ValueError(f"TEIL_MISSING:{key}")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
            raise ValueError(f"TEIL_INVALID:{key}")
        value = float(value)
        if value < 0:
            raise ValueError(f"TEIL_NEGATIVE:{key}")
        if value > maximum + EPS:
            raise ValueError(f"TEIL_ABOVE_MAX:{key}")
        units = value / step
        if abs(units - round(units)) > 1e-6:
            raise ValueError(f"TEIL_STEP:{key}")
        out[key] = round(round(units) * step, 1)
    return out, round(sum(out.values()), 1)


def validate_sprechen_table(table) -> list[int]:
    if not isinstance(table, list) or len(table) != int(SPRECHEN_RAW_MAX * 2) + 1:
        raise ValueError("sprechen_table needs 43 values (raw 0, 0.5, … 21)")
    out = []
    for v in table:
        if isinstance(v, bool) or not isinstance(v, (int, float)) or float(v) != int(v) or not 0 <= int(v) <= SECTION_MAX:
            raise ValueError("sprechen_table values are whole numbers 0–75")
        out.append(int(v))
    if any(b < a for a, b in zip(out, out[1:])):
        raise ValueError("sprechen_table must not go down")
    if out[0] != 0 or out[-1] != SECTION_MAX:
        raise ValueError("raw 0 must be 0 and raw 21 must be 75")
    return out


RAW_STEP = {"SCHREIBEN": 0.1, "SPRECHEN": 0.5}  # Schreiben: an average of raters (the table has 0.1 steps); Sprechen: 0.5 steps


def validate_raw_score(section_type: str, raw) -> tuple[float, str | None]:
    """(raw, note): a number 0 … the section's maximum (Schreiben 36 in steps of 0.1, Sprechen 21 in steps of 0.5); any other value is
    normalized half up to the step and `note` says so (the caller logs it). Raises ValueError for null, NaN, negative, above the maximum
    or an unknown section."""
    if section_type not in RAW_MAX:
        raise ValueError(f"no raw score for {section_type}")
    if raw is None or isinstance(raw, bool) or not isinstance(raw, (int, float)) or math.isnan(float(raw)) or math.isinf(float(raw)):
        raise ValueError("RAW_MISSING")
    value = float(raw)
    if value < 0:
        raise ValueError("RAW_NEGATIVE")
    if value > RAW_MAX[section_type] + EPS:
        raise ValueError("RAW_ABOVE_MAX")
    step = RAW_STEP[section_type]
    units = value / step
    if abs(units - round(units)) < 1e-6:
        return round(round(units) * step, 1), None
    normalized = round(round_half_up(units) * step, 1)
    return normalized, f"normalized {value:g} → {normalized:g} (steps of {step:g}, half up)"


def speaking_raw_to_rating(raw, table: list[int] | None = None) -> int:
    """Official Speaking table: 0–21 (steps of 0.5) → 0–75. Raises ValueError for anything that is not an exact table value."""
    value, note = validate_raw_score("SPRECHEN", raw)
    if note:
        raise ValueError("RAW_NOT_A_TABLE_STEP")  # normalize first (validate_raw_score) and log it — never here silently
    return (table or DEFAULT_SPRECHEN_TABLE)[int(round(value * 2))]


def writing_raw_to_rating(raw, rows: list[list] | None = None) -> int | None:
    """Official Schreiben table: 0–36 → 0–75; None when the raw score lies in a range the table does not have (never estimated)."""
    value, _ = validate_raw_score("SCHREIBEN", raw)
    return schreiben_score(value, rows if rows is not None else DEFAULT_SCHREIBEN_TABLE)


def get_scoring_scale_version(settings: dict | None = None) -> str:
    """OFFICIAL_SCALE for the owner's tables; OFFICIAL_SCALE+custom-<hash> once the Super Admin edited the Schreiben or Speaking table."""
    if not settings:
        return OFFICIAL_SCALE
    current = [settings.get("schreiben_table"), settings.get("sprechen_table")]
    official = [validate_schreiben_table(DEFAULT_SCHREIBEN_TABLE), DEFAULT_SPRECHEN_TABLE]
    if current == official or all(c is None for c in current):
        return OFFICIAL_SCALE
    return f"{OFFICIAL_SCALE}+custom-{hashlib.sha256(json.dumps(current).encode()).hexdigest()[:8]}"


# ---------------------------------------------------------------- levels


def validate_bands(bands) -> dict:
    if not isinstance(bands, dict):
        raise ValueError("bands: {B1, B2, C1}")
    try:
        out = {k: int(bands[k]) for k in ("B1", "B2", "C1")}
    except (KeyError, TypeError, ValueError):
        raise ValueError("bands: whole numbers for B1, B2, C1") from None
    if not 0 < out["B1"] < out["B2"] < out["C1"] <= SECTION_MAX:
        raise ValueError("bands: 0 < B1 < B2 < C1 ≤ 75")
    return out


def band_level(score: int | None, bands: dict) -> str | None:
    if score is None:
        return None
    if not 0 <= score <= SECTION_MAX:
        raise ValueError("score must be 0–75")
    if score >= bands["C1"]:
        return "C1"
    if score >= bands["B2"]:
        return "B2"
    if score >= bands["B1"]:
        return "B1"
    return NICHT_BESTANDEN


# ---------------------------------------------------------------- final result

FINAL_SKILLS = 4
CERTIFIED_LEVELS = ("B1", "B2", "C1")  # a certificate for these; below B1 never gets one


def average_score(scores) -> int | None:
    """Average of 0–75 section scores, rounded half up to a whole number (exact integer arithmetic: 50.5 → 51, 50.25 → 50). None when the
    list is empty or a score is missing (never counted as 0)."""
    if not scores or any(s is None for s in scores):
        return None
    values = []
    for s in scores:
        if isinstance(s, bool) or not isinstance(s, (int, float)) or float(s) != int(s) or not 0 <= int(s) <= SECTION_MAX:
            raise ValueError("score must be a whole number 0–75")
        values.append(int(s))
    return (sum(values) * 2 + len(values)) // (2 * len(values))


def final_score(scores) -> int | None:
    """Final Score = (Listening + Reading + Writing + Speaking) / 4 → 0–75 (half up). None unless exactly the four skills all have a score."""
    if scores is None or len(scores) != FINAL_SKILLS:
        return None
    return average_score(scores)


def final_level(score: int | None, bands: dict | None = None) -> str | None:
    """CEFR level of the final score: C1 / B2 / B1 / NICHT_BESTANDEN (below B1), None without a final score."""
    return band_level(score, bands or DEFAULT_BANDS)
