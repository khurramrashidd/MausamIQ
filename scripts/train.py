"""Train the MausamIQ PM2.5 forecast model.

Needs a free OpenAQ key (explore.openaq.org) in the OPENAQ_API_KEY environment
variable (a GitHub Actions secret when run by the weekly workflow).

    python scripts/train.py                     # all preset cities, 540 days
    python scripts/train.py --cities delhi,mumbai --days 365

Exit code 0: trained (saved, or kept the old model because the new one did not
beat the baselines - see the log). Exit code 1: no key or no usable data."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mausamiq import MODELS, cities, config, training  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--cities", default="all", help="comma-separated city keys, or 'all'")
    p.add_argument("--days", type=int, default=540, help="days of history (max about 1,200)")
    p.add_argument("--max-sensors", type=int, default=3)
    p.add_argument("--out", default=str(MODELS))
    p.add_argument("--no-gate", action="store_true", help="save even if the model loses to a baseline")
    args = p.parse_args(argv)
    if not config.openaq_key():
        print("OPENAQ_API_KEY is not set. Get a free key at https://explore.openaq.org and add it as a GitHub secret "
              "or environment variable.", file=sys.stderr)
        return 1
    keys = list(cities.CITIES) if args.cities == "all" else [k.strip() for k in args.cities.split(",") if k.strip()]
    start = time.time()
    print(f"Collecting {len(keys)} cities, {args.days} days ...", flush=True)
    data = training.collect(keys, days=args.days, max_sensors=args.max_sensors,
                            log=lambda m: print(m, flush=True))
    if not data:
        print("No city had enough station data.", file=sys.stderr)
        return 1
    print(f"Training on {len(data)} cities ...", flush=True)
    try:
        card = training.train(data, Path(args.out), gate=not args.no_gate, log=lambda m: print(m, flush=True))
    except ValueError as exc:
        print(f"Training failed: {exc}", file=sys.stderr)
        return 1
    m = card["metrics"]["overall"]
    print(f"Test MAE (µg/m³): model {m['model']['mae']} | CAMS {m['cams']['mae']} | persistence "
          f"{m['persistence']['mae']} | corrected CAMS {m['cams_bias']['mae']}")
    if not card["gate"]["passed"]:
        print(f"::warning::New model kept out: {card['gate']['reason']}")
    print(f"Done in {time.time() - start:.0f} s.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
