{{ config(materialized='table') }}

with source_data as (
    select
        cast(movie_id_tmdb as int64) as movie_id_tmdb,
        cast(imdb_id as string) as imdb_id,
        cast(title as string) as title,
        cast(original_title as string) as original_title,
        cast(original_language as string) as original_language,
        cast(overview as string) as overview,
        cast(poster_path as string) as poster_path,
        cast(backdrop_path as string) as backdrop_path,
        cast(homepage as string) as homepage,
        cast(tagline as string) as tagline,
        cast(status as string) as status,
        safe_cast(release_date as date) as release_date,
        cast(runtime as int64) as runtime,
        cast(budget as numeric) as budget,
        cast(revenue as numeric) as revenue,
        cast(popularity as float64) as popularity,
        cast(vote_average as float64) as vote_average,
        cast(vote_count as int64) as vote_count,
        cast(adult as bool) as adult,
        cast(video as bool) as video,
        genres,
        production_companies,
        production_countries,
        spoken_languages,
        safe_cast(extraction_date as date) as extraction_date,
        safe_cast(etl_extraction_datetime as timestamp) as etl_extraction_datetime,
        cast(raw_payload as string) as raw_payload
    from {{ source('bronze', 'movie_details') }}
)

select *
from source_data
qualify row_number() over (
    partition by movie_id_tmdb
    order by etl_extraction_datetime desc
) = 1