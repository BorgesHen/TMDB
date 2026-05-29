{{ config(materialized='view', alias='dm_movie') }}

select
    movie_id_tmdb as movie_key,
    movie_id_tmdb,
    imdb_id,
    title,
    original_title,
    original_language,
    overview,
    poster_path,
    backdrop_path,
    case
        when poster_path is not null then concat('https://image.tmdb.org/t/p/w500', poster_path)
        else null
    end as poster_url,
    case
        when backdrop_path is not null then concat('https://image.tmdb.org/t/p/w500', backdrop_path)
        else null
    end as backdrop_url,
    concat('https://www.themoviedb.org/movie/', cast(movie_id_tmdb as string)) as tmdb_movie_url,
    homepage,
    tagline,
    status,
    adult,
    video,
    release_date
from {{ ref('silver_movie_details') }}