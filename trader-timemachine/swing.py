#!/usr/bin/env python3
"""Swing replay (trader-timemachine): every past time a daily setup fired, and
what the stock did over the next N sessions. Standard library only.

The Time Machine proper replays a day trade on 5-minute bars. This is its
companion for a hold of about a week: it takes the scanner's daily setups
(breakout_20d, bull_flag, reclaim_ma20, oversold, oversold_bounce, the same
rules as trader-scanner's find_setups), walks two years of daily closes and,
for every day a setup the stock shows today also fired in the past, measures
the return N sessions later (5 by default; 21 is about a month, 63 about three).
"edge" is that median minus the median from ANY day over the same hold: a
stock in a strong trend rose after every setup, and the setup added nothing.

    python3 swing.py --symbols VLO,SLB,SN            # setups the stock shows today
    python3 swing.py --watchlist trader/watchlist.json --hold 5 --amount 50 --fee 1
    python3 swing.py --symbols VLO --setup reclaim_ma20

The round-trip fee (two orders) is taken off as a percent of --amount, so a
50 EUR position with a 1 EUR fee per order needs +4 % just to break even.
Writes trader/swing.json. Free Yahoo data, unofficial, can lag.

Past results, not predictions. Not financial advice.
"""

import argparse
import datetime as _dt
import importlib.util
import json
import os
import statistics
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CHART = "https://%s.finance.yahoo.com/v8/finance/chart/%s?range=%s&interval=1d"
UA = "Mozilla/5.0 (compatible; trader-swing/1.0)"


