"""Charge l'OLTP dans l'OLAP puis lance dbt (snapshots + modèles).

Usage : python entrepot/etl_olap.py
"""
import io
import sys
import time
from datetime import datetime
from pathlib import Path

from dbt.cli.main import dbtRunner

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingestion" / "etl"))
from etl_oltp import TABLES, connect, write_log  # noqa: E402

RAW_SCHEMA_SQL = ROOT / "entrepot" / "sql" / "raw_schema.sql"
DBT_DIR = ROOT / "entrepot" / "dbt"
DEFAULT_PIPELINE = "novashop_etl_olap"


def logged(pipeline, step, source, target, action):
    """Lance action() et écrit une ligne dans le journal. action renvoie (traitees, message)."""
    start = datetime.now()
    t0 = time.perf_counter()
    row = {"date_traitement": start.isoformat(timespec="seconds"), "pipeline": pipeline,
           "etape": step, "fichier_entree": source, "cible": target,
           "heure_debut": start.isoformat(timespec="seconds"),
           "lignes_traitees": 0, "lignes_rejetees": 0}

    def finish(status, message):
        row.update(heure_fin=datetime.now().isoformat(timespec="seconds"),
                   duree_s=round(time.perf_counter() - t0, 3), statut=status, message=message)
        write_log(row)
        print(f"[{status:5}] {step:16} {message}")

    try:
        row["lignes_traitees"], message = action()
        finish("ok", message)
    except Exception as e:  # on note l'erreur puis on la relance
        finish("error", f"{type(e).__name__}: {e}".replace("\n", " "))
        raise
    return row


def copy_table(oltp, olap, table):
    """Remplace raw.<table> par le contenu de oltp.<table>."""
    buffer = io.StringIO()
    with oltp.cursor() as cur:
        cur.copy_expert(f"COPY oltp.{table} TO STDOUT", buffer)
    buffer.seek(0)
    with olap.cursor() as cur:
        cur.execute(f"TRUNCATE raw.{table}")
        cur.copy_expert(f"COPY raw.{table} FROM STDIN", buffer)
        return cur.rowcount, f"{cur.rowcount} lignes copiées"


def dbt(command):
    """Lance une commande dbt et lève une erreur si elle échoue."""
    res = dbtRunner().invoke([command, "--project-dir", str(DBT_DIR), "--profiles-dir", str(DBT_DIR)])
    if not res.success:
        raise RuntimeError(f"dbt {command} en échec : {res.exception or 'voir entrepot/dbt/logs'}")
    return len(res.result), f"dbt {command} : {len(res.result)} objets construits"


def load_warehouse(pipeline=DEFAULT_PIPELINE):
    oltp, olap = connect("OLTP"), connect("OLAP")
    try:
        # Une seule transaction OLAP : dbt voit toujours un état complet.
        with olap:
            with olap.cursor() as cur:
                cur.execute(RAW_SCHEMA_SQL.read_text(encoding="utf-8"))
            for table in TABLES:
                logged(pipeline, f"copy_{table}", f"oltp.{table}", f"raw.{table}",
                       lambda t=table: copy_table(oltp, olap, t))
    finally:
        oltp.close()
        olap.close()

    logged(pipeline, "dbt_snapshot", "raw", "snapshots", lambda: dbt("snapshot"))
    logged(pipeline, "dbt_run", "raw, snapshots", "marts", lambda: dbt("run"))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    load_warehouse()
