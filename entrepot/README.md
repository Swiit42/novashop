# Partie 2 – Entrepôt (OLAP)

`etl_olap.py` fait trois étapes, chacune écrite dans `logs/etl_log.csv` :

1. Copie des 4 tables `oltp.*` dans `olap.raw.*` (les deux bases sont séparées, dbt ne lit qu'une base).
2. `dbt snapshot` : `snapshots.snap_clients` et `snapshots.snap_produits`, stratégie `check` sur les colonnes métier.
3. `dbt run` : le flocon dans le schéma `marts`.

| Table | Type | Source |
|---|---|---|
| `dim_client` | type 2, `client_sk` = `dbt_scd_id` | `snap_clients` |
| `dim_produit` | type 2, `produit_sk` = `dbt_scd_id` | `snap_produits` |
| `dim_categorie` | type 1 | `raw.categories` |
| `dim_date` | un jour par ligne, `date_id` = AAAAMMJJ | `raw.ventes` |
| `fct_ventes` | incrémental, version courante client et produit | `raw.ventes` |

## Volumes obtenus

| Table | Après lot 1 | Après lot 2 |
|---|---|---|
| dim_client | 500 | 595 |
| dim_produit | 80 | 95 |
| dim_categorie | 8 | 9 |
| fct_ventes | 0 | 5000 |

Relancer `etl_olap.py` sans nouveau lot ne change rien.
