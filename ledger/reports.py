from __future__ import annotations

import csv
import hashlib
from pathlib import Path
from sqlite3 import Row


def summarize_by_kind(rows: list[Row]) -> dict[str, int]:
    totals = {"income": 0, "expense": 0}
    for r in rows:
        k = r["kind"]
        if k in totals:
            totals[k] += int(r["amount_paise"])
    return totals


def category_totals(rows: list[Row], kind: str = "expense") -> dict[str, int]:
    totals: dict[str, int] = {}
    for r in rows:
        if r["kind"] != kind:
            continue
        cat = r["category"]
        totals[cat] = totals.get(cat, 0) + int(r["amount_paise"])
    return dict(sorted(totals.items(), key=lambda kv: kv[1], reverse=True))


def category_shares(totals: dict[str, int]) -> list[tuple[str, int, float]]:
    grand_total = sum(totals.values())
    if grand_total <= 0:
        return []
    return [(cat, paise, (paise / grand_total) * 100) for cat, paise in totals.items()]


def export_csv_with_digest(rows: list[Row], csv_path: Path) -> Path:
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["id", "spent_on", "kind", "category", "amount_inr", "note"])
        for r in rows:
            writer.writerow(
                [r["id"], r["spent_on"], r["kind"], r["category"], f"{r['amount_paise'] / 100:.2f}", r["note"]]
            )

    digest = hashlib.sha256(csv_path.read_bytes()).hexdigest()
    sig_path = csv_path.with_suffix(csv_path.suffix + ".sha256")
    sig_path.write_text(f"{digest}  {csv_path.name}\n", encoding="utf-8")
    return sig_path