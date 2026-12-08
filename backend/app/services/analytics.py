from collections import defaultdict
from datetime import date
from decimal import Decimal

ZERO = Decimal("0.00")


def _months(start: date, end: date):
    y, m = start.year, start.month
    while (y, m) <= (end.year, end.month):
        yield f"{y:04d}-{m:02d}"
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def _growth(cur: Decimal, prev: Decimal):
    return None if prev == 0 else float((cur - prev) / prev * 100)


def compute(rows, names: dict, start: date, end: date):
    """rows: iterable of (transaction_date, amount, source_id). Zero-income months ARE included
    in the monthly average and in highest/lowest month."""
    monthly = {m: ZERO for m in _months(start, end)}
    by_src, src_month, yearly = defaultdict(lambda: ZERO), defaultdict(lambda: defaultdict(lambda: ZERO)), defaultdict(lambda: ZERO)
    total, count = ZERO, 0
    for d, amt, sid in rows:
        key = f"{d.year:04d}-{d.month:02d}"
        monthly[key] += amt; by_src[sid] += amt; src_month[sid][key] += amt
        yearly[d.year] += amt; total += amt; count += 1
    mlist = [{"month": k, "total": v} for k, v in monthly.items()]
    best = max(mlist, key=lambda x: x["total"]) if count else None
    worst = min(mlist, key=lambda x: x["total"]) if mlist and count else None
    srcs = sorted(
        ({"source_id": str(s), "name": names.get(s, "Unknown"), "total": t,
          "percentage": float(t / total * 100) if total else 0.0,
          "monthly": dict(src_month[s])} for s, t in by_src.items()),
        key=lambda x: x["total"], reverse=True)
    mom = [{"month": mlist[i]["month"], "growth_pct": _growth(mlist[i]["total"], mlist[i - 1]["total"])}
           for i in range(1, len(mlist))]
    ys = sorted(yearly)
    yoy = [{"year": y, "total": yearly[y], "growth_pct": _growth(yearly[y], yearly.get(y - 1, ZERO))} for y in ys]
    return {"total": total, "count": count,
            "average_monthly": (total / len(mlist)).quantize(Decimal("0.01")) if mlist else ZERO,
            "monthly": mlist, "highest_month": best, "lowest_month": worst,
            "sources": srcs, "top_source": srcs[0] if srcs else None,
            "month_over_month": mom, "yearly": yoy}
