# Strategy: trend-following on ETH, SOL and RAY quoted in BTC

## Goal

The score is final BTC times (1 − worst drawdown), so the bot has two jobs
of equal weight: finish with more BTC than it started with, and never let
total holdings fall far under their peak. A bot that only holds keeps
exactly 1 BTC and takes no prize (an entry needs at least one filled
trade), so the bot must trade — but every trade costs 0.3% and must be at
least 20% of holdings, so it trades rarely and only on a clear trend.

## Signals

The bot keeps the closes it has seen for each asset, one per 15-minute
candle, and compares prices as exact integers (never floats). All
comparisons use the close, the only price that marks positions besides the
open, which is the fill price.

- **Entry.** Buy when the close is above both the close 12 candles ago
  (3 hours) and the close 48 candles ago (12 hours). Both lookbacks must
  agree: a 3-hour uptick inside a 12-hour downtrend is not bought.
- **Exit.** Sell the whole position when the close falls 3% under the
  close 48 candles ago. The 3% band is the noise filter: 15-minute moves
  are small (about 0.3–0.5% standard deviation), so a 3% break of the
  12-hour trend is a real turn, not a wobble. Exiting on the short
  lookback instead was tested and whipsaws: it traded over a hundred
  times on the practice window and lost to fees.
- **Stop-loss.** Sell the whole position when the close falls 4% under
  the price the buy filled at (the next candle's open). This caps the
  loss on any single position.
- **Portfolio guard.** The bot tracks its own total holdings (BTC balance
  plus positions at their latest closes) and its peak. When holdings fall
  3% under the peak it sells every position, one asset per line, until
  nothing is held. This caps the worst drawdown, which the score
  multiplies directly.

## Sizing

- **Buys are 30% of total holdings** per asset. With three assets the
  bot can be up to about 90% deployed. Buying 50% was tested and did
  worse: the larger positions swung holdings more and tripped exits.
- **Sells are always 100%** of the position. The bot never scales out;
  when the trend breaks it is out entirely.
- The bot never issues a new order for an asset while one is still
  waiting to fill, and it checks its own tracked BTC balance before
  buying so it never asks for a buy it cannot pay for.

## Fills and bookkeeping

An order decided on a line fills at that asset's next candle open, so the
bot only counts a buy as held (and records its entry price) when the
asset's next line arrives exactly one step (15 minutes) later. A later
line means the order was rejected and nothing changed. The bot tracks its
own ledger — BTC balance, quantities, latest closes and pending orders —
so it knows what it holds without ever being told its balance.

## What it does in a down market

When no asset's trend is up, the bot sits in BTC. It still trades: any
3-hour bounce that also clears the 12-hour close gets a 30% buy, and the
stop-loss and guard cut it quickly, so in a falling market it finishes
near 1 BTC with a small drawdown instead of riding the assets down.

## What was tested

Backtested on the practice window (1–4 Dec 2026, 288 steps) with a local
replay of the ledger rules: final 1.0735 BTC, worst drawdown 2.00%,
score 1.0520 BTC, 5 filled trades, 0.0074 BTC of fees. The kit's
momentum baseline scored 0.6209 BTC on the same window (440 trades,
0.232 BTC of fees) and holding scores exactly 1.0000 BTC with no trades.
On the same window played backwards (a falling market) the bot scored
0.9542 BTC with 7 trades. Only a handful of parameter variants were
tried (exit threshold, buy size, lookbacks); the chosen ones are the
least churned, not the most fitted.
