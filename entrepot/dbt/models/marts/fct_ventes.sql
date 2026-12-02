-- Incrémental : seules les ventes absentes sont ajoutées.
-- Chaque vente pointe vers la version courante du client et du produit.
{{ config(materialized='incremental', unique_key='vente_id') }}

select
    v.vente_id,
    c.client_sk,
    p.produit_sk,
    to_char(v.date_vente, 'YYYYMMDD')::int  as date_id,
    v.quantite,
    v.montant
from {{ source('raw', 'ventes') }} v
join {{ ref('dim_client') }} c  on c.client_id = v.client_id and c.est_courant
join {{ ref('dim_produit') }} p on p.produit_id = v.produit_id and p.est_courant
{% if is_incremental() %}
where not exists (select 1 from {{ this }} f where f.vente_id = v.vente_id)
{% endif %}
