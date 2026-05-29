{{ config(materialized='view', alias='movie_languages') }}

select
    ml.movie_id_tmdb as movie_key,
    ml.language_code as language_key,
    sl.english_name,
    sl.language_name
from {{ ref('silver_movie_languages') }} ml
left join {{ ref('silver_spoken_languages') }} sl
    on ml.language_code = sl.language_code