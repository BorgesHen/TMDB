{{ config(materialized='view', alias='dm_company') }}

select
    company_id_tmdb as company_key,
    company_id_tmdb,
    company_name,
    origin_country,
    logo_path
from {{ ref('silver_production_companies') }}