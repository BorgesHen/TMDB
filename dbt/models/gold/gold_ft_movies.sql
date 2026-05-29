{{ config(materialized='view', alias='ft_movies') }}

select
    movie_id_tmdb as movie_key,
    release_date as release_date_key,
    budget,
    revenue,
    revenue - budget as profit,
    runtime,
    popularity,
    vote_average,
    vote_count,
    1 as movie_count
from {{ ref('silver_movie_details') }}