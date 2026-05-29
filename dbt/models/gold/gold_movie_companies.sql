{{ config(materialized='view', alias='movie_companies') }}

select
    mc.movie_id_tmdb as movie_key,
    mc.company_id_tmdb as company_key,
    pc.company_name
from {{ ref('silver_movie_companies') }} mc
left join {{ ref('silver_production_companies') }} pc
    on mc.company_id_tmdb = pc.company_id_tmdb