def _scanner():
    path = os.path.join(os.path.dirname(HERE), "trader-scanner", "scan.py")
    spec = importlib.util.spec_from_file_location("trader_scan_for_swing", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


find_setups = _scanner().find_setups


def closes_from_chart(doc):
    """Yahoo chart JSON -> [(date, close)] oldest first."""
    res = doc["chart"]["result"][0]
    q = res["indicators"]["quote"][0]["close"]
    out = []
    for ts, c in zip(res.get("timestamp") or [], q):
        if c is not None:
            out.append((_dt.datetime.fromtimestamp(ts, _dt.timezone.utc).date(), float(c)))
    return out


EXCHANGE_SUFFIX = ("HK", "DE", "AS", "PA", "MI", "L", "T", "SW", "TO", "MC", "F", "SS", "SZ", "KS", "AX")


def yahoo_symbol(sym):
    """BRK.B -> BRK-B (a US share class), but 0992.HK and ASML.AS keep their exchange suffix."""
    if "." in sym and sym.rsplit(".", 1)[1].upper() in EXCHANGE_SUFFIX:
        return sym
    return sym.replace(".", "-")


def fetch(sym, rng="2y"):
    last = None
    for host in ("query1", "query2"):
        try:
            req = urllib.request.Request(CHART % (host, yahoo_symbol(sym), rng),
                                         headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as resp:
                return closes_from_chart(json.load(resp))
        except Exception as exc:  # network or bad JSON: try the other host
            last = exc
    raise RuntimeError("no daily closes for %s: %s" % (sym, last))


def replay(closes, setup, hold=5, min_bars=30):
    """Forward returns (percent) after every past day `setup` fired, oldest first.
    The last `hold` days are left out: their outcome is not known yet."""
    c = [x for _, x in closes] if closes and isinstance(closes[0], tuple) else list(closes)
    out = []
    for i in range(min_bars, len(c) - hold):
        tags, _ = find_setups(c[:i + 1])
        if setup in tags:
            out.append((c[i + hold] / c[i] - 1) * 100)
    return out


def baseline(closes, hold=5, min_bars=30):
    """Median return over `hold` sessions from ANY day: what the stock did anyway.
    A setup only adds something when it beats this."""
    c = [x for _, x in closes] if closes and isinstance(closes[0], tuple) else list(closes)
    rets = [(c[i + hold] / c[i] - 1) * 100 for i in range(min_bars, len(c) - hold)]
    return round(statistics.median(rets), 2) if rets else None


def summarise(rets, fee_pct=0.0):
    if not rets:
        return None
    net = [r - fee_pct for r in rets]
    return {"signals": len(rets), "median_pct": round(statistics.median(rets), 2),
            "mean_pct": round(statistics.mean(rets), 2),
            "positive_pct": round(100.0 * sum(r > 0 for r in rets) / len(rets)),
            "beats_fees_pct": round(100.0 * sum(r > 0 for r in net) / len(net)),
            "worst_pct": round(min(rets), 2), "best_pct": round(max(rets), 2),
            "median_net_pct": round(statistics.median(net), 2)}


def analyse(sym, closes, hold, fee_pct, only=None):
    if len(closes) < 60:
        return {"symbol": sym, "error": "not enough history"}
    today_tags, nums = find_setups([x for _, x in closes])
    setups = [only] if only else today_tags
    base = baseline(closes, hold)
    rows = []
    for s in setups:
        st = summarise(replay(closes, s, hold), fee_pct)
        if st:
            rows.append(dict(st, setup=s, any_day_median_pct=base,
                             edge_pct=round(st["median_pct"] - base, 2) if base is not None else None))
    return {"symbol": sym, "last_close": round(closes[-1][1], 2), "date": str(closes[-1][0]),
            "today": today_tags, "rsi": round(nums["rsi"], 1) if nums["rsi"] is not None else None,
            "history": rows}


def score(row):
    """Rank: median net return, weighted by hit rate and signal count, worst case as a brake."""
    h = row.get("history") or []
    if not h:
        return -999.0
    b = max(h, key=lambda r: r["median_net_pct"])
    raw = b["median_net_pct"] + (b["beats_fees_pct"] - 50) / 25.0 + min(0.0, b["worst_pct"]) / 20.0
    return raw * min(1.0, b["signals"] / 10.0) if raw > 0 else raw


def symbols_from(a):
    if a.symbols:
        return [s.strip().upper() for s in a.symbols.split(",") if s.strip()]
    try:
        with open(a.watchlist, encoding="utf-8") as fh:
            doc = json.load(fh)
    except (OSError, ValueError):
        return []
    return [h["symbol"] for h in doc.get("hits", []) if h.get("symbol")]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--symbols", help="comma separated; default: trader/watchlist.json hits")
    ap.add_argument("--watchlist", default="trader/watchlist.json")
    ap.add_argument("--hold", type=int, default=5, help="sessions held (default 5)")
    ap.add_argument("--amount", type=float, default=50.0, help="position size, for the fee percent")
    ap.add_argument("--fee", type=float, default=1.0, help="fee per order (two orders a round trip)")
    ap.add_argument("--setup", help="replay this setup instead of today's")
    ap.add_argument("--range", default="2y")
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--pause", type=float, default=0.2)
    ap.add_argument("--out", default="trader/swing.json")
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)

    syms = symbols_from(a)
    if not syms:
        print("swing: no symbols. Pass --symbols or run /trader-scanner first.", file=sys.stderr)
        return 2
    fee_pct = 2 * a.fee / a.amount * 100 if a.amount else 0.0
    rows, notes = [], []
    for s in syms:
        try:
            rows.append(analyse(s, fetch(s, a.range), a.hold, fee_pct, a.setup))
        except RuntimeError as exc:
            notes.append(str(exc))
        time.sleep(a.pause)
    rows.sort(key=score, reverse=True)
    doc = {"created_by": "trader-timemachine/swing", "hold_sessions": a.hold,
           "round_trip_fee_pct": round(fee_pct, 2), "rows": rows, "notes": notes}
    if not a.no_write:
        os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, indent=2)
            fh.write("\n")
    if a.json:
        print(json.dumps(doc, indent=2))
        return 0
    print("Swing replay: %d-session hold, round-trip fee %.2f%% of %.0f. Past results, not predictions."
          % (a.hold, fee_pct, a.amount))
    for r in rows[:a.top]:
        if r.get("error"):
            print("  %-6s %s" % (r["symbol"], r["error"]))
            continue
        for h in r["history"] or [{"setup": "(no setup today)"}]:
            if "signals" not in h:
                print("  %-6s %9.2f  no setup today" % (r["symbol"], r["last_close"]))
                continue
            print("  %-6s %9.2f  %-16s %3d signals  median %+6.2f%%  net %+6.2f%%  up %3d%%  "
                  "beats fees %3d%%  worst %+6.2f%%  edge %+6.2f%%" % (
                      r["symbol"], r["last_close"], h["setup"], h["signals"], h["median_pct"],
                      h["median_net_pct"], h["positive_pct"], h["beats_fees_pct"], h["worst_pct"],
                      h["edge_pct"] if h.get("edge_pct") is not None else 0.0))
    for n in notes:
        print("note: " + n)
    print("Not financial advice. A setup's past is not its future.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
