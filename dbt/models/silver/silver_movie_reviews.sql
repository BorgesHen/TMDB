{{ config(materialized='table') }}

with source_data as (
    select
        cast(review_id as string) as review_id,
        cast(movie_id_tmdb as int64) as movie_id_tmdb,
        cast(author as string) as author,
        cast(author_name as string) as author_name,
        cast(author_username as string) as author_username,
        cast(author_avatar_path as string) as author_avatar_path,
        cast(author_rating as float64) as author_rating,
        cast(content as string) as content,
        safe_cast(created_at as timestamp) as created_at,
        safe_cast(updated_at as timestamp) as updated_at,
        cast(url as string) as url,
        cast(source_page as int64) as source_page,
        cast(api_total_pages as int64) as api_total_pages,
        cast(api_total_results as int64) as api_total_results,
        safe_cast(extraction_date as date) as extraction_date,
        safe_cast(etl_extraction_datetime as timestamp) as etl_extraction_datetime,
        cast(raw_payload as string) as raw_payload
    from {{ source('bronze', 'movie_reviews') }}
)

select *
from source_data
qualify row_number() over (
    partition by review_id
    order by etl_extraction_datetime desc
) = 1