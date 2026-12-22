"""Planning horizon stops at the next unlimited-trade window."""
from elfa.features.trade_windows import UNLIMITED_AFTER_ROUND, horizon_length, next_window


def test_horizon_length_around_windows():
    assert horizon_length(18) == 1          # window right after this round: this matchday only
    assert horizon_length(17) == 2          # window after next round
    assert horizon_length(16) == 3          # no window within reach
    assert horizon_length(19) == 3
    assert horizon_length(34) == 1 and horizon_length(35) == 3
    assert horizon_length(18, windows={}) == 3


def test_next_window():
    assert next_window(18) == (18, UNLIMITED_AFTER_ROUND[18])
    assert next_window(17) == (18, UNLIMITED_AFTER_ROUND[18])
    assert next_window(15) is None


def test_extra_trade_horizon_runs_to_next_window():
    from elfa.features.trade_windows import EXTRA_TRADE_HORIZON, EXTRA_TRADE_HORIZON_WEIGHTS

    assert len(EXTRA_TRADE_HORIZON_WEIGHTS) >= EXTRA_TRADE_HORIZON
    assert horizon_length(19, full=EXTRA_TRADE_HORIZON) == 5      # R19..R23, window after R23
    assert next_window(19, full=EXTRA_TRADE_HORIZON) == (23, UNLIMITED_AFTER_ROUND[23])
    assert horizon_length(14, full=EXTRA_TRADE_HORIZON) == 5      # R14..R18
    assert horizon_length(29, full=EXTRA_TRADE_HORIZON) == 5      # R29..R33, window after R34 out of reach
    assert horizon_length(7, full=EXTRA_TRADE_HORIZON) == 5       # R7..R11
