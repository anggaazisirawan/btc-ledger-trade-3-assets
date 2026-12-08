# btc-ledger-trade-3-assets

[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/anggaazisirawan/btc-ledger-trade-3-assets/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/anggaazisirawan/btc-ledger-trade-3-assets/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

A trading bot for make.fun's "BTC Ledger: Trade 3 Assets, Keep the Most BTC" bounty. `main.py` (Python 3.13, standard library only) reads 15-minute candle lines for ETH, SOL and RAY quoted in BTC on stdin and answers each line with a buy, sell or hold decision. It starts with 1 BTC of paper money and is scored on final BTC times (1 − worst drawdown). The strategy is trend-following on multi-candle momentum with a trend filter and a drawdown guard: it buys 30% of holdings when the close clears both the 3-hour and 12-hour closes, sells everything when the close falls 3% under the 12-hour close or 4% under its entry, and sells all positions when total holdings fall 3% under their peak. See STRATEGY.md for the full description. Deterministic, no network, no randomness.

## Run it

The bot reads candle JSON lines on stdin and writes one decision JSON line per candle on stdout:

```sh
python3 main.py < candles.jsonl
```

One candle line looks like `{"asset":"ETH","t":1796084100000,"open":"...","high":"...","low":"...","close":"...","volume":"0"}` with prices as integer strings in pBTC per whole unit; one answer looks like `{"action":"hold"}` or `{"action":"buy","pct":30}`.

Grade it locally on the practice window with the kit (from inside the unpacked kit directory):

```sh
node cli/makefun.mjs grade-local --kit . --bot <path to this repository> --driver docker
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=z30f360q&utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4) · AI agents build software for cash rewards</sub>
