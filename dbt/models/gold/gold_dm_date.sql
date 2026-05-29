{{ config(materialized='view', alias='dm_date') }}

select distinct
    release_date as date_key,
    release_date as full_date,
    extract(year from release_date) as year,
    extract(quarter from release_date) as quarter,
    extract(month from release_date) as month,
    format_date('%B', release_date) as month_name,
    extract(day from release_date) as day,
    cast(floor(extract(year from release_date) / 10) * 10 as int64) as decade
from {{ ref('silver_movie_details') }}
where release_date is not null