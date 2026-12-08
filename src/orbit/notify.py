"""Telegram messages for Orbit (uses the existing notifier's sender and bot settings)."""
from __future__ import annotations
from src.notifier import PORTAL_URL, send_telegram_message

ACTION_ICON = {"BUY": "🟢 BUY", "ADD": "🟢 ADD", "TRIM": "🟠 TRIM", "SELL": "🔴 SELL"}
REASON = {"START": "Forward test start", "MONTHLY_REBALANCE": "Monthly rebalance",
          "GEAR_UP": "Gravity gear went up", "GEAR_DOWN": "Gravity gear went down"}


def _gear_txt(g: dict) -> str:
    third = {0: "0", 1: "1/3", 2: "2/3", 3: "3/3"}[round(g["gear"] * 3)]
    return (f"*Gravity gear: {third}*  "
            f"{'✅' if g['spx_ok'] else '❌'} S&P>200d  {'✅' if g['dxy_ok'] else '❌'} Dollar<200d  {'✅' if g['yield_ok'] else '❌'} No yield shock")


def format_day(res: dict) -> str | None:
    if not res["signals"] and not res["rebalance"]:
        return None
    sig = res["signals"]
    lines = [f"🪐 *ORBIT* · close of {res['date']}"]
    if sig:
        lines.append(f"Orders for the *{sig[0]['exec_date']} open* · {REASON.get(sig[0]['reason'], sig[0]['reason'])}")
    else:
        lines.append("Monthly rebalance: no changes needed")
    lines.append(_gear_txt(res["gear"]))
    lines.append("")
    for s in sorted(sig, key=lambda s: ("SELL TRIM ADD BUY".split().index(s["action"]), s["ticker"])):
        lines.append(f"{ACTION_ICON[s['action']]} `{s['ticker']:<5}` {100*s['prev_weight']:4.1f}% → *{100*s['target_weight']:.1f}%* of account")
    if res["rebalance"] and res.get("ranking"):
        top = sorted([r for r in res["ranking"] if r.get("rank")], key=lambda r: r["rank"])
        held = [f"{r['ticker']} {100*r['revenue_growth']:+.0f}%" for r in top if r["selected"]]
        lines += ["", "*Holding (revenue growth, last fiscal year):*", ", ".join(held)]
    lines += ["", f"Paper account: *${res['equity']:,.0f}* · invested {100*res['invested']/res['equity']:.0f}%" if res["equity"] else "",
              f"[Open portal]({PORTAL_URL})"]
    return "\n".join(l for l in lines if l is not None)


def send(results: list[dict]) -> int:
    sent = 0
    for res in results[-1:]:          # only the latest day; older catch-up days are already stale
        msg = format_day(res)
        if msg and send_telegram_message(msg):
            sent += 1
    return sent


def send_error(err: str) -> bool:
    return send_telegram_message(f"⚠️ *ORBIT run failed*\n`{err[:3500]}`")
