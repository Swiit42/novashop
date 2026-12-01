"""Charge un lot de CSV dans la base OLTP.

Usage : python ingestion/etl/etl_oltp.py sources/lot1
"""
import argparse
import csv
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import psycopg2
from dotenv import load_dotenv
from psycopg2.extras import execute_values

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nettoyage as n  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_SQL = ROOT / "ingestion" / "sql" / "oltp_schema.sql"
LOG_FILE = ROOT / "logs" / "etl_log.csv"
REJECTS_DIR = ROOT / "rejets"
DEFAULT_PIPELINE = "novashop_etl_oltp"

LOG_COLUMNS = ["date_traitement", "pipeline", "etape", "fichier_entree", "cible",
               "heure_debut", "heure_fin", "duree_s", "lignes_traitees",
               "lignes_rejetees", "statut", "message"]

# Ordre des clés étrangères.
TABLES = ["categories", "clients", "produits", "ventes"]
KEYS = {"categories": "categorie_id", "clients": "client_id",
        "produits": "produit_id", "ventes": "vente_id"}


def connect():
    load_dotenv(ROOT / ".env")
    return psycopg2.connect(
        host=os.getenv("OLTP_HOST", "localhost"),
        port=os.getenv("OLTP_PORT", "5440"),
        dbname=os.getenv("OLTP_DB", "oltp"),
        user=os.getenv("OLTP_USER", "postgres"),
        password=os.getenv("OLTP_PASSWORD") or None,
    )


def apply_schema(conn):
    with conn, conn.cursor() as cur:
        cur.execute(SCHEMA_SQL.read_text(encoding="utf-8"))


def write_log(row: dict):
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    is_new = not LOG_FILE.exists()
    with LOG_FILE.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=LOG_COLUMNS)
        if is_new:
            w.writeheader()
        w.writerow(row)


def upsert(cur, table, df, insert_only=False) -> int:
    """Insère ou met à jour. Une ligne inchangée n'est pas réécrite."""
    if df.empty:
        return 0
    key = KEYS[table]
    columns = list(df.columns)
    rows = df.astype(object).where(df.notna(), None).values.tolist()
    if insert_only:
        conflict = f"ON CONFLICT ({key}) DO NOTHING"
    else:
        business = [c for c in columns if c not in (key, "date_traitement")]
        updates = ", ".join(f"{c} = EXCLUDED.{c}" for c in business + ["date_traitement"])
        before = ", ".join(f"t.{c}" for c in business)
        after = ", ".join(f"EXCLUDED.{c}" for c in business)
        conflict = f"ON CONFLICT ({key}) DO UPDATE SET {updates} WHERE ({before}) IS DISTINCT FROM ({after})"
    sql = f"INSERT INTO oltp.{table} AS t ({', '.join(columns)}) VALUES %s {conflict}"
    execute_values(cur, sql, rows, page_size=len(rows))
    return cur.rowcount


def _clean(cur, table, raw):
    if table == "categories":
        return n.clean_categories(raw)
    if table == "clients":
        return n.clean_clients(raw)
    if table == "produits":
        cur.execute("SELECT categorie_id FROM oltp.categories")
        return n.clean_products(raw, {r[0] for r in cur.fetchall()})
    cur.execute("SELECT client_id FROM oltp.clients")
    clients = {r[0] for r in cur.fetchall()}
    cur.execute("SELECT produit_id, prix FROM oltp.produits")
    prices = {pid: float(p) for pid, p in cur.fetchall()}
    return n.clean_sales(raw, clients, prices)


def run_step(conn, batch_dir, table, pipeline=DEFAULT_PIPELINE, step=None):
    batch_dir = Path(batch_dir)
    path = batch_dir / f"{table}.csv"
    try:
        input_file = path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        input_file = str(path)
    start = datetime.now()
    t0 = time.perf_counter()
    row = {"date_traitement": start.isoformat(timespec="seconds"), "pipeline": pipeline,
           "etape": step or f"load_{table}", "fichier_entree": input_file,
           "cible": f"oltp.{table}", "heure_debut": start.isoformat(timespec="seconds"),
           "lignes_traitees": 0, "lignes_rejetees": 0}

    def finish(status, message):
        row.update(heure_fin=datetime.now().isoformat(timespec="seconds"),
                   duree_s=round(time.perf_counter() - t0, 3), statut=status, message=message)
        write_log(row)
        print(f"[{status:5}] {table:10} {message}")

    if not path.exists():
        finish("skip", f"fichier absent : {input_file}")
        return row

    try:
        raw = n.read_csv(path)
        with conn, conn.cursor() as cur:
            clean, rejects = _clean(cur, table, raw)
            clean["date_traitement"] = start
            written = upsert(cur, table, clean, insert_only=(table == "ventes"))

        out_dir = REJECTS_DIR / batch_dir.name
        out_dir.mkdir(parents=True, exist_ok=True)
        rejects.assign(date_traitement=start).to_csv(out_dir / f"{table}_rejets.csv", index=False)

        row.update(lignes_traitees=len(raw), lignes_rejetees=len(rejects))
        finish("ok", f"{len(raw)} lues, {len(clean)} valides, {written} insérées ou modifiées, "
                     f"{len(clean) - written} inchangées, {len(rejects)} rejetées")
    except Exception as e:  # on note l'erreur puis on la relance
        finish("error", f"{type(e).__name__}: {e}".replace("\n", " "))
        raise
    return row


def load_batch(batch_dir, pipeline=DEFAULT_PIPELINE):
    conn = connect()
    try:
        apply_schema(conn)
        for table in TABLES:
            run_step(conn, batch_dir, table, pipeline)
    finally:
        conn.close()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="ETL 1 : CSV -> OLTP")
    parser.add_argument("batch_dir", help="ex. sources/lot1")
    load_batch(parser.parse_args().batch_dir)
