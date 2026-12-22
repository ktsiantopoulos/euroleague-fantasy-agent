"""Unlimited-trade windows and the planning horizon they imply.

The platform normally allows 4 changes per round (players + coach). After a few regular-season rounds the
market opens with unlimited trades (platform rules, season 2026-27):

    after R6  (Oct 16-21)   after R13 (Nov 21-24)   after R18 (Dec 19-22)
    after R23 (Jan 16-21)   after R28 (Feb 13-Mar 4) after R34 (Mar 27-31)

When an unlimited window follows a round, anything a squad would gain in later rounds can be picked up for
free in that window, so paying expected points *this* round for future value is a bad trade. The horizon
therefore stops at the last round before the next unlimited window:

    round R is followed by a window      -> horizon 1 (this matchday only)
    round R+1 is followed by a window    -> horizon 2
    otherwise                            -> full horizon (3)

Extra-trade matchdays (the platform grants more than the standard 4 changes, e.g. 11 in the round right after a
window) are the opposite case: once they close, only 4 changes per round remain until the next window, so an
expensive core is hard to rebuild. On those matchdays the planning horizon is longer (EXTRA_TRADE_HORIZON, still
stopping at the next window) and future rounds are discounted less (EXTRA_TRADE_HORIZON_WEIGHTS).

Update UNLIMITED_AFTER_ROUND each season from the platform's "Managing your team" rules.
"""
from __future__ import annotations

UNLIMITED_AFTER_ROUND: dict[int, str] = {
    6: "Oct 16-21",
    13: "Nov 21-24",
    18: "Dec 19-22",
    23: "Jan 16-21",
    28: "Feb 13-Mar 4",
    34: "Mar 27-31",
}
FULL_HORIZON = 3
# Extra-trade matchdays: plan to the next window (up to 5 matchdays) with a flatter discount. The normal
# (1.0, 0.6, 0.3) assumes a player can be swapped out within a round or two; with 4 changes per round after an
# extra-trade matchday most of the squad is held for weeks. Judgement call, not yet backtested (only one
# extra-trade matchday so far): compare against the scorecard after R24.
EXTRA_TRADE_HORIZON = 5
EXTRA_TRADE_HORIZON_WEIGHTS: tuple[float, ...] = (1.0, 0.8, 0.7, 0.6, 0.5)


def horizon_length(round_number: int, full: int = FULL_HORIZON,
                   windows: dict[int, str] | None = None) -> int:
    """Number of matchdays (this one included) worth planning for before the next unlimited window."""
    w = UNLIMITED_AFTER_ROUND if windows is None else windows
    for k in range(full):
        if round_number + k in w:
            return k + 1
    return full


def next_window(round_number: int, full: int = FULL_HORIZON,
                windows: dict[int, str] | None = None) -> tuple[int, str] | None:
    """(round the window follows, its dates) if an unlimited window falls inside the full horizon."""
    w = UNLIMITED_AFTER_ROUND if windows is None else windows
    for k in range(full):
        if round_number + k in w:
            return round_number + k, w[round_number + k]
    return None
