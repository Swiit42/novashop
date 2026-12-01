# NovaShop – chaîne de données

Le projet est découpé en trois parties, une par journée :

| Partie | Dossier | Contenu |
|---|---|---|
| 1. Ingestion | `partie1_ingestion/` | Postgres (OLTP + OLAP), schéma OLTP, ETL 1 CSV -> OLTP, nettoyage, rejets, journal |
| 2. Entrepôt | `partie2_entrepot/` | dbt : snapshots, schéma en flocon, ETL 2 OLTP -> OLAP |
| 3. Exploitation | `partie3_exploitation/` | Airflow, alertes Slack, rôles, sauvegardes, SLA, tableau de bord |

## Démarrage

```bash
cp .env.example .env
pip install -r requirements.txt
docker compose up -d
python partie1_ingestion/etl/etl_oltp.py sources/lot1
python partie1_ingestion/etl/etl_oltp.py sources/lot2
python -m pytest partie1_ingestion/tests
```

Arborescence produite à l'exécution :

- `logs/etl_log.csv` : une ligne par fichier traité (format de la section 7 du brief)
- `rejets/<lot>/<table>_rejets.csv` : lignes rejetées, valeurs brutes + `motif`