from __future__ import annotations

import argparse
import re
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

from .db import add_entry, backup_db, list_entries
from .reports import category_shares, category_totals, export_csv_with_digest, summarize_by_kind

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DEFAULT_DB = Path("data/ledger.db")


def parse_inr_to_paise(raw: str) -> int:
    try:
        val = Decimal(raw.strip())
    except InvalidOperation as exc:
        raise ValueError("Amount must be a valid number") from exc
    if not val.is_finite() or val <= 0:
        raise ValueError("Amount must be greater than zero")
    # Integer paise avoids float rounding drift on statements.
    return int((val * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def parse_date_iso(raw: str) -> str:
    if not DATE_RE.match(raw):
        raise ValueError("Use YYYY-MM-DD date format")
    date.fromisoformat(raw)
    return raw


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="ledger", description="Local expense ledger")
    p.add_argument("--db", type=Path, default=DEFAULT_DB)
    sub = p.add_subparsers(dest="cmd", required=True)

    add_p = sub.add_parser("add")
    add_p.add_argument("amount")
    add_p.add_argument("category")
    add_p.add_argument("--type", dest="kind", choices=["expense", "income"], default="expense")
    add_p.add_argument("--date", dest="spent_on", default=date.today().isoformat())
    add_p.add_argument("--note", default="")

    ls_p = sub.add_parser("list")
    ls_p.add_argument("--month", help="YYYY-MM")

    sum_p = sub.add_parser("summary")
    sum_p.add_argument("--month", help="YYYY-MM")

    exp_p = sub.add_parser("export")
    exp_p.add_argument("out", type=Path)
    exp_p.add_argument("--month", help="YYYY-MM")

    bak_p = sub.add_parser("backup")
    bak_p.add_argument("out", type=Path)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.cmd == "add":
            paise = parse_inr_to_paise(args.amount)
            spent_on = parse_date_iso(args.spent_on)
            row_id = add_entry(args.db, spent_on, args.category, paise, args.note, kind=args.kind)
            print(f"saved #{row_id} ({args.kind})")
        elif args.cmd == "list":
            rows = list_entries(args.db, args.month)
            if not rows:
                print("No records found.")
                return 0
            for r in rows:
                tag = "IN " if r["kind"] == "income" else "OUT"
                print(
                    f"{r['id']:>3} | {r['spent_on']} | {tag} | {r['category']:<12} | "
                    f"{r['amount_paise']/100:8.2f} | {r['note']}"
                )
        elif args.cmd == "summary":
            rows = list_entries(args.db, args.month)
            if not rows:
                print("No records found.")
                return 0
            by_kind = summarize_by_kind(rows)
            income = by_kind["income"]
            expense = by_kind["expense"]
            balance = income - expense

            print(f"Income  : {income/100:>10,.2f}")
            print(f"Expense : {expense/100:>10,.2f}")
            print(f"Balance : {balance/100:>10,.2f}")

            shares = category_shares(category_totals(rows, kind="expense"))
            if shares:
                print()
                print(f"{'Category':<14} {'Amount (INR)':>12} {'Share':>8}")
                print("-" * 36)
                for cat, paise, pct in shares:
                    print(f"{cat:<14} {paise/100:>12,.2f} {pct:>7.1f}%")
                print("-" * 36)
                print(f"{'TOTAL EXP':<14} {expense/100:>12,.2f} {'100.0%':>8}")
        elif args.cmd == "export":
            sig = export_csv_with_digest(list_entries(args.db, args.month), args.out)
            print(f"wrote {args.out} and {sig}")
        elif args.cmd == "backup":
            backup_db(args.db, args.out)
            print(f"snapshot -> {args.out}")
    except ValueError as exc:
        print(f"input error: {exc}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())