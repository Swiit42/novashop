-- Type 2 : une ligne par version du produit.
select
    dbt_scd_id               as produit_sk,
    produit_id,
    libelle,
    prix,
    categorie_id,
    dbt_valid_from           as valide_du,
    dbt_valid_to             as valide_au,
    dbt_valid_to is null     as est_courant
from {{ ref('snap_produits') }}
