# NovaShop – chaîne de données

| Partie | Dossier | Contenu |
|---|---|---|
| 1. Ingestion | `ingestion/` | Postgres (OLTP + OLAP), schéma OLTP, ETL 1 CSV -> OLTP, nettoyage, rejets, journal |
| 2. Entrepôt | `entrepot/` | ETL 2 OLTP -> OLAP, dbt : snapshots, schéma en flocon |

## Démarrage

```bash
cp .env.example .env
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
docker compose up -d

.venv/Scripts/python ingestion/etl/etl_oltp.py sources/lot1
.venv/Scripts/python entrepot/etl_olap.py
.venv/Scripts/python ingestion/etl/etl_oltp.py sources/lot2
.venv/Scripts/python entrepot/etl_olap.py
```

Lancer l'ETL 2 après chaque lot : c'est ce qui crée une version dans les snapshots.

## Résultats

- `logs/etl_log.csv` : une ligne par étape (format de la section 7 du brief)
- `rejets/<lot>/<table>_rejets.csv` : lignes rejetées avec leur `motif`
