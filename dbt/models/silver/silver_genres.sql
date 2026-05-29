{{ config(materialized='table') }}

with source_data as (
    select
        cast(genre_id_tmdb as int64) as genre_id_tmdb,
        cast(genre_name as string) as genre_name,
        safe_cast(extraction_date as date) as extraction_date,
        safe_cast(etl_extraction_datetime as timestamp) as etl_extraction_datetime
    from {{ source('bronze', 'genres') }}
)

select *
from source_data
qualify row_number() over (
    partition by genre_id_tmdb
    order by etl_extraction_datetime desc
) = 1