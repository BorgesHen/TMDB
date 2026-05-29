{{ config(materialized='table') }}

select distinct
    cast(movie_id_tmdb as int64) as movie_id_tmdb,
    cast(language.element.iso_639_1 as string) as language_code
from {{ ref('silver_movie_details') }}
cross join unnest(spoken_languages.list) as language
where language.element.iso_639_1 is not null