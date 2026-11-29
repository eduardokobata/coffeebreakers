"""python -m app.seed [--reset] [--sem-historico]"""

import argparse
import time

from app.db import SessionLocal, create_schema, drop_schema
from app.seed.run import seed_all


def main() -> None:
    parser = argparse.ArgumentParser(description="Carrega o seed sintético da PoC")
    parser.add_argument("--reset", action="store_true", help="apaga e recria todas as tabelas")
    parser.add_argument("--sem-historico", action="store_true", help="não simula histórico de estudo")
    args = parser.parse_args()
    if args.reset:
        drop_schema()
    create_schema()
    started = time.time()
    with SessionLocal() as db:
        summary = seed_all(db, simulate=not args.sem_historico)
    print(f"Seed carregado em {time.time() - started:.1f}s: {summary}")


if __name__ == "__main__":
    main()
