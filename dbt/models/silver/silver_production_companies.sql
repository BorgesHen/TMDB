{{ config(materialized='table') }}

select distinct
    safe_cast(company.element.id as int64) as company_id_tmdb,
    cast(company.element.name as string) as company_name,
    cast(company.element.origin_country as string) as origin_country,
    cast(company.element.logo_path as string) as logo_path
from {{ ref('silver_movie_details') }}
cross join unnest(production_companies.list) as company
where company.element.id is not null