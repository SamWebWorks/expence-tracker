# Expense Tracker (CLI Ledger)

A lightweight Python command-line expense tracker built with the Python standard library and SQLite.

## Features
- Add expenses with exact decimal-to-paise rounding (avoids floating-point drift)
- List recorded expenses and filter by month (`YYYY-MM`)
- View category-wise and total spending summaries
- Export records to CSV along with a SHA-256 checksum file (`.sha256`)
- Create safe SQLite online backups using WAL mode

## Project Structure
```text
expense-tracker/
├── ledger/
│   ├── __init__.py
│   ├── db.py
│   ├── reports.py
│   └── cli.py
├── .gitignore
└── README.md
```