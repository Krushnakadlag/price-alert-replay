"""Offline replay of synthetic price-threshold alerts; no transactions or network."""
import argparse
import csv
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
from typing import Optional


def positive(value: str, label: str) -> Decimal:
    try:
        number = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError(f"{label} is not a number") from exc
    if not number.is_finite() or number <= 0:
        raise ValueError(f"{label} must be finite and positive")
    return number


def timestamp(value: str) -> datetime:
    result = datetime.fromisoformat(value)
    if result.tzinfo is None:
        raise ValueError("timestamps require an explicit UTC offset")
    return result


@dataclass(frozen=True)
class Rule:
    lower: Decimal
    upper: Decimal

    def __post_init__(self):
        if not (self.lower.is_finite() and self.upper.is_finite()
                and Decimal(0) < self.lower < self.upper):
            raise ValueError("thresholds must satisfy 0 < lower < upper")


def classify(rule: Rule, price: Optional[Decimal], age: float, max_age: float) -> str:
    """Classify an observation, without initiating any action."""
    if price is None or not price.is_finite() or price <= 0:
        return "MISSING_OR_INVALID"
    if age < 0:
        return "FUTURE_QUOTE"
    if age > max_age:
        return "STALE"
    if price <= rule.lower:
        return "LOWER"
    if price >= rule.upper:
        return "UPPER"
    return "WITHIN"


def read_rules(path: Path):
    rules = {}
    with path.open(encoding="utf-8", newline="") as source:
        for line, row in enumerate(csv.DictReader(source), start=2):
            try:
                symbol = row["symbol"].strip()
                if not symbol or symbol in rules:
                    raise ValueError("symbol must be nonempty and unique")
                rules[symbol] = Rule(positive(row["lower"], "lower"),
                                     positive(row["upper"], "upper"))
            except (ValueError, KeyError, AttributeError, TypeError) as exc:
                raise ValueError(f"rules row {line}: {exc}") from exc
    if not rules:
        raise ValueError("rules file has no entries")
    return rules


def replay(path, rules, max_age):
    """Replay rows in input order; issue one alert per uninterrupted breach."""
    state = {}
    previous_time = {}
    with Path(path).open(encoding="utf-8", newline="") as source:
        for line, row in enumerate(csv.DictReader(source), start=2):
            try:
                symbol = row["symbol"].strip()
                if symbol not in rules:
                    raise ValueError(f"no rule for symbol {symbol}")
                observed = timestamp(row["observed_at"])
                quoted = timestamp(row["quote_at"])
                if symbol in previous_time and observed < previous_time[symbol]:
                    raise ValueError("observation time went backwards")
                age = (observed - quoted).total_seconds()
                try:
                    price = positive(row["price"], "price")
                except (ValueError, TypeError):
                    price = None
                status = classify(rules[symbol], price, age, max_age)
                # Invalid/stale observations cannot reset or trigger an alert.
                current = state.get(symbol)
                alert = status in ("LOWER", "UPPER") and status != current
                if status in ("LOWER", "UPPER", "WITHIN"):
                    state[symbol] = status
                previous_time[symbol] = observed
                yield {"symbol": symbol, "observed_at": observed.isoformat(),
                       "price": str(price) if price is not None else None,
                       "age_seconds": age, "status": status, "alert": alert}
            except (ValueError, KeyError, AttributeError, TypeError) as exc:
                raise ValueError(f"quotes row {line}: {exc}") from exc


def main():
    import math
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rules", type=Path, required=True)
    parser.add_argument("--quotes", type=Path, required=True)
    parser.add_argument("--max-age", type=float, default=300,
                        help="maximum quote age in seconds (default: 300)")
    args = parser.parse_args()
    if not math.isfinite(args.max_age) or args.max_age < 0:
        parser.error("--max-age must be finite and nonnegative")
    try:
        # Evaluate before writing so malformed inputs never emit partial reports.
        rows = list(replay(args.quotes, read_rules(args.rules), args.max_age))
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    for row in rows:
        print(json.dumps(row, allow_nan=False))


if __name__ == "__main__":
    main()
