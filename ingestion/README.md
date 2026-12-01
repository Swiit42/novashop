# Partie 1 – Ingestion (ETL 1 : CSV -> OLTP)

## Fichiers

- `sql/initdb/01_create_databases.sql` : crée la base `olap` au premier démarrage du conteneur (la base `oltp` vient de `POSTGRES_DB`).
- `sql/oltp_schema.sql` : schéma `oltp` (types, clés primaires et étrangères, contraintes CHECK). Idempotent, rejoué au début de chaque chargement.
- `etl/nettoyage.py` : règles de nettoyage, fonctions pures (DataFrame brut -> propres, rejets).
- `etl/etl_oltp.py` : connexion, upsert, rejets, journal. Une étape par table, dans l'ordre des clés étrangères : categories, clients, produits, ventes.
- `tests/test_nettoyage.py` : tests des règles.

## Règles appliquées

| Table | Règle |
|---|---|
| toutes | lecture en texte (`06000` garde son 0), espaces superflus retirés, `date_traitement` = heure réelle du traitement |
| toutes | doublon de clé : on garde la ligne au `updated_at` le plus récent, l'autre part en rejet |
| categories | libellé nettoyé et non vide |
| clients | nom en MAJUSCULES, prénom avec initiales majuscules, e-mail en minuscules puis format vérifié, téléphone vide -> NULL, code postal = 5 chiffres, `date_naissance` en date, `updated_at` en timestamp |
| produits | prix décimal à 2 chiffres et > 0, catégorie existante dans `oltp.categories` |
| ventes | client et produit existants, quantité entière > 0, date valide et pas dans le futur, `montant = quantite x prix` (tolérance 0,01) |

Chargement :

- categories, clients, produits : `INSERT ... ON CONFLICT DO UPDATE`, seulement si une valeur métier a changé. Une ligne identique n'est pas réécrite et garde donc le `date_traitement` du lot où elle est entrée ou a changé. Le `updated_at` du fichier est conservé.
- ventes : insertion seule, `ON CONFLICT DO NOTHING`. Relancer un lot n'ajoute rien.

Une ligne invalide ne fait jamais planter l'étape : elle va dans `rejets/` avec son motif et est comptée dans `lignes_rejetees`. Une vraie erreur (base injoignable, etc.) écrit une ligne `error` dans le journal puis remonte l'exception, pour qu'Airflow marque la tâche en échec.

## Résultats constatés

| Lot | categories | clients | produits | ventes |
|---|---|---|---|---|
| 1 | 8 insérées | 500 insérés, 2 doublons rejetés | 80 insérés | skip (pas de fichier) |
| 2 | 1 renommée + 1 nouvelle | 50 nouveaux + 45 modifiés, 3 doublons rejetés | 5 nouveaux + 10 recatégorisés | 5000 insérées, 0 rejet |
| 2 relancé | 0 écriture | 0 écriture | 0 écriture | 0 insertion |

## Pour Airflow (partie 3)

```python
from etl_oltp import connect, run_step
run_step(conn, "sources/lot2", "clients", pipeline=dag_id, step=task_id)
```

Si `OLTP_PASSWORD` est vide, libpq lit le mot de passe dans `~/.pgpass`.
