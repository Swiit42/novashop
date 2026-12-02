-- Type 2 : une ligne par version du client.
select
    dbt_scd_id               as client_sk,
    client_id,
    nom,
    prenom,
    email,
    telephone,
    adresse,
    ville,
    code_postal,
    date_naissance,
    dbt_valid_from           as valide_du,
    dbt_valid_to             as valide_au,
    dbt_valid_to is null     as est_courant
from {{ ref('snap_clients') }}
