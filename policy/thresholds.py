"""The loot rule: which bases are worth the army."""

from vision.loot import LootReading

# Farm one resource at a time. Set at most one of these True; the active resource is the only
# threshold checked. Set all three False to use MIN_TOTAL (shown gold + elixir) instead.
PRIORITY_GOLD = False
PRIORITY_ELIXIR = False
PRIORITY_DARK_ELIXIR = False

# Shown loot a base must hold for the active priority.
MIN_GOLD = 500_000
MIN_ELIXIR = 500_000
MIN_DARK_ELIXIR = 5_000

# Fallback when no priority is active: shown gold + elixir a base must hold. Replay of the 84
# star-stop battles of 2026-11-16 (docs/phase-5-audit/threshold_replay.py): 39% of offers clear
# 1.5M, and skipping the rest is worth about +20% loot per hour over attacking everything, at
# ~3 s per Next.
MIN_TOTAL = 1_000_000

# Offers drift with the hour and the league, and a threshold they have drifted below would search
# forever. After this many bases skipped in a row the next readable one is attacked whatever it holds:
# at 39% accepted, 15 skips in a row is a 1-in-1600 event, so hitting it means the threshold is stale.
MAX_NEXTS = 15

# A loot panel that stays unreadable base after base is a style the reader does not know, not a glitch:
# a 2x cupcake turns the digits yellow (frames 56-57) and every base reads "no glyphs". After this many
# unreadable bases in a row the next one is attacked unread. Under a cupcake any base pays double.
MAX_UNREADABLE = 3


def active_priority() -> str | None:
    """The one active priority, or None when the combined MIN_TOTAL rule is in use."""

    enabled = [
        name
        for name, on in (
            ("gold", PRIORITY_GOLD),
            ("elixir", PRIORITY_ELIXIR),
            ("dark_elixir", PRIORITY_DARK_ELIXIR),
        )
        if on
    ]
    if len(enabled) > 1:
        raise ValueError("set at most one of PRIORITY_GOLD, PRIORITY_ELIXIR, PRIORITY_DARK_ELIXIR to True")
    return enabled[0] if enabled else None


def describe() -> str:
    """The active rule in words, for the --show header and the deploy reason."""

    priority = active_priority()
    if priority == "gold":
        return f"priority gold >= {MIN_GOLD:,}"
    if priority == "elixir":
        return f"priority elixir >= {MIN_ELIXIR:,}"
    if priority == "dark_elixir":
        return f"priority dark elixir >= {MIN_DARK_ELIXIR:,}"
    return f"gold+elixir >= {MIN_TOTAL:,}"


def should_attack(reading: LootReading) -> bool:
    """Whether a base's shown loot clears the active rule. An unreadable panel never does."""

    if not reading.ok:
        return False

    priority = active_priority()
    if priority == "gold":
        return reading.gold >= MIN_GOLD
    if priority == "elixir":
        return reading.elixir >= MIN_ELIXIR
    if priority == "dark_elixir":
        return reading.dark_elixir >= MIN_DARK_ELIXIR

    return reading.gold + reading.elixir >= MIN_TOTAL
