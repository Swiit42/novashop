-- Type 1 : copie simple, le libellé est écrasé.
select
    categorie_id,
    libelle
from {{ source('raw', 'categories') }}
