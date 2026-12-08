#!/usr/bin/env python3
"""BTC Ledger bot: trend-following on ETH / SOL / RAY quoted in BTC.

Reads 15-minute candle lines on stdin, answers each with one JSON decision
on stdout (agent-fun/btc-ledger/v1). Python 3.13, standard library only,
no network, fully deterministic: same input gives the same decisions.

Idea (see STRATEGY.md): the score is final BTC times (1 - worst drawdown),
so the bot rides multi-candle uptrends and gets out fast when the trend
breaks, trading rarely because every trade costs 0.3% and must be at
least 20% of holdings.

Per asset it keeps the closes it has seen. It buys 30% of total holdings
when the close is above both the 12-candle (3h) and 48-candle (12h) closes,
and sells everything when the close falls 3% under the 48-candle close or
4% under its entry price. A portfolio guard sells everything when total
holdings fall 3% under their peak. It tracks its own ledger (BTC balance,
quantities, latest closes, pending orders) so it knows what it holds and
never asks for a buy it cannot pay for. Fills happen at the next candle's
open, so a pending order is only confirmed when the asset's next line
arrives exactly one step later.
"""

import json
import sys

STEP_MS = 15 * 60_000
LOOKBACK_SHORT = 12  # 3 hours of 15-minute candles
LOOKBACK_LONG = 48  # 12 hours
EXIT_LOOKBACK = 48  # the exit watches the long lookback, not the short one
BUY_PCT = 30
SELL_PCT = 100
ENTRY_NUM = 100  # enter only when the close clears each lookback by this ratio
ENTRY_DEN = 100
EXIT_NUM = 97  # exit when the close falls under this ratio of the exit lookback
EXIT_DEN = 100
STOP_NUM = 96  # stop-loss: sell when close < entry price * 96 / 100
STOP_DEN = 100
GUARD_NUM = 97  # portfolio guard: sell all when equity < peak * 97 / 100
GUARD_DEN = 100
START_PBTC = 10 ** 12
QTY_PER_UNIT = 10 ** 12
FEE_BPS = 30
BPS = 10_000
HOLD = {"action": "hold"}


def after_fee(x):
    return (x * (BPS - FEE_BPS)) // BPS


def value(qty, price):
    return (qty * price) // QTY_PER_UNIT


class Asset:
    """One asset's view: its closes, whether it is held, its entry price
    (the open the buy filled at), and the order waiting to fill."""

    __slots__ = ("closes", "held", "entry", "pending")

    def __init__(self):
        self.closes = []
        self.held = False
        self.entry = 0
        self.pending = None  # (side, t, amount) or None


class Bot:
    def __init__(self):
        self.btc = START_PBTC
        self.qty = {}
        self.latest = {}
        self.assets = {}
        self.peak = START_PBTC
        self.guarding = False

    def asset(self, name):
        view = self.assets.get(name)
        if view is None:
            view = Asset()
            self.assets[name] = view
            self.qty[name] = 0
        return view

    def equity(self):
        e = self.btc
        for name, q in self.qty.items():
            if q > 0:
                e += value(q, self.latest[name])
        return e

    def apply_fill(self, view, name, t, open_):
        """The order decided on this asset's previous line filled at this
        candle's open, but only when this is the very next step; a later
        line means the asset had no candle at the next step and the order
        was rejected."""
        pending = view.pending
        view.pending = None
        if pending is None:
            return
        side, decided_t, amount = pending
        if t != decided_t + STEP_MS:
            return
        if side == "buy":
            q = (after_fee(amount) * QTY_PER_UNIT) // open_
            if q == 0:
                return
            self.btc -= amount
            self.qty[name] += q
            view.held = True
            view.entry = open_
        else:
            gross = value(amount, open_)
            self.btc += after_fee(gross)
            self.qty[name] -= amount
            if self.qty[name] == 0:
                view.held = False
                view.entry = 0

    def decide(self, line):
        try:
            c = json.loads(line)
        except (ValueError, RecursionError):
            return HOLD
        if not isinstance(c, dict):
            return HOLD
        asset, t, open_, close = c.get("asset"), c.get("t"), c.get("open"), c.get("close")
        if not isinstance(asset, str) or type(t) is not int:
            return HOLD
        if not (
            isinstance(open_, str)
            and open_.isascii()
            and open_.isdigit()
            and isinstance(close, str)
            and close.isascii()
            and close.isdigit()
        ):
            return HOLD
        if len(open_) > 20 or len(close) > 20:
            return HOLD
        o, k = int(open_), int(close)
        view = self.asset(asset)
        self.apply_fill(view, asset, t, o)
        self.latest[asset] = k
        view.closes.append(k)

        e = self.equity()
        if e > self.peak:
            self.peak = e
        if e * GUARD_DEN < self.peak * GUARD_NUM:
            self.guarding = True
        if self.guarding:
            any_position = any(q > 0 for q in self.qty.values())
            any_sell_waiting = any(
                v.pending is not None and v.pending[0] == "sell"
                for v in self.assets.values()
            )
            if not any_position and not any_sell_waiting:
                self.guarding = False

        if view.pending is not None:
            return HOLD
        if self.guarding:
            if view.held:
                view.pending = ("sell", t, self.qty[asset])
                return {"action": "sell", "pct": SELL_PCT}
            return HOLD

        closes = view.closes
        if view.held:
            if k * STOP_DEN < view.entry * STOP_NUM:
                view.pending = ("sell", t, self.qty[asset])
                return {"action": "sell", "pct": SELL_PCT}
            if len(closes) > EXIT_LOOKBACK and k * EXIT_DEN < closes[-1 - EXIT_LOOKBACK] * EXIT_NUM:
                view.pending = ("sell", t, self.qty[asset])
                return {"action": "sell", "pct": SELL_PCT}
            return HOLD

        if len(closes) <= LOOKBACK_LONG:
            return HOLD
        if k * ENTRY_DEN <= closes[-1 - LOOKBACK_SHORT] * ENTRY_NUM:
            return HOLD
        if k * ENTRY_DEN <= closes[-1 - LOOKBACK_LONG] * ENTRY_NUM:
            return HOLD
        want = (e * BUY_PCT) // 100
        waiting = 0
        for v in self.assets.values():
            if v.pending is not None and v.pending[0] == "buy":
                waiting += v.pending[2]
        if want > self.btc - waiting:
            return HOLD
        view.pending = ("buy", t, want)
        return {"action": "buy", "pct": BUY_PCT}


def main():
    bot = Bot()
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        out.write(json.dumps(bot.decide(line), separators=(",", ":")) + "\n")
        out.flush()


main()
