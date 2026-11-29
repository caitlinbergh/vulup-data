"""Checks forecast.json before it is pushed. The website runs the same checks and
ignores any file that fails them, so a file that passes here is one the site will publish.

    python3 tools/check.py forecast.json
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

FUELS = ["p93", "p95", "d500", "d50", "ip"]
TOP_KEYS = ["schema_version", "status", "updated", "checked_at", "last_run_summary", "period", "fuels",
            "official", "domestic_note", "data_notes", "calibration", "market", "history", "sources"]
PERIOD_KEYS = ["adjustment_month", "adjustment_date", "previous_adjustment_date", "window_start", "window_end",
               "announce_window", "trading_days", "days_known", "cef_data_date", "cef_label", "mid"]
FUEL_KEYS = ["name", "short", "avg", "latest", "coastal", "inland", "bfp", "dom", "wholesale"]


# ---------- validation (STEP 7 of the task prompt, plus the shape the page needs) ----------
def _int_or_none(v) -> bool:
    return v is None or (isinstance(v, int) and not isinstance(v, bool) and -2000 <= v <= 2000)


def _price_ok(v) -> bool:
    return v is None or (isinstance(v, (int, float)) and not isinstance(v, bool) and 10 <= v <= 60)


def _date(v) -> dt.date | None:
    try:
        return dt.date.fromisoformat(str(v))
    except ValueError:
        return None


def validate(d) -> list[str]:
    e: list[str] = []
    if not isinstance(d, dict):
        return ["document is not a JSON object"]
    e += [f"missing top-level key: {k}" for k in TOP_KEYS if k not in d]
    if e:
        return e
    if d["status"] not in ("forecast", "awaiting_data", "announced"):
        e.append(f"status must be forecast, awaiting_data or announced, not {d['status']!r}")
    try:
        dt.datetime.fromisoformat(str(d["checked_at"]).replace("Z", "+00:00"))
    except ValueError:
        e.append("checked_at is not an ISO 8601 time")
    p = d["period"]
    e += [f"missing period.{k}" for k in PERIOD_KEYS if k not in p]
    adj = _date(p.get("adjustment_date"))
    if not adj:
        e.append("period.adjustment_date is not a date")
    elif adj.weekday() != 2:
        e.append(f"period.adjustment_date {adj} is not a Wednesday")
    for k in ("previous_adjustment_date", "window_start", "window_end"):
        if p.get(k) is not None and not _date(p[k]):
            e.append(f"period.{k} is not a date")
    td, dk = p.get("trading_days"), p.get("days_known")
    if not (isinstance(td, int) and 1 <= td <= 30):
        e.append("period.trading_days must be an integer from 1 to 30")
    if not (isinstance(dk, int) and dk >= 0 and isinstance(td, int) and dk <= td):
        e.append("period.days_known must be an integer from 0 to trading_days")
    if p.get("cef_data_date") is not None and not _date(p["cef_data_date"]):
        e.append("period.cef_data_date is not a date")
    mid = p.get("mid")
    if mid is not None and not (isinstance(mid, dict) and _int_or_none(mid.get("p95")) and _int_or_none(mid.get("d"))):
        e.append("period.mid must be null or {p95, d, date} with integer cents")
    f = d["fuels"]
    for fid in FUELS:
        if fid not in f:
            e.append(f"missing fuels.{fid}")
            continue
        x = f[fid]
        e += [f"missing fuels.{fid}.{k}" for k in FUEL_KEYS if k not in x]
        for k in ("avg", "latest", "dom"):
            if not _int_or_none(x.get(k)):
                e.append(f"fuels.{fid}.{k} must be an integer from -2000 to 2000 or null")
        for k in ("coastal", "inland"):
            if not _price_ok(x.get(k)):
                e.append(f"fuels.{fid}.{k} must be a price from 10 to 60 or null")
    o = d["official"]
    if not (isinstance(o, dict) and isinstance(o.get("announced"), bool)):
        e.append("official must be an object with announced true or false")
    elif o["announced"]:
        ch = o.get("changes")
        if not isinstance(ch, dict) or not all(_int_or_none(ch.get(k)) for k in FUELS):
            e.append("official.changes must give integer cents for every fuel")
    h = d["history"]
    if not isinstance(h, list) or len(h) > 24:
        e.append("history must be a list of at most 24 entries")
    else:
        for i, row in enumerate(h):
            if not all(_int_or_none(row.get(k)) for k in ("p95_mid", "p95_final", "d_mid", "d_final")):
                e.append(f"history[{i}] values must be integers from -2000 to 2000 or null")
    if not isinstance(d["data_notes"], list) or len(d["data_notes"]) > 5:
        e.append("data_notes must be a list of at most 5 notes")
    for i, s in enumerate(d["sources"] if isinstance(d["sources"], list) else []):
        if not (isinstance(s, dict) and str(s.get("url", "")).startswith("https://")):
            e.append(f"sources[{i}] needs an https url")
    m = d["market"]
    if not isinstance(m, dict):
        e.append("market must be an object")
    if len(json.dumps(d)) > 64000:
        e.append("document is larger than 64 KB")
    return e


def main() -> int:
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "forecast.json")
    try:
        text = path.read_text(encoding="utf-8")
        doc = json.loads(text)
    except (OSError, json.JSONDecodeError) as ex:
        print(f"INVALID: cannot read {path}: {ex}")
        return 2
    errs = validate(doc)
    if "—" in json.dumps(doc, ensure_ascii=False):
        errs.append("text contains an em dash; use a comma, colon or full stop instead")
    if errs:
        print("INVALID:\n  " + "\n  ".join(errs))
        return 2
    print("valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
