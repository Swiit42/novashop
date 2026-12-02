-- Un jour par ligne entre la première et la dernière vente.
with bornes as (
    select min(date_vente) as debut, max(date_vente) as fin
    from {{ source('raw', 'ventes') }}
)
select
    to_char(jour, 'YYYYMMDD')::int     as date_id,
    jour::date                         as date_complete,
    extract(year from jour)::int       as annee,
    extract(quarter from jour)::int    as trimestre,
    extract(month from jour)::int      as mois,
    extract(isodow from jour)::int     as jour_semaine  -- 1 = lundi
from bornes,
     generate_series(bornes.debut, bornes.fin, interval '1 day') as jour
