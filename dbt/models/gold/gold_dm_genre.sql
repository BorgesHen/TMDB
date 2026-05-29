{{ config(materialized='view', alias='dm_genre') }}

select
    genre_id_tmdb as genre_key,
    genre_id_tmdb,
    genre_name
from {{ ref('silver_genres') }}