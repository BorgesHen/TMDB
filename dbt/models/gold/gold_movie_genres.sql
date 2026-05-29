{{ config(materialized='view', alias='movie_genres') }}

select distinct
    m.movie_id_tmdb as movie_key,
    g.genre_id_tmdb as genre_key,
    g.genre_name
from {{ ref('silver_movies') }} m
cross join unnest(m.genre_ids.list) as genre
left join {{ ref('silver_genres') }} g
    on safe_cast(genre.element as int64) = g.genre_id_tmdb
where genre.element is not null