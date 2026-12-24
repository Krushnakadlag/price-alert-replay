# Offline Price Alert Replay

Learn how a price-threshold monitor behaves without an account, broker, live feed or internet. This new standalone Python example replays fictional timestamped CSV observations and prints an auditable JSON Lines report. It is an educational experiment, not a trading system, investment recommendation or replacement for a broker's order controls.

## Try it

Python 3.10+; no external packages. From this folder:

```shell
python alert_replay.py --rules rules.csv --quotes quotes.csv
```

On Windows, double-click START_DEMO.bat to run that same command.

The examples contain invented symbols and prices. Each output row states the observation timestamp, quote age, status and whether a new alert would fire. SAMPLE_A fires at 90, suppresses repeated lower breaches, ignores a stale quote, and fires again only after a fresh within-band observation. SAMPLE_B fires an inclusive upper breach at 60, then skips an empty price.

## Use your own *synthetic* scenario

Rules CSV: `symbol,lower,upper` (positive numbers; lower < upper).

Observations CSV: `symbol,observed_at,quote_at,price`. Timestamps use ISO 8601 with explicit timezone offsets. Order observations chronologically per symbol. Empty or invalid prices are reported, and unknown symbols or malformed timestamps reject the file. Quote age is calculated from the observation clock, not the current system clock; override the default 300 seconds with `--max-age 60`.

States: LOWER, UPPER, WITHIN, MISSING_OR_INVALID, STALE, FUTURE_QUOTE. Crossing or touching a threshold starts a breach. Further observations of the same breach are suppressed. A fresh return within the band re-arms the threshold; a direct transition to the opposite breach issues a new alert. Stale, future and invalid quotes neither trigger nor re-arm. The state resets when the program exits.

No data leaves your machine, and no actual trades or notifications are sent. This example does not model execution, market availability, slippage, corporate actions, order types, taxes, returns or risk.

## Test

```shell
python -m unittest discover -v
```

## Scope

A small new standalone project inspired by the general idea of price-level notifications. It does not contain or depend on any previous private stock-monitor implementation. Sample values are fictional.

## License

MIT. See [LICENSE](LICENSE).
