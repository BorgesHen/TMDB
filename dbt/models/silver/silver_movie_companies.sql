{{ config(materialized='table') }}

select distinct
    cast(movie_id_tmdb as int64) as movie_id_tmdb,
    safe_cast(company.element.id as int64) as company_id_tmdb
from {{ ref('silver_movie_details') }}
cross join unnest(production_companies.list) as company
where company.element.id is not null