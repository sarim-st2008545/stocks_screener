"""Daily Orbit job: python -m src.orbit.run [--no-notify] [--db PATH]
Scheduled in .github/workflows/daily_market_scanner.yml after the 4 PM New York close."""
from __future__ import annotations
import argparse
import json
import traceback
from pathlib import Path

from src.orbit import engine, notify


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Run the Orbit daily engine")
    ap.add_argument("--no-notify", action="store_true", help="do not send Telegram messages")
    ap.add_argument("--db", type=Path, default=None, help="SQLite path (ignored when DATABASE_URL is set)")
    a = ap.parse_args(argv)
    try:
        results = engine.run(db_path=a.db)
    except Exception as e:
        traceback.print_exc()
        if not a.no_notify:
            notify.send_error(f"{type(e).__name__}: {e}")
        return 1
    if not results:
        print("Orbit: nothing to do (latest close already processed or market not closed yet).")
        return 0
    for r in results:
        print(json.dumps({k: r[k] for k in ("date", "rebalance", "selection", "equity")} |
                         {"gear": r["gear"]["gear"], "signals": [(s["action"], s["ticker"], round(s["target_weight"], 4)) for s in r["signals"]],
                          "fills": len(r["fills"])}, default=str))
    if not a.no_notify:
        print("Telegram messages sent:", notify.send(results))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
