"""Lote diário do redator de relatórios: python -m app.jobs.daily_reports (agende num cron às 6h)."""

from app.agents.redator import run_daily
from app.db import SessionLocal


def main() -> None:
    with SessionLocal() as db:
        print(run_daily(db))


if __name__ == "__main__":
    main()
